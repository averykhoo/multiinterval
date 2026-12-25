"""
multiinterval.autodiff against an independent oracle: arb's taylor series, through python-flint (D14)

`arb_series([x, 1])` is the variable at x; arb carries it through each op as a truncated series whose
coefficients are balls proven to hold the true ones, so coefficient 0 holds f(x) and coefficient 1
holds f'(x). arb's series has exp, log, sqrt and the circular functions and their inverses; the rest
are written from those (sinh as (e^x - e^-x) / 2, acosh as log(x + sqrt(x^2 - 1)), ...), which is
an independent derivation of the same derivative.

the checks:
* every op of `Dual`, at a drawn point p of a drawn interval X: f(p) is in the value's set and f'(p)
  in the derivative's set (soundness); on a degenerate X the derivative is tight (relative width
  1e-10), so a formula that encloses by being loose is caught
* random expression trees over the ops (depth 3), the same two checks at a point of X
* decorations: the value and the derivative are dac or better on an interval inside the op's
  domain where it is differentiable, and not where it is not (sqrt, rootn, pow at 0, abs across 0, a
  pole), which `multiinterval.solver` relies on

a ball that straddles an end of our set is undecided at that precision; it is retried at a higher
one, and past the last the example is rejected with `assume`
"""
import copy
import math
import threading
import warnings
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction

import numpy as np
import pytest
from flint import arb
from flint import arb_series
from flint import ctx
from flint import fmpq
from hypothesis import assume
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval
from multiinterval import Decoration
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import kernel
from multiinterval.autodiff import Dual
from multiinterval.autodiff import _constant
from multiinterval.autodiff import _in_class_of
from multiinterval.autodiff import derivative
from multiinterval.autodiff import gradient
from multiinterval.autodiff import jacobian
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.errors import IntervalWarning
from multiinterval.errors import NestedDerivativeError
from multiinterval.errors import PowerLimitWarning
from multiinterval.solver import newton

O = OutwardMultiInterval
INF = math.inf
PRECISIONS = (200, 1000)


# THE ORACLE

def _arb(q) -> arb:
    if isinstance(q, float):
        return arb(q)
    q = Fraction(q)
    return arb(fmpq(q.numerator, q.denominator))


def _inside(s: MultiInterval, ball: arb):
    """True if the ball is inside a piece of s, False if it is apart from every piece, else None"""
    apart = True
    for lo, lo_closed, hi, hi_closed in kernel.pieces(s.cuts):
        above = lo == -INF or _arb(lo) < ball or (lo_closed and _arb(lo) <= ball)
        below = hi == INF or ball < _arb(hi) or (hi_closed and ball <= _arb(hi))
        if above and below:
            return True
        if not ((lo != -INF and ball < _arb(lo)) or (hi != INF and ball > _arb(hi))):
            apart = False
    return False if apart else None


def _check(s: MultiInterval, oracle, what: str):
    """assert the true value, held by `oracle()`'s ball at each precision, is in s"""
    old = ctx.prec
    try:
        for prec in PRECISIONS:
            ctx.prec = prec
            verdict = _inside(s, oracle())
            if verdict is None:
                continue
            assert verdict, f'{what}: {oracle()} is not in {s}'
            return
    finally:
        ctx.prec = old
    assume(False)


def _variable(p) -> arb_series:
    return arb_series([_arb(p), 1], prec=2)


def _coefficient(series: arb_series, n: int) -> arb:
    """the nth coefficient: arb drops trailing zero ones (`x * x` at 0 has none)"""
    coeffs = series.coeffs()
    return coeffs[n] if n < len(coeffs) else arb(0)


def _ln(v) -> arb:
    return arb(v).log()


def _sinh(s):
    return (s.exp() - (-s).exp()) / 2


def _cosh(s):
    return (s.exp() + (-s).exp()) / 2


# each op: our function of a Dual, arb's of a series, and the open interval its points are drawn from
OPS = {
    'neg': (lambda u: -u, lambda s: -s, (-20, 20)),
    'abs': (abs, lambda s: s if _coefficient(s, 0) > 0 else -s, (-20, 20)),
    'reciprocal': (lambda u: u.reciprocal(), lambda s: 1 / s, (0.05, 20)),
    'square': (lambda u: u ** 2, lambda s: s * s, (-20, 20)),
    'cube': (lambda u: u ** 3, lambda s: s * s * s, (-20, 20)),
    'inverse square': (lambda u: u ** -2, lambda s: 1 / (s * s), (0.05, 20)),
    'pow 3/2': (lambda u: u ** Fraction(3, 2), lambda s: (s.log() * 3 / 2).exp(), (0.01, 20)),
    'pow 0.5': (lambda u: u ** 0.5, lambda s: s.sqrt(), (0.01, 20)),
    'pow self': (lambda u: u ** u, lambda s: (s * s.log()).exp(), (0.01, 5)),
    'rpow 2': (lambda u: 2 ** u, lambda s: (s * _ln(2)).exp(), (-20, 20)),
    'sqrt': (lambda u: u.sqrt(), lambda s: s.sqrt(), (0.01, 20)),
    'cbrt': (lambda u: u.cbrt(), lambda s: (s.log() / 3).exp(), (0.01, 20)),
    'rootn 5': (lambda u: u.rootn(5), lambda s: (s.log() / 5).exp(), (0.01, 20)),
    'exp': (lambda u: u.exp(), lambda s: s.exp(), (-20, 20)),
    'expm1': (lambda u: u.expm1(), lambda s: s.exp() - 1, (-20, 20)),
    'exp2': (lambda u: u.exp2(), lambda s: (s * _ln(2)).exp(), (-20, 20)),
    'exp10': (lambda u: u.exp10(), lambda s: (s * _ln(10)).exp(), (-20, 20)),
    'log': (lambda u: u.log(), lambda s: s.log(), (0.01, 20)),
    'log base 3': (lambda u: u.log(3), lambda s: s.log() / _ln(3), (0.01, 20)),
    'log2': (lambda u: u.log2(), lambda s: s.log() / _ln(2), (0.01, 20)),
    'log10': (lambda u: u.log10(), lambda s: s.log() / _ln(10), (0.01, 20)),
    'log1p': (lambda u: u.log1p(), lambda s: (1 + s).log(), (-0.99, 20)),
    'sin': (lambda u: u.sin(), lambda s: s.sin(), (-20, 20)),
    'cos': (lambda u: u.cos(), lambda s: s.cos(), (-20, 20)),
    'tan': (lambda u: u.tan(), lambda s: s.tan(), (-1.5, 1.5)),
    'cot': (lambda u: u.cot(), lambda s: s.cos() / s.sin(), (0.05, 3.0)),
    'sec': (lambda u: u.sec(), lambda s: 1 / s.cos(), (-1.5, 1.5)),
    'csc': (lambda u: u.csc(), lambda s: 1 / s.sin(), (0.05, 3.0)),
    'asin': (lambda u: u.asin(), lambda s: s.asin(), (-0.99, 0.99)),
    'acos': (lambda u: u.acos(), lambda s: s.acos(), (-0.99, 0.99)),
    'atan': (lambda u: u.atan(), lambda s: s.atan(), (-20, 20)),
    'acot': (lambda u: u.acot(), lambda s: arb.pi() / 2 - s.atan(), (-20, 20)),
    'sinh': (lambda u: u.sinh(), _sinh, (-20, 20)),
    'cosh': (lambda u: u.cosh(), _cosh, (-20, 20)),
    'tanh': (lambda u: u.tanh(), lambda s: _sinh(s) / _cosh(s), (-20, 20)),
    'coth': (lambda u: u.coth(), lambda s: _cosh(s) / _sinh(s), (0.05, 20)),
    'sech': (lambda u: u.sech(), lambda s: 1 / _cosh(s), (-20, 20)),
    'csch': (lambda u: u.csch(), lambda s: 1 / _sinh(s), (0.05, 20)),
    'asinh': (lambda u: u.asinh(), lambda s: (s + (s * s + 1).sqrt()).log(), (-20, 20)),
    'acosh': (lambda u: u.acosh(), lambda s: (s + (s * s - 1).sqrt()).log(), (1.01, 20)),
    'atanh': (lambda u: u.atanh(), lambda s: ((1 + s) / (1 - s)).log() / 2, (-0.99, 0.99)),
    'acoth': (lambda u: u.acoth(), lambda s: ((s + 1) / (s - 1)).log() / 2, (1.01, 20)),
}


@st.composite
def boxes(draw, bounds):
    """(lo, hi, p): floats lo <= hi inside the open bounds, and an exact point p of [lo, hi]"""
    a, b = bounds
    lo = draw(st.floats(a, b, exclude_min=True, exclude_max=True))
    width = draw(st.sampled_from([0.0, 0.0, 1e-9, 1e-3, 0.1, 1.0]))
    hi = min(lo + width, math.nextafter(b, a))
    hi = max(hi, lo)
    t = draw(st.sampled_from([Fraction(0), Fraction(1), Fraction(1, 2), Fraction(1, 3)]))
    return lo, hi, Fraction(lo) + t * (Fraction(hi) - Fraction(lo))


# THE OPS, ONE AT A TIME

@pytest.mark.parametrize('name', OPS)
@settings(max_examples=60, deadline=None)
@given(data=st.data())
def test_op_encloses_value_and_derivative(name, data):
    ours, theirs, bounds = OPS[name]
    lo, hi, p = data.draw(boxes(bounds))
    if name == 'abs':
        assume(lo > 0 or hi < 0)  # abs is differentiable off 0 only
    y = ours(Dual.variable(O(lo, hi)))
    _check(y.value, lambda: _coefficient(theirs(_variable(p)), 0), f'{name} value at {p}')
    _check(y.derivative, lambda: _coefficient(theirs(_variable(p)), 1), f'{name} derivative at {p}')


@pytest.mark.parametrize('name', OPS)
@settings(max_examples=30, deadline=None)
@given(data=st.data())
def test_op_derivative_is_tight_at_a_point(name, data):
    """a degenerate X: the derivative's set is a few ulps wide, so a loose formula is caught"""
    ours, theirs, bounds = OPS[name]
    a, b = bounds
    x = data.draw(st.floats(a, b, exclude_min=True, exclude_max=True))
    assume(name != 'abs' or x != 0)
    d = ours(Dual.variable(O(x))).derivative
    assert d.is_contiguous and d.is_finite, (name, x, d)
    scale = max(1.0, abs(float(d.mid())))
    assert d.wid() <= 1e-10 * scale, (name, x, d)


def _power(s: arb_series, n: int) -> arb_series:
    """s ** n by repeated products, 1 / s ** -n for n < 0: no arb power"""
    out = arb_series([1], prec=2)
    for _ in range(abs(n)):
        out = out * s
    return out if n >= 0 else 1 / out


def _root(s: arb_series, n: int) -> arb_series:
    """the real nth root, through exp and log: of -s and negated for s < 0 (n odd there)"""
    if _coefficient(s, 0) > 0:
        return (s.log() / n).exp()
    return -((-s).log() / n).exp()


@st.composite
def power_cases(draw):
    """(name, n, lo, hi, p) for `u ** n` or `u.rootn(n)`, n in [-12, 12] (not 0 for a root): a box of
    either sign off the domain's edges (0 for n < 0 and for a root, which has no derivative there;
    below 0 only for an odd root). outward, as the table's ops: a `MultiInterval` rounds float ends
    to nearest, and the derivative of a root, `1 / (n r ** (n - 1))`, is in floats even from an exact
    operand (r is the root's float enclosure), so neither is an enclosure to check"""
    name, n = draw(st.sampled_from(['pown', 'rootn'])), draw(st.integers(-12, 12))
    if name == 'rootn' and n == 0:
        n = draw(st.sampled_from([-12, -1, 1, 12]))
    positive = draw(st.booleans()) or (name == 'rootn' and n % 2 == 0)
    bounds = (-20, 20) if name == 'pown' and n >= 0 else (0.01, 20) if positive else (-20, -0.01)
    return (name, n, *draw(boxes(bounds)))


@settings(max_examples=150, deadline=None)
@given(power_cases())
@example(('pown', -12, 0.01, 19.99, Fraction(0.01)))
@example(('pown', 12, -20.0, 20.0, Fraction(-20)))
@example(('pown', 11, -20.0, -19.0, Fraction(-20)))
@example(('rootn', -11, -20.0, -0.01, Fraction(-0.01)))
@example(('rootn', 12, 0.01, 20.0, Fraction(20)))
def test_pown_and_rootn_enclose_value_and_derivative(case):
    """`u ** n` and `u.rootn(n)` for n in [-12, 12], against arb's products and exp/log of the variable
    at a point of the box: the value and the derivative there are in Dual's sets"""
    name, n, lo, hi, p = case
    y = Dual.variable(O(lo, hi))
    y = y ** n if name == 'pown' else y.rootn(n)
    theirs = (lambda s: _power(s, n)) if name == 'pown' else (lambda s: _root(s, n))
    _check(y.value, lambda: _coefficient(theirs(_variable(p)), 0), f'{name} {n} value at {p}')
    _check(y.derivative, lambda: _coefficient(theirs(_variable(p)), 1), f'{name} {n} derivative at {p}')


# DIVISION WHERE A SQUARE LEAVES THE DOUBLES (IV-76)

any_double = st.builds(lambda m, e, s: s * m * 10.0 ** e, st.floats(1, 9.9), st.integers(-307, 307),
                       st.sampled_from([1, -1]))
QUOTIENTS = {  # f(t, c), and f' as a fraction
    'x / c': (lambda t, c: t / c, lambda x, c: 1 / c),
    'c / x': (lambda t, c: c / t, lambda x, c: -c / x ** 2),
    '1 / x': (lambda t, c: 1 / t, lambda x, c: -1 / x ** 2),
    'reciprocal': (lambda t, c: t.reciprocal(), lambda x, c: -1 / x ** 2),
    'rootn -1': (lambda t, c: t.rootn(-1), lambda x, c: -1 / x ** 2),
}


def _nearest(q: Fraction) -> float:
    try:
        return float(q)
    except OverflowError:
        return INF if q > 0 else -INF


@pytest.mark.parametrize('name', QUOTIENTS)
@settings(max_examples=100, deadline=None)
@given(any_double, any_double)
@example(1.0, 1e-170)
@example(1.0, 1e200)
@example(1e-170, 1.0)
@example(-1e200, 1e300)
@example(1e200, 1e-200)
def test_quotient_derivatives_at_any_magnitude(name, x, c):
    """the double nearest to f'(x), or within 3 ulps, inf only where that is; outward, a few ulps around f'(x)"""
    f, slope = QUOTIENTS[name]
    true = slope(Fraction(x), Fraction(c))
    nearest = _nearest(true)
    d = derivative(lambda t: f(t, c), MultiInterval(x))
    assert d.is_degenerate and (d.inf == nearest or abs(d.inf - nearest) <= 3 * math.ulp(nearest)), (d, nearest)
    out = derivative(lambda t: f(t, c), O(x))
    assert true in out
    if math.isfinite(nearest) and abs(nearest) > 1e-300 and abs(true) < Fraction(10) ** 308:
        assert out.wid() <= 8 * math.ulp(nearest), out


@settings(max_examples=150, deadline=None)
@given(any_double, st.sampled_from([-1, -2, -3, -4, -7, -30]), st.sampled_from([1.0, 1e170, 1e-170]))
@example(1e-230, -3, 1.0)
@example(1e-170, -1, 1.0)
@example(1.0, -1, 1e170)
def test_negative_root_derivatives_at_any_magnitude(x, n, k):
    x = abs(x) if n % 2 == 0 else x
    assume(1e-300 < abs(k * x) < 1e300)
    f = lambda t: (k * t).rootn(n)  # noqa: E731
    true = lambda: _coefficient(_root(_arb(k) * _variable(x), n), 1)  # noqa: E731
    _check(derivative(f, O(x)), true, f'rootn {n}')
    d = derivative(f, MultiInterval(x))
    assert d.is_degenerate
    if d.inf == -INF:
        _check(O(-INF, -1.797e308), true, f'rootn {n} to nearest')
    elif abs(d.inf) > 1e-300:
        _check(O(d.inf) * O(1 - 1e-14, 1 + 1e-14), true, f'rootn {n} to nearest')


@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')
def test_quotient_derivatives_keep_the_sign_across_a_pole():
    """the form without a square names the divisor twice, so it is taken on each side of 0 (and piece) by itself"""
    tiny, huge = MultiInterval(-1e-170, 1e-170), MultiInterval(-1e200, -1e180) | MultiInterval(1e180, 1e200)
    for f in (lambda t: 1 / t, lambda t: t.reciprocal(), lambda t: t.rootn(-1)):
        assert derivative(f, tiny) == MultiInterval(-INF)
        assert derivative(f, O(-1e-170, 1e-170)).sup <= -1.7976931348623157e308
        assert derivative(f, huge).sup <= 0 and derivative(f, O.from_cuts(huge.cuts)).sup <= 0
        assert derivative(f, DecoratedInterval(tiny)).decoration is Decoration.TRV
        assert derivative(f, DecoratedInterval(huge)).decoration is Decoration.COM
        assert derivative(f, MultiInterval(0)) == MultiInterval()
    # each piece by itself: no product of the reciprocals of two pieces
    d = derivative(lambda t: 1 / t, O(1e170) | O(1e160))
    assert len(d.pieces) == 2 or d.wid() < 1e-319
    d = derivative(lambda t: 1e300 / t, O(1e160) | O(1e155))
    assert len(d.pieces) == 2 and all(p.wid() < 1e-15 * abs(p.inf) for p in d.pieces)
    # an even root has nothing below 0, so no derivative of the other sign at 0
    assert derivative(lambda t: t.rootn(-2), MultiInterval(-1, 1)) == MultiInterval(-INF, Fraction(-1, 2))
    assert derivative(lambda t: t.rootn(-2), MultiInterval(-1, 0)) == MultiInterval()


@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')
def test_quotient_by_a_constant():
    """`u' / c`, the constant named once; in a gradient too, where the divisor is another variable"""
    assert derivative(lambda t: t / MultiInterval(1, 2), 5) == MultiInterval(Fraction(1, 2), 1)
    assert derivative(lambda t: t / MultiInterval(-1, 1), 5) == 1 / MultiInterval(-1, 1)
    assert gradient(lambda x, y: x / y, [3, MultiInterval(1, 2)])[0] == MultiInterval(Fraction(1, 2), 1)
    assert gradient(lambda x, y: x / y, [1.0, 1e-170])[0] == MultiInterval(1e170)
    assert derivative(lambda t: t / 1e-200, 1e200) == MultiInterval(1e200)   # where t / c is inf
    assert derivative(lambda t: t / 0, 1) == MultiInterval()
    d = derivative(lambda t: t / 3, DecoratedInterval(MultiInterval(1, INF)))
    assert d.decoration is Decoration.TRV


@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')
def test_a_derivative_can_be_missing_where_an_op_has_none():
    """the documented limit (IV-76): the chain rule needs every op differentiable at its argument, not just f; the
    decorations say so"""
    for f in (lambda x: x.cbrt() * x, lambda x: abs(x).sqrt() * x, lambda x: x.cbrt() ** 3):
        assert derivative(f, O(0)) == O()
        assert derivative(f, DecoratedInterval(O(0))).decoration is Decoration.TRV
    f = lambda x: abs(abs(x) + x) - (abs(x) + x)  # noqa: E731
    assert derivative(f, 0) == MultiInterval(-1)


# THE FORMULAS AT ANY MAGNITUDE (IV-82): no factor leaves the doubles, or cancels, where the derivative does not

def _csch(x):
    return 1 / x.sinh()


near_one = st.builds(lambda t, k, m: 1 + t * m * 2.0 ** -k, st.sampled_from([1, -0.5]), st.integers(1, 52),
                     st.floats(1, 2))
above_one = st.builds(lambda k, m: 1 + m * 2.0 ** -k, st.integers(1, 52), st.floats(1, 2))
below_one = st.builds(lambda k, m: 1 - m * 2.0 ** -k, st.integers(2, 53), st.floats(1, 2))


def _sized(least, most):
    """positive doubles of every magnitude from 2 ** least up to 2 ** (most + 1)"""
    return st.builds(math.ldexp, st.floats(1, 2, exclude_max=True), st.integers(least, most))


def _signed(points):
    return st.builds(lambda s, x: s * x, st.sampled_from([1, -1]), points)


positive = st.one_of(_sized(-1074, 1023), near_one)
real = _signed(st.one_of(_sized(-1074, 1023), near_one, st.floats(1e-3, 40)))
inside_one = _signed(st.one_of(_sized(-1074, -2), below_one, st.floats(0.25, 1, exclude_max=True)))
past_one = st.one_of(_sized(1, 1023), above_one, st.floats(1, 40, exclude_min=True))
magnitudes = _signed(_sized(-1074, 1023))


def _up_to(most):
    """nonzero points up to ±most, which keep an exponential or a trigonometric f' in the doubles or little past"""
    return _signed(st.one_of(_sized(-1074, int(math.log2(most)) - 1), st.floats(1e-3, most)))


# each op: f' as arb's own function of the point, and the points to try, all where f is differentiable
SLOPES = {
    'sqrt': (lambda x: 1 / (2 * x.sqrt()), positive),
    'cbrt': (lambda x: (abs(x).log() * -2 / 3).exp() / 3, real),
    'exp': (lambda x: x.exp(), _up_to(709)),
    'expm1': (lambda x: x.exp(), _up_to(709)),
    'exp2': (lambda x: (x * _ln(2)).exp() * _ln(2), _up_to(1024.5)),
    'exp10': (lambda x: (x * _ln(10)).exp() * _ln(10), _up_to(307.5)),
    'log': (lambda x: 1 / x, positive),
    'log2': (lambda x: 1 / (x * _ln(2)), positive),
    'log10': (lambda x: 1 / (x * _ln(10)), positive),
    'log1p': (lambda x: 1 / (1 + x), st.one_of(positive, inside_one)),
    'sin': (lambda x: x.cos(), real),
    'cos': (lambda x: -x.sin(), real),
    'tan': (lambda x: 1 / x.cos() ** 2, real),
    'cot': (lambda x: -1 / x.sin() ** 2, real),
    'sec': (lambda x: x.sin() / x.cos() ** 2, real),
    'csc': (lambda x: -x.cos() / x.sin() ** 2, real),
    'asin': (lambda x: 1 / (1 - x * x).sqrt(), inside_one),
    'acos': (lambda x: -1 / (1 - x * x).sqrt(), inside_one),
    'atan': (lambda x: 1 / (1 + x * x), real),
    'acot': (lambda x: -1 / (1 + x * x), real),
    'sinh': (lambda x: x.cosh(), _up_to(709)),
    'cosh': (lambda x: x.sinh(), _up_to(709)),
    'tanh': (lambda x: 1 / x.cosh() ** 2, _up_to(354)),
    'coth': (lambda x: -_csch(x) ** 2, _up_to(354)),
    'sech': (lambda x: -x.sinh() / x.cosh() ** 2, _up_to(708)),
    'csch': (lambda x: -x.cosh() * _csch(x) ** 2, _up_to(708)),
    'asinh': (lambda x: 1 / (1 + x * x).sqrt(), real),
    'acosh': (lambda x: 1 / (x * x - 1).sqrt(), past_one),
    'atanh': (lambda x: 1 / (1 - x * x), inside_one),
    'acoth': (lambda x: 1 / (1 - x * x), _signed(past_one)),
}


def _slope_is_accurate(f, x, true, what, ulps=5, wide=12):
    """f' at the point x (one number, or several for a partial of a gradient): the outward class holds it, and where
    it is a normal double it is at most `wide` ulps wide and the nearest class within `ulps` of it"""
    old = ctx.prec
    try:
        ctx.prec = 2500
        ball = true()
        assert ball.is_finite(), (what, x)
        d, out = f(MultiInterval, x), f(O, x)
        assert _inside(out, ball) or any(_arb(cut.value).overlaps(ball) for cut in out.cuts), (what, x, out, ball)
        t = float(ball)
        if not 2.3e-308 < abs(t) < 1.79e308:
            return
        assert d and all(abs(cut.value - t) <= ulps * math.ulp(t) for cut in d.cuts), (what, x, d, t)
        assert out.wid() <= wide * math.ulp(t), (what, x, out, t)
    finally:
        ctx.prec = old


@pytest.mark.parametrize('name', SLOPES)
@settings(max_examples=60, deadline=None)
@given(data=st.data())
def test_op_derivatives_at_any_magnitude(name, data):
    true, points = SLOPES[name]
    x = data.draw(points)
    _slope_is_accurate(lambda cls, x: derivative(lambda u: getattr(u, name)(), cls(x)), x, lambda: true(_arb(x)), name)


@pytest.mark.parametrize('name, xs', [
    ('tanh', (20.0, 18.0, -300.0)), ('coth', (20.0, 18.0, -300.0)), ('asinh', (1e200, -1e200, 1e153)),
    ('acosh', (1e200, 1e153, 1 + 2.0 ** -40)), ('atan', (1e153, -1e153)), ('acoth', (1e153, -1 - 2.0 ** -40)),
    ('asin', (1 - 2.0 ** -40, 0.9999999992804505)), ('acos', (1 - 2.0 ** -40, 0.9999999992804505)),
    ('atanh', (1 - 2.0 ** -40, 0.9999999992804505)), ('exp2', (1024.3,)), ('log10', (5e-324, 7e307, 1.7e308)),
])
def test_op_derivatives_where_a_factor_left_the_doubles(name, xs):
    for x in xs:
        _slope_is_accurate(lambda cls, x: derivative(lambda u: getattr(u, name)(), cls(x)), x,
                           lambda: SLOPES[name][0](_arb(x)), name)


@settings(max_examples=100, deadline=None)
@given(x=_sized(-1074, 1023), sign=st.sampled_from([1, -1]),
       n=st.one_of(st.sampled_from([2, 3, 4, 5, 9, 17, 100, 1001, -1, -2, -5, -100, -1001]), st.integers(4, 10 ** 6)))
@example(x=1e27, sign=1, n=17)
@example(x=16.61959095756118, sign=1, n=1000)
@example(x=3.4766779039175e-310, sign=1, n=1001)  # x ** (1000 / 1001) is subnormal
@example(x=4.58e-314, sign=1, n=100)
@example(x=3.6e305, sign=-1, n=1001)              # 1001 times it is past the doubles
def test_root_derivatives_at_any_magnitude(x, sign, n):
    x = x * sign if n % 2 else x
    slope = lambda: (abs(_arb(x)).log() * (arb(1) / n - 1)).exp() / n  # noqa: E731
    _slope_is_accurate(lambda cls, x: derivative(lambda u: u.rootn(n), cls(x)), x, slope, f'rootn {n}', ulps=7, wide=16)


@settings(max_examples=60, deadline=None)
@given(x=positive, base=st.sampled_from([3, 7.5, 0.5, 1.0000001, 10 ** 400, Fraction(1, 7)]))
@example(x=1.7e308, base=1000)                     # x * log(1000) is past the doubles
@example(x=1e308, base=10)
@example(x=2.0722615e-317, base=1.0000001)         # x * log(base) is 0.0, and the derivative [inf]
def test_log_to_a_base_derivatives_at_any_magnitude(x, base):
    slope = lambda: 1 / (_arb(x) * _arb(base).log())  # noqa: E731
    _slope_is_accurate(lambda cls, x: derivative(lambda u: u.log(base), cls(x)), x, slope, f'log base {base}')


def test_log_derivatives_past_the_doubles_are_no_exact_zero():
    for x in (1.7e308, 10 ** 400):
        d = derivative(lambda x: x.log10(), O(x))
        assert 0 not in d and d.sup > 0
        assert all(0 not in derivative(lambda x: x.log(base), O(x)) for base in (7, 2, 0.5))  # noqa: B023
    assert derivative(lambda x: x.log10(), MultiInterval(1.7e308)) == MultiInterval(2.554673422960305e-309)


exponents = st.one_of(st.sampled_from([2.0, 0.5, 3.0, -1.0, 0.1, -0.3, 1e-5, 1e-300, 300.7, -300.7, 1000.0, 1e17]),
                      st.floats(-20, 20), st.floats(-1000, 1000), magnitudes)


@settings(max_examples=300, deadline=None)
@given(x=positive, r=exponents, which=st.integers(0, 4))
@example(x=1e-170, r=2.0, which=0)
@example(x=1e-170, r=2.0, which=1)
@example(x=1e170, r=2.0, which=0)
@example(x=1e170, r=2.0, which=1)
@example(x=1e-320, r=2.0, which=0)
@example(x=1e-320, r=2.0, which=1)
@example(x=1e-320, r=0.5, which=0)
@example(x=1e-320, r=0.5, which=1)
@example(x=1.6119151611880136e+286, r=0.1, which=0)
@example(x=1.6119151611880136e+286, r=0.1, which=1)
@example(x=1e-107, r=4.0, which=0)
@example(x=1e-107, r=4.0, which=1)            # x ** 3 is subnormal, 4 x ** 3 is not
@example(x=0.9999999999999988, r=3.29904681027196e+16, which=0)
@example(x=0.9999999999999988, r=3.29904681027196e+16, which=1)  # r - 1 is no double
def test_power_derivatives_at_any_magnitude(x, r, which):
    """`x ** r` for a number, a set and a Dual as the exponent, and by the exponent"""
    by_x = lambda: _arb(r) * (_arb(x).log() * (_arb(r) - 1)).exp()  # noqa: E731
    by_r = lambda: _arb(x).log() * (_arb(x).log() * _arb(r)).exp()  # noqa: E731
    ops = [(lambda cls, x: derivative(lambda u: u ** r, cls(x)), by_x, 'number'),
           (lambda cls, x: derivative(lambda u: u ** cls(r), cls(x)), by_x, 'set'),
           (lambda cls, x: gradient(lambda u, v: u ** v, [cls(x), cls(r)])[0], by_x, 'partial by x'),
           (lambda cls, x: gradient(lambda u, v: u ** v, [cls(x), cls(r)])[1], by_r, 'partial by r'),
           (lambda cls, x: derivative(lambda v: x ** v, cls(r)), by_r, 'number base')]
    f, true, what = ops[which]
    _slope_is_accurate(f, x, true, f'{what} {r}')


def test_power_derivatives_that_left_the_doubles():
    M = MultiInterval
    for v in (1e-170, 1e170, 1e-320):
        assert derivative(lambda x: x ** M(2.0), M(v)) == derivative(lambda x: x ** 2.0, M(v)) == M(2 * v)
    assert derivative(lambda x: x ** M(0.5), M(1e-320)) == derivative(lambda x: x ** 0.5, M(1e-320))
    assert gradient(lambda x, y: x ** y, [M(1e-170), M(2.0)]) == (M(2e-170), M(0.0))
    assert repr(derivative(lambda x: x ** M(2), M(3))) == "MultiInterval.parse('[6]')"
    # both vary: x ** (x + 1) at 1e-320 is about 0, its derivative about 1
    assert abs(derivative(lambda x: x ** (x + 1), M(1e-320)).inf - 1) < 1e-15
    # at 0 the derivative of a power is the one of the same number exponent, one-sided and proved
    for r in (2, 3, 1.5):
        a = derivative(lambda x: x ** DecoratedInterval(O(r)), DecoratedInterval(O(0, 1)))
        b = derivative(lambda x: x ** r, DecoratedInterval(O(0, 1)))
        assert a == b and a.decoration is Decoration.COM
    # each piece of the base by itself, and each side of 0
    d = derivative(lambda x: x ** 4, O(-1e-107) | O(1e-105) | O(1e100))
    assert len(d.pieces) == 3 and all(p.wid() <= 8 * math.ulp(p.inf) for p in d.pieces)
    d = derivative(lambda x: x ** 3.0, O(-1e-160, 1e-158))
    assert d.inf == 0 and d.sup < 3.1e-316


def test_a_zero_derivative_stays_zero_where_the_factor_overflows():
    """to nearest an overflow is `[inf]`, and `inf * 0` has no value: a term constant in one variable must not take
    that partial with it (IV-82)"""
    M = MultiInterval
    make = (M, O, lambda v: DecoratedInterval(M(v)), lambda v: DecoratedInterval(O(v)))
    functions = [(lambda x, y: x ** x + y, 1), (lambda x, y: x ** 1000 + y, 1), (lambda x, y: x.exp() + y, 1),
                 (lambda x, y: (x * 1e-320).rootn(-1) + y, 1), (lambda x, y: x * y + 2 ** x, 1000)]
    with warnings.catch_warnings():
        warnings.simplefilter('error', IndeterminateResultWarning)
        for v in (1000, 1000.0):
            for cls in make:
                for f, slope in functions:
                    d = gradient(f, [cls(v), cls(2)])[1]
                    assert getattr(d, 'interval', d) == M(slope), (v, d)
                d = gradient(lambda x, y, z: x ** y + z, [cls(v), cls(v), cls(2)])[2]
                assert getattr(d, 'interval', d) == M(1)
    # decorated: as good as the factor's own, no better
    assert gradient(lambda x, y: x ** x + y, [make[3](1000), make[3](2)])[1].decoration is Decoration.COM
    assert gradient(lambda x, y: x.exp() + y, [make[2](1000.0), make[2](2)])[1].decoration is Decoration.DAC
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        # none where the op has no derivative
        assert gradient(lambda x, y: x ** M(0.5) + y, [M(0), M(2)])[1] == M()
        assert gradient(lambda x, y: x.log() + y, [M(0), M(2)])[1] == M()


def test_one_minus_a_square_on_several_pieces():
    """a float end near 1 in one piece, and an exact end past the doubles in another"""
    M = MultiInterval
    far, near = [M(1.5), M(10 ** 160), M(10 ** 170)], [M(-0.9), M(Fraction(1, 3)), M(0.7, 0.8)]
    for f, pieces in ((lambda x: x.acosh(), far), (lambda x: x.acoth(), far), (lambda x: x.asin(), near),
                      (lambda x: x.acos(), near), (lambda x: x.atanh(), near)):
        for make in (lambda s: s, lambda s: O.from_cuts(s.cuts)):
            each = [derivative(f, make(p)) for p in pieces]
            d = derivative(f, make(pieces[0] | pieces[1] | pieces[2]))
            assert d == each[0] | each[1] | each[2] and 0 not in d
            d = derivative(f, DecoratedInterval(make(pieces[0] | pieces[1] | pieces[2])))
            assert d == DecoratedInterval(each[0] | each[1] | each[2]) and d.decoration is Decoration.COM
    # 1 at 0, inside, is exact as it was
    for f in (lambda x: x.asin(), lambda x: x.atanh()):
        low = derivative(f, M(-0.9, 0.9)).cuts[0].value
        assert low == 1 and isinstance(low, int)


@pytest.mark.parametrize('make', [MultiInterval, O, lambda *v: DecoratedInterval(MultiInterval(*v)),
                                  lambda *v: DecoratedInterval(O(*v))])
def test_a_set_exponent_that_holds_1_at_0(make):
    """`u ** 1` is u, with derivative 1 at 0, though `1 * 0 ** 0` has no value (IV-82)"""
    M = MultiInterval
    bare = lambda d: getattr(d, 'interval', d)  # noqa: E731
    slope = lambda u, *v: derivative(lambda x: x ** make(*v), make(*u))  # noqa: E731
    with warnings.catch_warnings():
        warnings.simplefilter('error', IndeterminateResultWarning)
        warnings.simplefilter('error', EmptySetPropagationWarning)
        assert bare(slope((0,), 1)) == bare(slope((0, 5), 1)) == bare(slope((0,), 0.5, 1)) == M(1)
        assert bare(slope((0,), 1, 2)) == bare(slope((0,), 0.5, 2)) == M(0) | M(1)
        assert bare(slope((0, 1), 1, 2)) == M(0, 2)
        assert bare(slope((0,), 2, 3)) == M(0)
    pieces = derivative(lambda x: x ** make(1), make(0) | make(3)) if make in (M, O) else make(1)
    assert bare(pieces) == M(1)
    # no proof where the formula has a point without a value; one where it has none
    if make not in (M, O):
        assert slope((0,), 1).decoration is slope((0, 1), 1, 2).decoration is Decoration.TRV
        assert slope((0, 1), 2, 3).decoration is slope((1, 2), 1, 2).decoration is Decoration.COM


def test_a_float_exponent_past_2_53_does_not_warn_of_its_exact_power():
    """`v - 1` is taken exactly there, past the exact-result limit; the value `u ** v` does not warn either"""
    with warnings.catch_warnings():
        warnings.simplefilter('error', PowerLimitWarning)
        for u in (2, 3, Fraction(999999, 10 ** 6)):
            for v in (1e17, 1e18, -1e17):
                for cls in (MultiInterval, O):
                    derivative(lambda x: x ** cls(v), cls(u))


def test_exact_ends_give_exact_derivatives():
    """an exact end stays exact, also beside a float end where the formula is another one"""
    Q, M = Fraction, MultiInterval
    exact = lambda s, *values: all(any(c.value == v and not isinstance(c.value, float) for c in s.cuts)  # noqa: E731
                                   for v in values)
    assert exact(derivative(lambda x: x.acosh(), M(Q(5, 3))), Q(3, 4))
    assert exact(derivative(lambda x: x.asin(), M(Q(3, 5))), Q(5, 4))
    assert exact(derivative(lambda x: x.asinh(), M(Q(3, 4))), Q(4, 5))
    assert exact(derivative(lambda x: x.atan(), M(10 ** 200)), Q(1, 1 + 10 ** 400))
    assert exact(derivative(lambda x: x.acoth(), M(10 ** 200)), Q(1, 1 - 10 ** 400))
    assert exact(derivative(lambda x: x.atanh(), M(Q(1, 3), 0.9)), Q(9, 8))
    assert exact(derivative(lambda x: x.atan(), M(Q(1, 3), 1e200)), Q(9, 10))
    assert exact(derivative(lambda x: x.asinh(), M(Q(3, 4), 1e200)), Q(4, 5))
    assert exact(derivative(lambda x: x.rootn(4), M(16)), Q(1, 32))
    assert exact(derivative(lambda x: x.rootn(4), M(0.5, 16)), Q(1, 32))
    assert exact(derivative(lambda x: x.rootn(5), M(-243, -200.0) | M(32) | M(500.0, 1024)),
                 Q(1, 405), Q(1, 80), Q(1, 1280))
    assert exact(derivative(lambda x: x ** 3, M(2, 1e200)), 12)


# each op with a closed domain that its derivative's formula does not know: a set across the domain's end and the
# derivative on it, and a point outside
DOMAINS = {
    'log': (lambda x: x.log(), (-2, 1), '[1, inf]', -1),
    'log base 3': (lambda x: x.log(3), (-2.0, 1.0), None, -1.0),
    'log2': (lambda x: x.log2(), (-2, 1), None, -1),
    'log10': (lambda x: x.log10(), (-2, 1), None, -1),
    'log1p': (lambda x: x.log1p(), (-3, 0), '[1, inf]', -3),
    'acosh': (lambda x: x.acosh(), (-3, Fraction(5, 3)), '[3/4, inf]', -3),
    'atanh': (lambda x: x.atanh(), (0, 3), '[1, inf]', 3),
    'acoth': (lambda x: x.acoth(), (0, 2), '[-inf, -1/3]', 0),
    'rootn 4': (lambda x: x.rootn(4), (-2, 1), '[1/4, inf]', -1),
}


@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')  # the points outside are dropped
@pytest.mark.parametrize('name', DOMAINS)
def test_no_derivative_outside_the_domain(name):
    f, across, expected, outside = DOMAINS[name]
    for cls in (MultiInterval, O):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            warnings.simplefilter('error', IndeterminateResultWarning)
            d = derivative(f, cls(*across))
            assert derivative(f, cls(outside)) == cls()
        assert d and (d.inf >= 0 or d.sup <= 0)
        assert expected is None or d == MultiInterval.parse(expected)
        y = f(Dual.variable(DecoratedInterval(cls(*across))))
        assert y.derivative.interval == d
        assert y.value.decoration is y.derivative.decoration is Decoration.TRV


def test_a_set_that_ends_at_a_pole_of_the_derivative_does_not_warn():
    """the part of `(-1, 0]` in log's domain is `[0]`, where `1 / u` has no value: log has warned already"""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        warnings.simplefilter('error', IndeterminateResultWarning)
        assert derivative(lambda x: x.log(), MultiInterval.parse('(-1, 0]')) == MultiInterval()


@pytest.mark.parametrize('name, x', [('asin', (0.25, 0.9)), ('acos', (-0.9, 0.9)), ('atanh', (-0.75, 0.9)),
                                     ('acosh', (1.5, 1e200)), ('acoth', (1.5, 1e200)), ('atan', (-1e200, 3.0)),
                                     ('asinh', (-1e200, 1e180)), ('tanh', (-20.0, 1.0)), ('coth', (1.0, 30.0))])
def test_derivatives_over_a_set_are_tight(name, x):
    """over an interval each of these is the range of f' to a few ulps, in one piece, and com"""
    d = derivative(lambda u: getattr(u, name)(), DecoratedInterval(O(*x)))
    points = [*x, 0.0] if x[0] < 0 < x[1] else x
    ends = [derivative(lambda u: getattr(u, name)(), O(p)) for p in points]
    hull = ends[0].union(*ends[1:]).hull
    assert d.decoration is Decoration.COM and d.interval.is_contiguous
    assert hull.issubset(d.interval)
    for end, tight in ((d.interval.inf, hull.inf), (d.interval.sup, hull.sup)):
        assert abs(end - tight) <= 4 * math.ulp(tight)


def _later(x):
    e = arb(1).exp()
    return e / (2 * (e + 1).sqrt()) * ((2 * x).sin() + 2 * x * (2 * x).cos())


# f, and the derivative of x * df/dy(x, 1) by x
MIXED = {
    'x + y': (lambda x, y: x + y, lambda x: arb(1)),
    'y - x': (lambda x, y: y - x, lambda x: arb(1)),
    'x * y': (lambda x, y: x * y, lambda x: 2 * x),
    'y / x': (lambda x, y: y / x, lambda x: arb(0)),
    'x / y': (lambda x, y: x / y, lambda x: -2 * x),
    'x ** y': (lambda x, y: x ** y, lambda x: 2 * x * x.log() + x),
    'y ** x': (lambda x, y: y ** x, lambda x: 2 * x),
    'later': (lambda x, y: (y.exp() + 1).sqrt() * (2 * x).sin(), _later),
}


@pytest.mark.parametrize('name', sorted(MIXED))
def test_duals_of_two_running_derivatives_mix(name):
    """IV-95: the inner derivative carries its own derivative by the outer variable. before IV-90 the two derivatives
    were added as if by the same variable, `[2]` for the true 1 at `x + y` and `[4.0]` for 6 at `x * y`; and it was an
    error until this"""
    f, true = MIXED[name]
    for x in (MultiInterval(3.0), O(3), O(2, 3), DecoratedInterval(O(2, 3))):
        d = derivative(lambda x: x * derivative(lambda y: f(x, y), x * 0 + 1), x)
        bare = d.interval if isinstance(d, DecoratedInterval) else d
        assert type(d) is type(x) and type(bare) is type(getattr(x, 'interval', x))
        for at in (3, 2, Fraction(5, 2)):
            if at in getattr(x, 'interval', x):
                if type(bare) is O:
                    with ctx.workprec(200):
                        assert _inside(bare, true(_arb(at))), (name, x, d)
                else:
                    assert abs(float(bare.mid()) - float(true(_arb(at)))) < 1e-13 and bare.wid() < 1e-13, (name, d)
        assert not isinstance(d, DecoratedInterval) or d.decoration is Decoration.COM


def test_a_derivative_inside_another_that_does_not_use_its_dual():
    """right before IV-90 too, and no error"""
    for x in (MultiInterval(1.0), O(1, 2), DecoratedInterval(O(1, 2))):
        one = x * 0 + 1
        assert derivative(lambda x: x * derivative(lambda y: y ** 3, one), x) == 3 * one
        assert derivative(lambda x: x ** 2 * derivative(lambda y: y * derivative(lambda z: z * z, one), one), x) == 4 * x
        by_hand = derivative(lambda x: x * derivative(lambda y: y * Dual(y.value.sin(), y.derivative * y.value.cos()), one), x)
        assert by_hand == derivative(lambda y: y * y.sin(), one)


def test_an_outer_dual_that_does_not_vary_is_a_constant_inside():
    """IV-90: times the constant 0 it may meet the inner's Dual, and one the inner function returns by
    itself has the derivative `[0]` by the inner variable (it was the outer's own)"""
    assert derivative(lambda x: x * derivative(lambda y: y * y + x * 0, 3), 1) == MultiInterval(6)
    assert derivative(lambda x: x * derivative(lambda y: x ** 0 * y, 3), 1) == MultiInterval(1)
    assert derivative(lambda x: x + derivative(lambda y: x, 1), 1) == MultiInterval(1)
    assert derivative(lambda x: x + derivative(lambda y: x + y * 0, 1), 1) == MultiInterval(1)
    inner = []
    derivative(lambda x: inner.append(derivative(lambda y: x, DecoratedInterval(O(1)))) or x, DecoratedInterval(O(1, 2)))
    assert inner[0] == Dual.constant(DecoratedInterval(O(0)))  # of an inner function that used the outer Dual
    # what does not vary, but is not proved C1, takes its decoration along
    derivative(lambda x: inner.append(derivative(lambda y: y + x.sqrt() * 0, DecoratedInterval(O(1)))) or x,
               DecoratedInterval(O(0, 1)))
    assert inner[1].interval == O(1) and inner[1].decoration is Decoration.TRV


def test_an_outer_dual_whose_derivative_is_zero_at_a_point_still_varies():
    """IV-90's first build took it for a constant: the function is x + 4/3 x at x >= 0, and it gave `[1]`"""
    # `u ** (1 / 3)` at u = x ** 3 = 0 has a vertical tangent, so the module gives no derivative there
    for x in (MultiInterval(0), DecoratedInterval(O(0))):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', IntervalWarning)
            d = derivative(lambda x: x + derivative(lambda y: abs(y + x ** 3) ** Fraction(4, 3), x.value), x)
        assert (d.interval if isinstance(d, DecoratedInterval) else d).is_empty
        assert not isinstance(d, DecoratedInterval) or d.decoration is Decoration.TRV
    d = derivative(lambda x: x + derivative(lambda y: abs(y + x ** 3) ** Fraction(4, 3), 0), 2)
    assert abs(float(d.mid()) - 7 / 3) < 1e-12
    assert derivative(lambda x: derivative(lambda y: y * x ** 3, 1), 2) == MultiInterval(12)


def _by_hand(y):
    """`y ** 2` by a chain rule of its own: a Dual with no tag"""
    if isinstance(y, _Squared):
        return y.of ** 2
    return Dual(y.value ** 2, 2 * y.value * y.derivative) if isinstance(y, Dual) else y ** 2


class _Squared:
    """a Dual that `_by_hand` squares by the library's rule"""
    def __init__(self, of):
        self.of = of


def _close(a, b):
    a, b = (d.interval if isinstance(d, DecoratedInterval) else d for d in (a, b))
    return bool(a) and bool(b) and max(abs(a.inf - b.inf), abs(a.sup - b.sup)) <= 1e-9 * max(1, abs(b.inf))


@pytest.mark.parametrize('make', [MultiInterval, O, lambda v: DecoratedInterval(O(v))])
def test_an_inner_dual_made_by_hand_is_not_a_constant(make):
    """IV-90's first build: where it met an outer Dual the result was the outer's, so its derivative by y was `[0]`"""
    three = make(3)
    for f in (lambda x, y: _by_hand(y) + x * 0, lambda x, y: x * 0 + _by_hand(y), lambda x, y: _by_hand(y) + x * 0 + y - y):
        assert derivative(lambda x: x * derivative(lambda y: f(x, y), three), make(2)) == make(6)
        assert gradient(lambda x, z: x * z * derivative(lambda y: f(x, y), three), [make(2), make(5)]) == (make(30), make(12))
        assert derivative(lambda x: x * gradient(lambda y, z: z * f(x, y), [three, make(1)])[0], make(2)) == make(6)
    for f in (lambda x, y: _by_hand(y) * x, lambda x, y: x * _by_hand(y), lambda x, y: _by_hand(y) + x,
              lambda x, y: x - _by_hand(y), lambda x, y: x / _by_hand(y), lambda x, y: _by_hand(y) / x,
              lambda x, y: x ** _by_hand(y), lambda x, y: _by_hand(y) ** x, lambda x, y: -(_by_hand(y) * x).exp().rootn(-3),
              lambda x, y: (1 + x * _by_hand(y)).reciprocal() * 2, lambda x, y: x ** 2 + (_by_hand(y) + x) / 3,
              lambda x, y: _by_hand(y) - _by_hand(y) * 7 * x ** 0 + x):
        for at in (0.0, 2):  # as with `y ** 2`, the library's own rule
            by_hand, true = (derivative(lambda x: x * derivative(lambda y: f(x + 1, u(y)), three), make(at))
                             for u in (lambda y: y, _Squared))
            assert _close(by_hand, true), (at, by_hand, true)
            by_hand, true = (gradient(lambda x, z: x * z * gradient(lambda y, w: f(x + 1, u(y)) * 2, [three, three])[0],
                                      [make(at), make(5)]) for u in (lambda y: y, _Squared))
            assert all(map(_close, by_hand, true)), (at, by_hand, true)


def test_a_dual_made_by_hand_before_the_inner_derivative_is_a_constant_to_it():
    def f(x):
        u = _by_hand(x) + x
        return u + derivative(lambda y: u, 1)
    assert derivative(f, 3) == MultiInterval(7)


def test_duals_made_by_hand_in_one_derivative():
    """as before the tags, also in threads, in a generator and after an exception"""
    def f(x):
        return _by_hand(x) + x

    def steps(x):
        yield _by_hand(x)
        yield x

    def fails(x):
        f(x)
        raise ZeroDivisionError

    assert derivative(f, 3) == derivative(lambda x: x + _by_hand(x), 3) == MultiInterval(7)
    assert derivative(lambda x: sum(steps(x), start=x * 0), 3) == MultiInterval(7)
    with pytest.raises(ZeroDivisionError):
        derivative(fails, 3)
    assert derivative(f, 3) == MultiInterval(7)
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(lambda k: derivative(f, k), range(8))) == [MultiInterval(2 * k + 1) for k in range(8)]
        assert derivative(lambda x: sum(pool.map(lambda _: f(x), range(4)), start=x * 0), 3) == MultiInterval(28)


def test_a_copied_dual_keeps_its_derivative_s_tag():
    """it is immutable, so its copy is itself. a copy had no tag, and `[2]` for the true 1"""
    for again in (copy.copy, copy.deepcopy):
        assert derivative(lambda x: x * derivative(lambda y: again(x) + y, 1), 1) == MultiInterval(1)


def test_a_newton_inside_a_derivative_on_its_dual():
    """a bare outer Dual beside newton's decorated one was a TypeError about the two kinds"""
    for x in (MultiInterval(4), DecoratedInterval(O(4))):
        with pytest.raises(NestedDerivativeError):
            derivative(lambda x: x * len(newton(lambda y: y * y - x, MultiInterval(1, 3))), x)


def test_the_nested_use_that_is_wrong_and_not_seen():
    """the documented limit (IV-82, IV-90): a bare set does not say what derivative it is of"""
    assert derivative(lambda x: x * derivative(lambda y: x.value + y, 1), 1) == MultiInterval(1)  # right
    assert derivative(lambda x: x * derivative(lambda y: x.value * y, 1), 1) == MultiInterval(1)  # x * x: truly 2
    x = Dual.variable(1)
    assert (x * derivative(lambda y: x + y, 1)).derivative == MultiInterval(1)  # an outer one made by hand is right (IV-95)


def test_derivatives_in_several_threads_do_not_meet():
    """IV-90's tags are per run, not per thread or process: runs that overlap in time give their own answers"""
    start = threading.Barrier(4)

    def f(x):
        start.wait(timeout=60)  # all four run now
        return x * derivative(lambda y: y ** 3 * x.value, 2) + x ** 2

    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(lambda k: derivative(f, k), range(1, 5)))
    assert got == [MultiInterval(12 * k + 2 * k) for k in range(1, 5)]

    def shared(x):  # one derivative's Dual in several threads
        with ThreadPoolExecutor(4) as pool:
            return sum(pool.map(lambda k: x ** k, range(1, 5)), start=0 * x)
    assert derivative(shared, 2) == MultiInterval(1 + 4 + 12 + 32)


def test_every_op_of_the_table_is_a_dual_method():
    """the table above covers every elementary method of Dual (so a new one needs a row)"""
    methods = {name for name in vars(Dual) if not name.startswith('_')} - {'variable', 'constant', 'value', 'derivative'}
    covered = {name.split()[0] for name in OPS}
    assert methods <= covered, methods - covered


# EXPRESSION TREES

LEAVES = st.one_of(
    st.just((lambda x: x, lambda s: s, 'x')),
    st.integers(-3, 3).map(lambda c: (lambda x, c=c: c, lambda s, c=c: c, str(c))),
)


def _lift(v, x: Dual) -> Dual:
    """a constant leaf as a constant Dual of the variable's class, so the methods apply to it"""
    return v if isinstance(v, Dual) else Dual.constant(type(x.value)(v))


def _lift_arb(v) -> arb_series:
    return v if isinstance(v, arb_series) else arb_series([arb(v)], prec=2)


def _unary(child):
    (f, g, text), which = child
    ours, theirs = {
        'neg': (lambda u: -u, lambda s: -s),
        'sin': (lambda u: u.sin(), lambda s: s.sin()),
        'cos': (lambda u: u.cos(), lambda s: s.cos()),
        'atan': (lambda u: u.atan(), lambda s: s.atan()),
        'hypot1': (lambda u: (u ** 2 + 1).sqrt(), lambda s: (s * s + 1).sqrt()),
        'logsq1': (lambda u: (u ** 2 + 1).log(), lambda s: (s * s + 1).log()),
        'square': (lambda u: u ** 2, lambda s: s * s),
    }[which]
    return (lambda x: ours(_lift(f(x), x)), lambda s: theirs(_lift_arb(g(s))), f'{which}({text})')


def _binary(children):
    (f, g, a), (h, k, b), which = children
    if which == '/':  # a denominator with no zero
        return (lambda x: _lift(f(x), x) / (_lift(h(x), x) ** 2 + 1),
                lambda s: _lift_arb(g(s)) / (_lift_arb(k(s)) * _lift_arb(k(s)) + 1),
                f'({a}) / (({b})**2 + 1)')
    ours = {'+': lambda u, v: u + v, '-': lambda u, v: u - v, '*': lambda u, v: u * v}[which]
    return (lambda x: ours(_lift(f(x), x), _lift(h(x), x)),
            lambda s: ours(_lift_arb(g(s)), _lift_arb(k(s))), f'({a}) {which} ({b})')


expressions = st.recursive(
    LEAVES,
    lambda children: st.one_of(
        st.tuples(children, st.sampled_from(['neg', 'sin', 'cos', 'atan', 'hypot1', 'logsq1', 'square'])).map(_unary),
        st.tuples(children, children, st.sampled_from(['+', '-', '*', '/'])).map(_binary),
    ),
    max_leaves=6,
)


@settings(max_examples=200, deadline=None)
@given(expressions, boxes((-2, 2)))
@example((lambda x: x / (x ** 2 + 1), lambda s: s / (s * s + 1), 'x / (x**2 + 1)'),
         (-1.0, 1.0, Fraction(1, 3)))
def test_expression_encloses_value_and_derivative(expression, box):
    f, g, text = expression
    lo, hi, p = box
    x = Dual.variable(O(lo, hi))
    y = _lift(f(x), x)

    _check(y.value, lambda: _coefficient(_lift_arb(g(_variable(p))), 0), f'{text} at {p}')
    _check(y.derivative, lambda: _coefficient(_lift_arb(g(_variable(p))), 1), f'd/dx {text} at {p}')


# DECORATIONS: the C¹ proof the solver takes

def _decorated(lo, hi) -> Dual:
    return Dual(DecoratedInterval(O(lo, hi)), DecoratedInterval(O(1)))


@pytest.mark.parametrize('name', OPS)
def test_decorated_derivative_is_dac_inside_the_domain(name):
    """on an interval inside the op's domain, off abs's kink, value and derivative are dac or com"""
    ours, _, (a, b) = OPS[name]
    lo, hi = (a + (b - a) / 4, a + (b - a) / 3)
    if name == 'abs':
        lo, hi = 1, 2
    y = ours(_decorated(lo, hi))
    assert y.value.decoration >= Decoration.DAC, (name, y)
    assert y.derivative.decoration >= Decoration.DAC, (name, y)


@pytest.mark.parametrize('f, lo, hi, what', [
    (lambda u: u.sqrt(), 0, 1, 'sqrt at 0: 1 / (2 sqrt 0)'),
    (lambda u: u.rootn(4), 0, 1, 'rootn at 0'),
    (lambda u: u.cbrt(), -1, 1, 'cbrt at 0'),
    (lambda u: u ** Fraction(1, 2), 0, 1, 'pow 1/2 at 0'),
    (lambda u: u ** u, 0, 1, 'u ** u at 0: log 0'),
    (lambda u: u.asin(), 0, 1, 'asin at 1'),
    (lambda u: u.acosh(), 1, 2, 'acosh at 1'),
    (lambda u: 1 / u, -1, 1, 'a pole'),
    (lambda u: u.tan(), 1, 2, "tan's pole"),
])
@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')  # the formula leaves its domain
def test_decorated_not_differentiable_is_trv(f, lo, hi, what):
    y = f(_decorated(lo, hi))
    assert min(y.value.decoration, y.derivative.decoration) is Decoration.TRV, (what, y)


def test_decorated_abs_across_zero_is_def():
    """abs is continuous across 0 (value com) but sign is not (derivative def): not C¹"""
    y = abs(_decorated(-1, 1))
    assert y.value.decoration is Decoration.COM
    assert y.derivative.decoration is Decoration.DEF


# THE TYPE

def test_derivative_helper():
    assert derivative(lambda t: t ** 3, 2) == MultiInterval(12)
    assert derivative(lambda t: 5, MultiInterval(0, 1)) == MultiInterval(0)
    assert derivative(lambda t: t.sin(), O(0)) == O(1)
    with pytest.raises(TypeError, match='not a Dual'):
        derivative(lambda t: t.value, MultiInterval(0, 1))


def test_pow_zero_is_the_constant_one():
    y = Dual.variable(MultiInterval(-1, 1)) ** 0
    assert (y.value, y.derivative) == (MultiInterval(1), MultiInterval(0))


@pytest.mark.parametrize('zero', [0, 0.0, -0.0, Fraction(0)])
@pytest.mark.parametrize('u', [MultiInterval(0), O(0), MultiInterval(-1, 1), DecoratedInterval(MultiInterval(0))])
def test_pow_any_zero_is_the_constant_one(u, zero):
    """`u ** 0` is the constant 1 whatever the zero's type: the chain rule's `0 * u ** -1` is empty
    at u = 0, an unsound derivative (a gap the M16d review's sabotage found, 2026-09-28)"""
    y = Dual.variable(u) ** zero
    assert y.value == _constant(u, 1) and y.derivative == _constant(u, 0)


@pytest.mark.parametrize('kind', ['outward', 'decorated outward'])
@pytest.mark.parametrize('u', [2, 1e300, 1e-300])
@pytest.mark.parametrize('r', [0.1, 1e-20, 0.3])
def test_pow_number_exponent_derivative_encloses(r, u, kind):
    """
    `(u ** r)' = r u ** (r - 1)`, outward, bare and decorated: M15 computed `r - 1` in r's own
    arithmetic, a float rounded to nearest, so the outward derivative missed the true value, 5 of
    these 9 (r, u) in each kind at `04946af` (0.1 with 1e300 and 1e-300, 1e-20 with 2, 0.3 with 1e300
    and 1e-300; python floats; 2026-09-28, found by the M16d critique). a number exponent is a point
    set first. the decorated kind is the M16d review's (a break in that class alone stayed green)
    """
    x = O(u) if kind == 'outward' else DecoratedInterval(O(u))
    d = (Dual.variable(x) ** r).derivative
    d = d if kind == 'outward' else d.interval
    old = ctx.prec
    try:
        ctx.prec = 400
        verdict = _inside(d, _arb(r) * (_arb(u).log() * (_arb(r) - 1)).exp())
    finally:
        ctx.prec = old
    assert verdict is True, f'{r} {u ** (r - 1)!r}: {d}'


_BIG = '1.7976931348623157e+308'


@pytest.mark.parametrize('u, value, derivative', [
    (O(-1), '[1]', '[-1152921504606846976]'),
    # a float base is rounded (pown-huge, 2026-09-29): these three saturate, so they check that it
    # finishes, and `u ** 2 ** 60` would give the same answer as `u ** (2 ** 60 - 1)` there
    (O(2), f'({_BIG}, inf)', f'({_BIG}, inf)'),  # an exact int base saturates the same way (IV-16)
    (O(2.0), f'({_BIG}, inf)', f'({_BIG}, inf)'),
    (O(1e300), f'({_BIG}, inf)', f'({_BIG}, inf)'),
    (O(1e-300), '(0.0, 5e-324)', '(0.0, 5e-324)'),  # the power by halves (IV-82): no 2 ** 60 * 5e-324
    # these tell `n - 1` from `n`: the parity flips the sign, or the power is in range
    (O(-2.0), f'({_BIG}, inf)', f'(-inf, -{_BIG})'),
    (O(-1e-300), '(0.0, 5e-324)', '(-5e-324, 0.0)'),
    (O(1.0000000000000002), '(1.5114276650040605e+111, 1.5114276650040608e+111)',
     '(1.7425574576408943e+129, 1.7425574576408946e+129)'),  # MPFR's, 2026-09-29
])
@pytest.mark.filterwarnings('ignore::multiinterval.errors.PowerLimitWarning')  # O(2) is past the exact-result limit (D-28)
@pytest.mark.parametrize('r', [2.0 ** 60, 2 ** 60, Fraction(2 ** 60)])
def test_pow_integral_exponent_derivative_is_exact(r, u, value, derivative):
    """an integral exponent n is pown and `n - 1` is exact int arithmetic: the float `2.0 ** 60 - 1`
    rounds to `2.0 ** 60`, which gave `(-1) ** (2 ** 60)`, the derivative's sign flipped (M15, found
    2026-09-28). `O(-1)` is an exact int, and `O(2) ** 2 ** 60` an exact power too large to compute;
    a float base is rounded, so it finishes"""
    y = Dual.variable(u) ** r
    assert y.value == O.parse(value) and y.derivative == O.parse(derivative)
    assert repr(y.value) == repr(O.parse(value)) and repr(y.derivative) == repr(O.parse(derivative))


@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')  # pow drops u < 0
def test_pow_number_exponent_nearest_examples():
    """
    the B1 fix in the nearest class (M16d review, 2026-09-28): an integral float exponent is the
    int n, so the derivative `n u ** (n - 1)` is exact where the value is (M15: float ends,
    `[0.6666666666666666, 6.0]`); a tiny r whose float `r - 1` is -1.0 is pow, as `r` itself is,
    not pown(u, -1) (M15: `{ [-inf, -1e-20] , [1e-20, inf] }` over [-1, 1], and a derivative over
    [-2, -1], where the value is empty)
    """
    y = Dual.variable(MultiInterval.parse('[1/3, 3]')) ** 2.0
    assert repr(y.value) == "MultiInterval.parse('[1/9, 9]')"
    assert repr(y.derivative) == "MultiInterval.parse('[2/3, 6]')"
    y = Dual.variable(MultiInterval(-1, 1)) ** 1e-20
    assert y.derivative == MultiInterval.parse('[1e-20, inf)')
    y = Dual.variable(MultiInterval(-2, -1)) ** 1e-20
    assert y.value == y.derivative == MultiInterval()


def test_constants_mix_in():
    x = Dual.variable(MultiInterval(1, 2))
    y = 2 - Fraction(1, 2) * x + MultiInterval(1)
    assert (y.value, y.derivative) == (MultiInterval(2, Fraction(5, 2)), MultiInterval(Fraction(-1, 2)))
    y = 1 / x
    assert y.derivative == MultiInterval(-1, Fraction(-1, 4))


@pytest.mark.parametrize('number', [2, 2.5, Fraction(1, 3), INF, np.float32(0.5), np.int64(3)])
def test_a_constant_takes_a_number(number):
    """IV-99: the numbers `Dual.variable` takes, each as the same point"""
    c = Dual.constant(number)
    assert type(c.value) is MultiInterval
    assert (c.value, c.derivative) == (Dual.variable(number).value, MultiInterval(0))


@pytest.mark.parametrize('bad', [True, np.bool_(True), '2', None, 1j])
def test_a_constant_and_a_variable_refuse_alike(bad):
    with pytest.raises(TypeError) as variable:
        Dual.variable(bad)
    with pytest.raises(TypeError) as constant:
        Dual.constant(bad)
    assert str(constant.value) == str(variable.value)
    assert str(constant.value) == f'expected a MultiInterval, a DecoratedInterval or a number, got {type(bad).__name__}'


@pytest.mark.parametrize('box', [O(1, 3), DecoratedInterval(O(1, 3)), DecoratedInterval(MultiInterval(1, 3))])
@pytest.mark.parametrize('op', [lambda c, x: c * x + c, lambda c, x: x / c, lambda c, x: c ** x])
def test_a_constant_number_inside_a_derivative_is_as_the_number(box, op):
    """IV-99: of the kind of what it runs in, so a decorated box takes it and an outward one encloses"""
    got = derivative(lambda x: op(Dual.constant(0.1), x), box)
    want = derivative(lambda x: op(0.1, x), box)
    assert got == want and type(got) is type(want)
    inner = derivative(lambda x: Dual.constant(0.1).sqrt() * x, box)  # the constant alone computes outward too
    assert inner == _constant(box, 0.1).sqrt()


@pytest.mark.parametrize('decorate', [False, True])
@pytest.mark.parametrize('op', [
    lambda c, x: c ** x, lambda c, x: x ** c, lambda c, x: c ** (c * x), lambda c, x: (c ** x) * (x ** c)])
@pytest.mark.parametrize('number', [0.1, 2.0, 2])
def test_a_nearest_constant_in_a_power_keeps_an_outward_enclosure(number, op, decorate):
    """IV-99: `log u` and `v - 1` of a nearest constant alone rounded to nearest, and missed the true derivative"""
    def of(cls):
        return DecoratedInterval(cls(number)) if decorate else cls(number)
    x = Dual.variable(DecoratedInterval(O(0.1, 0.7)) if decorate else O(0.1, 0.7))
    got, want = op(Dual.constant(of(MultiInterval)), x), op(Dual.constant(of(O)), x)
    assert got == want


class _Subclass(O):
    """a user's subclass of the outward class"""


@pytest.mark.parametrize('op', [
    lambda c, x: 0.5 ** x, lambda c, x: c ** x, lambda c, x: x ** c, lambda c, x: (c ** x) * (x ** c)])
@pytest.mark.parametrize('constant', [_Subclass, MultiInterval])
def test_a_power_keeps_a_users_subclass(op, constant):
    """IV-99: beside a box of a user's subclass of the outward class, a power's derivative has that class"""
    box = _Subclass(0.3, 0.7)
    c = constant(0.5)
    assert type(op(c, box)) is _Subclass
    assert type(derivative(lambda x: op(c, x), box)) is _Subclass
    decorated = derivative(lambda x: op(DecoratedInterval(c), x), DecoratedInterval(box))
    assert type(decorated.interval) is _Subclass


@pytest.mark.parametrize('cls', [O, _Subclass])
def test_an_outward_part_of_a_power_is_left_as_it_is(cls):
    """IV-99: only a nearest set changes class; an outward part keeps its own beside a value of another"""
    part = cls(0.5)
    assert _in_class_of(_Subclass(0.3, 0.7), part) is part
    assert _in_class_of(O(0.3, 0.7), part) is part


@pytest.mark.parametrize('decorate', [False, True])
@pytest.mark.parametrize('c, x', [  # the second pair by sides of 0, where v is named once a step: held before too
    (2.3322894908147522, 1.4044386091364718),
    (1.4044386091364718, 1e200)])
def test_a_nearest_divisor_keeps_an_outward_quotient_enclosed(c, x, decorate):
    """IV-105: `v ** 2` of a nearest divisor alone rounded to nearest, and missed the true derivative"""
    def of(cls, v):
        return DecoratedInterval(cls(v)) if decorate else cls(v)
    truth = -Fraction(c) / Fraction(x) ** 2  # of c / y at x
    seen = []  # the inner derivative at the outer Dual, whose set is then a Dual's
    derivative(lambda a: (seen.append(derivative(lambda y: of(O, c) / y, a)), a)[1], of(MultiInterval, x))
    got = [derivative(lambda y: of(O, c) / y, of(MultiInterval, x)),
           derivative(lambda y: Dual.constant(of(O, c)) / y, of(MultiInterval, x)),
           gradient(lambda a, y: a / y, [of(O, c), of(MultiInterval, x)])[1],
           jacobian(lambda a, y: [a / y], [of(O, c), of(MultiInterval, x)])[0][1],
           seen[0].value,
           derivative(lambda a: derivative(lambda y: of(O, c) / y, a), of(MultiInterval, x))]  # the second derivative
    for d, want in zip(got, [truth] * 5 + [2 * Fraction(c) / Fraction(x) ** 3]):
        s = d.interval if decorate else d
        assert type(s) is O and want in s


@pytest.mark.parametrize('decorate', [False, True])
def test_a_nearest_outer_variable_keeps_an_outward_inner_power_enclosed(decorate):
    """IV-105: an inner `a ** y` on an outer nearest Dual `a` and an outward `y` takes `log a` of the Dual alone"""
    def of(cls, v):
        return DecoratedInterval(cls(v)) if decorate else cls(v)
    seen = []
    derivative(lambda a: (seen.append(derivative(lambda y: a ** y, of(O, 3.0))), a)[1], of(MultiInterval, 2.5))
    s = seen[0].value.interval if decorate else seen[0].value  # d/dy 2.5 ** y at 3
    _check(s, lambda: arb(2.5) ** 3 * arb(2.5).log(), 'd(a ** y)/dy')


def test_kinds_do_not_mix():
    with pytest.raises(TypeError, match='not one of each'):
        Dual(MultiInterval(1), DecoratedInterval(MultiInterval(1)))
    with pytest.raises(TypeError):
        Dual(1, MultiInterval(1))
    with pytest.raises(TypeError):
        _decorated(1, 2) + MultiInterval(1)  # a DecoratedInterval refuses a bare set
    with pytest.raises(TypeError):
        Dual.variable(MultiInterval(1)) + 'a'


def test_immutable():
    x = Dual.variable(MultiInterval(1))
    with pytest.raises(AttributeError):
        x._value = MultiInterval(2)
    with pytest.raises(AttributeError):
        del x._derivative


def test_no_step_functions():
    """floor has no derivative a solver could use: it is not a method of Dual"""
    with pytest.raises(AttributeError):
        Dual.variable(MultiInterval(1)).floor()


def _duals():
    return [Dual.variable(MultiInterval(1, 2)), Dual.variable(OutwardMultiInterval(1, 2)),
            Dual.variable(DecoratedInterval(MultiInterval(1, 2)))]


def test_dual_pickles_and_copies():
    """IV-31: pickle, copy and deepcopy give back an equal Dual of the same part types"""
    import copy
    import pickle
    for d in _duals():
        for e in (pickle.loads(pickle.dumps(d)), copy.copy(d), copy.deepcopy(d)):
            assert type(e) is Dual and e == d
            assert type(e.value) is type(d.value) and type(e.derivative) is type(d.derivative)


def test_dual_equality_and_hash():
    """IV-31: equal parts are an equal, hash-equal Dual; any other part or type is not"""
    for d in _duals():
        same = Dual(d.value, d.derivative)
        assert d == same and not d != same and hash(d) == hash(same) and len({d, same}) == 1
        assert d != Dual(d.value, d.value) and d != Dual(d.derivative, d.derivative)
        assert d.__eq__(3) is NotImplemented and d != 3 and d != d.value


def test_abs_at_an_isolated_zero_is_decorated_dac():
    """the documented exception (IV-76): a function is continuous on a single point, so dac proves nothing there"""
    from multiinterval import DecoratedInterval
    assert str(derivative(abs, DecoratedInterval(MultiInterval(0)))) == '[0]_dac'
    assert str(derivative(abs, DecoratedInterval(MultiInterval(-1, 1)))).endswith('_def')
