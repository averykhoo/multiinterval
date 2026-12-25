"""
multiinterval.solver: interval newton over multi-intervals

the properties, on polynomials built from drawn roots (so every real zero is known, exactly):
* soundness: every zero in x is in a returned `Root`, whatever `tol` and `max_steps`
* a `Root` marked unique holds exactly one of the distinct zeros
* the roots are disjoint, sorted, and inside x
and by example: a simple zero is proved unique; the first newton step splits a piece in two where
the derivative's set holds 0; the step is skipped where f is not C¹ (a function whose derivative's
values would lose a zero there, `abs(x) + x / 2 - 1/4`); close zeros are not claimed unique; poles,
unbounded input and multi-piece input
"""
import functools
import math
import warnings
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import REALS
from multiinterval import StepLimitWarning
from multiinterval import solver
from multiinterval.autodiff import Dual
from multiinterval.autodiff import derivative
from multiinterval.autodiff import gradient
from multiinterval.solver import Root
from multiinterval.solver import newton
from multiinterval.solver import solve

M = MultiInterval
O = OutwardMultiInterval
PI = math.pi


def _polynomial(zeros):
    def f(x):
        y = 1
        for z in zeros:
            y = (x - z) * y
        return y
    return f


def _check_roots(roots, x, zeros):
    """every zero of x is in a Root; each unique Root holds exactly one distinct zero; the Roots are
    disjoint, in order and in x"""
    for z in set(zeros):
        if z in x:
            assert any(z in r.interval for r in roots), (z, roots)
    for r in roots:
        assert r.interval.is_contiguous and r.interval.issubset(x), r
        if r.unique:
            assert sum(z in r.interval for z in set(zeros)) == 1, r
    for a, b in zip(roots, roots[1:]):
        assert a.interval.isdisjoint(b.interval) and a.interval.before(b.interval), (a, b)


zeros_strategy = st.lists(
    st.one_of(st.integers(-5, 5), st.fractions(-5, 5, max_denominator=7),
              st.floats(-5, 5, allow_nan=False, allow_infinity=False)),
    min_size=1, max_size=4)


@settings(max_examples=40, deadline=None)
@given(zeros_strategy, st.sampled_from([M(-6, 6), M(-2, 3), M(0, 1, start_closed=False), M(-6, -1) | M(1, 6)]))
@example([1, 1], M(-6, 6))                       # a double zero
@example([1, 1 + Fraction(1, 10 ** 12)], M(-6, 6))  # two zeros closer than tol
@example([0, 1, -1], M(-6, 6))                   # zeros at the split points
@example([0, 0.0], M(-6, 6))                     # a double zero at 0: newton is linear there
def test_every_zero_is_enclosed(zeros, x):
    _check_roots(newton(_polynomial(zeros), x), x, zeros)


@settings(max_examples=60, deadline=None)
@given(zeros_strategy, st.integers(1, 30), st.sampled_from([1e-3, 1e-10, 0]))
def test_every_zero_is_enclosed_on_a_budget(zeros, max_steps, tol):
    x = M(-6, 6)
    _check_roots(newton(_polynomial(zeros), x, tol=tol, max_steps=max_steps), x, zeros)


@settings(max_examples=25, deadline=None)
@given(st.lists(st.integers(-8, 8), min_size=1, max_size=3, unique=True))
def test_simple_irrational_zeros_are_proved_unique(ns):
    """zeros n + 1/sqrt 2, apart by at least 1 and at no split point: each is one unique Root"""
    c = 2 ** -0.5
    zeros = [n + c for n in ns]
    roots = newton(lambda x: _polynomial(ns)(x - c), M(-10, 10))
    assert len(roots) == len(zeros) and all(r.unique for r in roots), roots
    for r, z in zip(roots, sorted(zeros)):
        assert r.interval.wid() < 1e-12 and abs(r.interval.mid() - z) < 1e-12, (r, z)


def test_sin_zeros():
    roots = newton(lambda x: x.sin(), M(-10, 10))
    assert [r.unique for r in roots] == [True] * 7
    for r, k in zip(roots, range(-3, 4)):
        assert r.interval.wid() <= 2e-15 and abs(r.interval.mid() - k * PI) < 1e-14


def test_the_first_step_splits_the_piece():
    """F'([-10, 10]) = [-20, 20] holds 0, so the step is two pieces: one step, no bisection. an
    interval type would get the hull, the whole piece, and learn nothing"""
    roots = newton(lambda x: x ** 2 - 2, M(-10, 10), max_steps=1)
    assert roots == (Root(OutwardMultiInterval.parse('[-10, -0.09999999999999999)'), False),
                     Root(OutwardMultiInterval.parse('(0.09999999999999999, 10]'), False))


def test_not_c1_is_bisected_not_stepped():
    """abs(x) + x/2 - 1/4 has zeros -1/2 and 1/6 and a kink at 0. on [-1, 3] the midpoint is 1, and
    the derivative's values over the piece are {-1/2, 1/2, 3/2}; a newton step with them gives
    1 - (5/4) / {-1/2, 1/2, 3/2} = {7/2, -3/2, 1/6}, losing -1/2. the decorations say abs's derivative
    is def across 0, so the step does not run there"""
    roots = newton(lambda x: abs(x) + x / 2 - Fraction(1, 4), M(-1, 3))
    _check_roots(roots, M(-1, 3), [Fraction(-1, 2), Fraction(1, 6)])
    assert [r.unique for r in roots] == [True, True]


def test_not_c1_would_lose_a_zero(monkeypatch):
    """the sabotage the test above guards: the step run on a piece where f is not C¹"""
    def smooth(f, piece):
        value, slope, _ = original(f, piece)
        return value, slope, True
    original = solver._evaluate
    monkeypatch.setattr(solver, '_evaluate', smooth)
    roots = newton(lambda x: abs(x) + x / 2 - Fraction(1, 4), M(-1, 3))
    assert not any(Fraction(-1, 2) in r.interval for r in roots)


@pytest.mark.filterwarnings('ignore::multiinterval.errors.EmptySetPropagationWarning')  # the empty step
def test_newton_step_proves_uniqueness_only_without_zero_slope():
    """the three conditions of `_newton_step`'s proof, each on its own"""
    piece = OutwardMultiInterval(0, 4)
    narrowed, proved = solver._newton_step(piece, OutwardMultiInterval(1, 2), 2, OutwardMultiInterval(-1))
    assert proved and narrowed == OutwardMultiInterval(Fraction(5, 2), 3)
    # the same newton set, but 0 in the slope as an isolated point: rolle needs no 0 at all
    slope = OutwardMultiInterval(0) | OutwardMultiInterval(1, 2)
    narrowed, proved = solver._newton_step(piece, slope, 2, OutwardMultiInterval(-1))
    assert not proved and narrowed == OutwardMultiInterval(Fraction(5, 2), 3)
    # an empty newton set: no zero, so none to be unique (the empty set is inside every interior)
    narrowed, proved = solver._newton_step(piece, OutwardMultiInterval(0), 2, OutwardMultiInterval(-1))
    assert not proved and not narrowed
    narrowed, proved = solver._newton_step(piece, OutwardMultiInterval(1, 2), 2, OutwardMultiInterval())
    assert not proved and not narrowed
    # a newton set reaching the piece's end: not inside the interior
    narrowed, proved = solver._newton_step(piece, OutwardMultiInterval(1, 2), 2, OutwardMultiInterval(-2))
    assert not proved and narrowed == OutwardMultiInterval(3, 4)


def test_a_jump_is_caught_by_the_value_decoration():
    """sign(x) with its derivative 0, a true enclosure of the derivative wherever there is one: the
    derivative's decoration is com, only the value's (def across the jump) says f is not C¹. a step
    on [-1, 0] from -1/2 would find no t with t * 0 = 1 and drop the zero at 0"""
    def step(x):
        return Dual(x.value.sign(), x.derivative * 0) if isinstance(x, Dual) else x.sign()
    roots = newton(step, M(-1, 1))
    assert any(0 in r.interval for r in roots), roots


def test_a_point_is_unique_only_when_f_is_exactly_zero():
    """sin(1) - sin(1) + 1e-300 is 1e-300, but its enclosure holds 0: not a proved zero"""
    assert newton(lambda x: x.sin() - x.sin() + 1e-300, 1) == (Root(OutwardMultiInterval(1), False),)
    assert newton(lambda x: x - 1, 1) == (Root(OutwardMultiInterval(1), True),)


def _evaluations(monkeypatch, f, x, **kwargs):
    count = [0]
    original = solver._evaluate

    def counted(f, piece):
        count[0] += 1
        return original(f, piece)
    monkeypatch.setattr(solver, '_evaluate', counted)
    newton(f, x, **kwargs)
    return count[0]


def test_evaluation_budgets(monkeypatch):
    """the costs the termination rules keep down (2026-09-27: 57, 57, 5 and 49 evaluations): the
    magnitude split on wide pieces (743 for the reals without it), and the cap on newton past tol at
    a double zero (922 without it, into the subnormals)"""
    assert _evaluations(monkeypatch, lambda x: x ** 2 - 2, REALS) <= 80
    assert _evaluations(monkeypatch, lambda x: x ** 2 - 2, M(-1e300, 1e300)) <= 80
    assert _evaluations(monkeypatch, lambda x: x ** 2 - 2, M(-1, 1e300)) <= 80
    assert _evaluations(monkeypatch, lambda x: x - 3e-5, M(0, 1e300)) <= 10
    assert _evaluations(monkeypatch, lambda x: x ** 2 * (x - 3), M(-6, 6)) <= 80


@pytest.mark.parametrize('sign', [1, -1])
def test_the_magnitude_split_goes_below_one(monkeypatch, sign):
    """
    owner 2026-10-04 (references/owner-questions-2026-10-03/solver.md §10.2): newton splits a piece
    by its exponents below 1 in magnitude too, both signs. `x ** 2 - 1e-40` on `[-1, 1]`: the first
    step leaves `[5e-41, 1]` and its mirror, which halving by width took 132 calls of f to bring to
    tol, both zeros unproved and a million times too wide; the split takes 28 calls and proves both
    (2026-10-04). a piece from 0 to at most 1 has no exponent to split at and is left alone
    """
    f = lambda x: x ** 2 - Fraction(1, 10 ** 40)  # noqa: E731
    roots = newton(f, M(-1, 1))
    assert [r.unique for r in roots] == [True, True]
    assert sign * Fraction(1, 10 ** 20) in roots[(1 + sign) // 2].interval
    assert all(r.interval.wid() < 1e-30 for r in roots)
    assert _evaluations(monkeypatch, f, M(-1, 1)) <= 25
    split = solver._magnitude_split
    piece = M(sign * 5e-41, sign) if sign > 0 else M(-1, -5e-41)
    point = split(piece, below_one=True)
    assert point in piece and point not in (piece.inf, piece.sup) and split(piece) is None
    assert split(M(0, sign) if sign > 0 else M(-1, 0), below_one=True) is None
    assert split(M(sign * 0.5, sign) if sign > 0 else M(-1, -0.5), below_one=True) is None  # within 16


@pytest.mark.parametrize('sign', [1, -1])
def test_a_wide_piece_within_tol_is_still_stepped(sign):
    """the split below 1 must not cost a proof the step made: a piece wide in magnitude but already
    within tol gets the newton step before it is output, so the small zero of `(x - 3)(x - 1e-25)`
    on `[1e-30, 4]` is proved unique, as before the split (2026-10-04: unproved `[1e-30, 3.6e-15]`
    without the step)"""
    small = sign * Fraction(1, 10 ** 25)
    x = M(1e-30, 4) if sign > 0 else M(-4, -1e-30)
    roots = newton(lambda t: (t - 3 * sign) * (t - small), x)
    assert [r.unique for r in roots] == [True, True]
    assert all(r.interval.wid() < 1e-30 for r in roots)
    assert any(small in r.interval for r in roots)


def test_a_piece_wider_than_the_doubles():
    """HANDOFF item newton-width: the halving test was `width <= piece.wid() / 2`, int true division,
    which raised OverflowError on an exact piece wider than the doubles at the first step that
    narrowed without proving (`[10 ** 400, 10 ** 401]` here, the first step); now `2 * width <=
    piece.wid()`, as `solve`'s."""
    f = lambda x: x ** 2 - 9 * 10 ** 800  # noqa: E731
    x = M(10 ** 400, 10 ** 401)
    first = newton(f, x, max_steps=1)
    assert len(first) == 1 and not first[0].unique and 3 * 10 ** 400 in first[0].interval
    assert first[0].interval.wid() < x.wid()
    proved = newton(f, x, max_steps=3)
    assert len(proved) == 1 and proved[0].unique and 3 * 10 ** 400 in proved[0].interval


def _short(f, bits=10_000):
    """f, failing on an exact end of more than `bits` bits: where the ends grow at every step the call never
    comes back, and this stops it without a timer"""
    def g(x):
        s = x.value.interval if isinstance(x, Dual) else x
        for v in (cut.value for cut in s.cuts if not isinstance(cut.value, float)):
            assert v.numerator.bit_length() + v.denominator.bit_length() <= bits, 'the exact ends grow'
        return f(x)
    return g


_ROOT2, _W = Fraction(14142135623730950488, 10 ** 19), Fraction(1, 10 ** 18)
_E16, _E20, _E60 = 2 * 10 ** 16, 10 ** 20, 10 ** 60
NO_DOUBLE_INSIDE = {  # f, the ends, and the zero where it is multiple (else it is irrational, and simple)
    'sqrt 2': (lambda x: x * x - 2, _ROOT2 - _W, _ROOT2 + _W, None),
    'sqrt 2e16': (lambda x: x ** 2 - (_E16 ** 2 + 2 * _E16 + 3), _E16 + Fraction(1, 2), _E16 + Fraction(3, 2), None),
    'sqrt 1e20': (lambda x: x * x - (_E20 ** 2 + 4 * _E20 + 5), _E20 + 1, _E20 + 5, None),
    'sqrt 1e60': (lambda x: x * x - (_E60 ** 2 + 4 * _E60 + 5), _E60 + 1, _E60 + 5, None),
    'long coefficient': (lambda x: x * x * Fraction(3 ** 700 + 1, 3 ** 700) - 2, _ROOT2 - _W, _ROOT2 + _W, None),
    'double': (lambda x: (x - _E20 - Fraction(7, 3)) ** 2, _E20 + 1, _E20 + 5, _E20 + Fraction(7, 3)),
    'triple': (lambda x: (x - _E20 - Fraction(7, 3)) ** 3, _E20 + 1, _E20 + 5, _E20 + Fraction(7, 3)),
    'triple 1e60': (lambda x: (x - _E60 - Fraction(7, 3)) ** 3, _E60 + 1, _E60 + 5, _E60 + Fraction(7, 3)),
}


@pytest.mark.parametrize('sign', [1, -1])
@pytest.mark.parametrize('name', NO_DOUBLE_INSIDE)
def test_exact_ends_with_no_double_inside(name, sign):
    """IV-76: every step was exact, with ends several times longer than the last one's, so newton never returned,
    whatever `max_steps`. an irrational zero is in its root by f's change of sign across it"""
    f, lo, hi, multiple = NO_DOUBLE_INSIDE[name]
    x = M(lo, hi) if sign > 0 else M(-hi, -lo)
    root, = newton(_short(lambda t: f(sign * t)), x)
    piece = root.interval
    assert root.unique is (multiple is None)
    assert piece.issubset(x) and piece.wid() <= 1e-10
    if multiple is None:
        assert f(sign * Fraction(piece.inf)) * f(sign * Fraction(piece.sup)) < 0
    else:
        assert sign * multiple in piece


def test_shorten():
    """outward, onto a grid of 128 significant bits or of tol / 2 ** 20; short ends, floats and points stay"""
    long = Fraction(1, 3 ** 200)
    for s in (O(1.5, 2.5), O(Fraction(1, 3), 7), O(1 + long), O(), O(-math.inf, 2)):
        assert solver._shorten(s, 1e-10) == s
    for s in (O(1 + long, 2 + long), O(-2 - long, -1 - long), O(1 + long, math.inf), O(1.5, 2 + long),
              O(1 + long, 2 - long) | O(3 + long) | O(3 + 2 * long, 4), O(10 ** 90 + long, 10 ** 90 + 1 + long),
              O(Fraction(1, 3 ** 400), long)):
        for tol in (0, 1e-10, Fraction(1, 10 ** 60), math.inf):
            t = solver._shorten(s, tol)
            assert s.issubset(t) and s != t and solver._shorten(t, tol) == t
            if s.is_finite:
                room = Fraction(max(abs(s.inf), abs(s.sup))) / 2 ** 126
                assert t.wid() - s.wid() <= (min(room, Fraction(tol)) if 0 < tol < 1 else room)


@pytest.mark.parametrize('sign', [1, -1])
def test_exact_ends_outside_the_doubles_are_split(monkeypatch, sign):
    """IV-76: an exact lower end below the smallest double counted as 1, so the split point was the piece's own
    upper end and the piece was given up on; past the largest double there was no split by exponents"""
    tiny, huge = Fraction(1, 10 ** 400), 10 ** 400
    for lo, hi, zeros in ((tiny, 1, [Fraction(1, 2), Fraction(1, 3), Fraction(3, 4)]), (tiny, 16, [Fraction(3, 2)]),
                          (tiny ** 2, tiny, [7 * tiny ** 2]), (huge, huge ** 2, [7 * huge]), (1, huge, [3])):
        x = M(lo, hi) if sign > 0 else M(-hi, -lo)
        f = _polynomial([sign * z for z in zeros])
        roots = newton(_short(f), x, max_steps=200)
        assert [r.unique for r in roots] == [True] * len(zeros)
        _check_roots(roots, x, [sign * z for z in zeros])
        assert _evaluations(monkeypatch, f, x) <= 100


def test_a_width_of_inf_is_not_a_halved_one(monkeypatch):
    """IV-76: `2 * inf <= inf`, so a piece with float ends more than the largest double apart, which newton did not
    narrow, counted as halved and was stepped again until `max_steps`: one unproved piece, the whole of x"""
    x, f = M(-1.7e308, 1.7e308), _polynomial([-1, 0, 1])
    roots = newton(f, x)
    _check_roots(roots, x, [-1, 0, 1])
    assert sum(r.unique for r in roots) >= 2 and all(r.interval.wid() <= 1e-9 for r in roots)
    assert _evaluations(monkeypatch, f, x) <= 300


_any_size = st.one_of(st.floats(allow_nan=False), st.integers(-3, 3), st.builds(
    lambda m, e: m * Fraction(10) ** e, st.fractions(-9, 9, max_denominator=9), st.integers(-700, 700)))


@settings(max_examples=200, deadline=None)
@given(st.lists(_any_size, min_size=2, max_size=2, unique=True), st.booleans(), st.booleans())
@example([Fraction(1, 10 ** 400), 2], False, True)
@example([-2, -Fraction(1, 10 ** 400)], True, False)
@example([10 ** 400, 10 ** 500], True, False)
def test_the_magnitude_split_is_strictly_inside(ends, closed, below_one):
    """so neither half is empty, and a piece is never given up on for its split point"""
    piece = O(min(ends), max(ends), start_closed=closed, end_closed=closed)
    point = solver._magnitude_split(piece, below_one)
    if point is not None:
        assert piece.inf < point < piece.sup
        left, right = solver._bisect(piece, below_one)
        assert left | right == piece and left.sup == point == right.inf


def test_tol_stops_refining():
    """f = 0: every point is a zero, so only tol stops the bisection (the split points are exact
    zeros, the pieces between them unproved)"""
    roots = newton(lambda x: 0, M(0, 1), tol=0.25)
    assert len(roots) == 9 and all(r.interval.wid() <= 0.25 for r in roots)


def test_close_zeros():
    """zeros 1e-12 apart are told apart, each proved unique; zeros closer than the doubles can tell
    (2 ** -60) are one Root, not claimed unique"""
    zeros = [1, 1 + Fraction(1, 10 ** 12)]
    roots = newton(_polynomial(zeros), M(-6, 6))
    _check_roots(roots, M(-6, 6), zeros)
    assert [r.unique for r in roots] == [True, True]
    zeros = [Fraction(1, 3), Fraction(1, 3) + Fraction(1, 2 ** 60)]
    roots = newton(_polynomial(zeros), M(-6, 6))
    _check_roots(roots, M(-6, 6), zeros)
    assert any(all(z in r.interval for z in zeros) and not r.unique for r in roots), roots


def test_poles():
    assert newton(lambda x: 1 / x, M(-1, 1)) == ()
    roots = newton(lambda x: 1 / x - x, M(-2, 2))
    assert [r.unique for r in roots] == [True, True]
    assert -1 in roots[0].interval and 1 in roots[1].interval


def test_not_differentiable_at_the_zero():
    roots = newton(lambda x: x.sqrt(), M(-1, 1))
    assert any(0 in r.interval for r in roots)
    roots = newton(lambda x: x.cbrt() - 1, M(0, 8))
    assert len(roots) == 1 and roots[0].unique and 1 in roots[0].interval


def test_unbounded_and_multi_piece_input():
    roots = newton(lambda x: x ** 2 - 2, REALS)
    assert [r.unique for r in roots] == [True, True]
    assert [round(float(r.interval.mid()), 12) for r in roots] == [-1.414213562373, 1.414213562373]
    roots = newton(lambda x: x.exp() - 2, REALS)
    assert len(roots) == 1 and roots[0].unique and abs(roots[0].interval.mid() - math.log(2)) < 1e-15
    x = M(-5, -1) | M(0, 1, start_closed=False) | M(1.2, 5)
    roots = newton(lambda x: x ** 2 - 2, x)
    assert len(roots) == 2 and all(r.interval.issubset(x) for r in roots)
    assert newton(lambda x: x ** 2 - 2, M(-1, 1) | M(2, 3)) == ()


def test_exact_zero_at_a_point():
    assert newton(lambda x: x - 1, 1) == (Root(OutwardMultiInterval(1), True),)
    assert newton(lambda x: x - 1, 2) == ()
    roots = newton(lambda x: x ** 3 - x, M(-5, 5))
    for z in (-1, 0, 1):
        assert any(z in r.interval and r.unique for r in roots), (z, roots)


def test_constant_functions():
    assert newton(lambda x: 1, M(0, 1)) == ()
    roots = newton(lambda x: 0, M(0, 1), tol=0.1)
    assert M(0, 1).issubset(M().union(*(r.interval for r in roots)))
    assert all(r.interval.is_degenerate for r in roots if r.unique), roots  # the split points


def test_results_are_outward():
    roots = newton(lambda x: x ** 2 - 2, M(0, 2))
    assert type(roots[0].interval) is OutwardMultiInterval


def test_arguments_are_checked():
    with pytest.raises(TypeError, match='MultiInterval or a number'):
        newton(lambda x: x, 'nope')
    with pytest.raises(TypeError, match='not a Dual or a number'):
        newton(lambda x: x.value, M(0, 1))


def test_warnings_stay_inside(recwarn):
    """1/x at the piece [0] is an indeterminate point: silenced inside, and nothing leaks"""
    newton(lambda x: 1 / x - 1, M(0, 2))
    assert not recwarn.list


def test_root_is_a_frozen_dataclass_that_unpacks():
    """IV-30: a frozen dataclass (no tuple), `interval, unique = root` still works, hashable, picklable"""
    import dataclasses
    import pickle
    root = Root(MultiInterval(1, 2), True)
    interval, unique = root
    assert (interval, unique) == (root.interval, root.unique) == (MultiInterval(1, 2), True)
    assert dataclasses.is_dataclass(root) and not isinstance(root, tuple)
    with pytest.raises(dataclasses.FrozenInstanceError):
        root.unique = False
    assert hash(root) == hash(Root(MultiInterval(1, 2), True)) and pickle.loads(pickle.dumps(root)) == root
    assert repr(root) == f'Root(interval={MultiInterval(1, 2)!r}, unique=True)'


def test_a_numpy_float32_tol_on_exact_ends():
    """IV-76: `Fraction` refuses a float32, and a long exact end asks for tol as one"""
    np = pytest.importorskip('numpy')
    x = MultiInterval(10 ** 20, 2 * 10 ** 20)

    def f(v):
        return v * v - 2 * 10 ** 40
    tol = np.float32(1e-3)
    assert newton(f, x, tol=tol) == newton(f, x, tol=float(tol))


@pytest.mark.parametrize('tol', [10 ** 400, Fraction(10 ** 400), math.inf], ids=['int', 'Fraction', 'inf'])
def test_an_int_tol_past_the_doubles(tol):
    """IV-97: an OverflowError, once a step left an exact end of more than 256 bits"""
    c = 1 + Fraction(1, 3 ** 200)
    x = MultiInterval(c, 2)
    (root,) = newton(lambda v: (v - c) * (v - 3), x, tol=tol)
    assert c in root.interval and root.interval.issubset(x)
    boxes = solve(lambda u, v: ((u - c) * (u - 3), v - u), [x, x], tol=tol)
    assert any(c in b.box[0] and c in b.box[1] for b in boxes)


@pytest.mark.parametrize('f', [lambda x: x.asinh() - 461, lambda x: x.acosh() - 461])
def test_a_simple_zero_far_out_is_proved(f):
    """asinh' and acosh' squared x, which overflows, so they were 0 there and proved nothing (IV-82)"""
    root, = newton(f, MultiInterval(1e199, 1e201))
    assert root.unique and root.interval.inf < 8.104498789632489e199 and root.interval.wid() < 1e185


def test_a_zero_of_tanh_near_one_is_proved():
    """`1 - tanh ** 2` had no digits left there (IV-82)"""
    root, = newton(lambda x: x.tanh() - (1 - 2.0 ** -50), MultiInterval(0, 30))
    assert root.unique


def _one(x):
    """1 as a point of x's kind, for an inner derivative in a function that `newton` calls"""
    return DecoratedInterval(OutwardMultiInterval(1)) if isinstance(x, Dual) else OutwardMultiInterval(1)


def test_a_derivative_inside_on_newton_s_own_dual():
    """`x * d/dy (x + y) - 3` is x - 3. before IV-90 the inner derivative was 2 for 1, and newton gave `()`, no zero"""
    for inner in (lambda x: derivative(lambda y: x + y, _one(x)),
                  lambda x: gradient(lambda a, b: a * b + x, [_one(x)] * 2)[0]):
        assert newton(lambda x: x * inner(x) - 3, MultiInterval(0, 10)) == (Root(OutwardMultiInterval(3), True),)
        assert inner(OutwardMultiInterval(3)) == OutwardMultiInterval(1)  # at a point there is no outer Dual


def _by_hand(y):
    return Dual(y.value ** 2, 2 * y.value * y.derivative) if isinstance(y, Dual) else y ** 2


def test_a_dual_made_by_hand_in_a_derivative_inside():
    """each has its zero at 2. IV-90's first build lost both: the inner derivative was `[0]`"""
    root, = newton(lambda x: x * derivative(lambda y: _by_hand(y) + x * 0, _one(x) * 3) - 12, MultiInterval(0, 10))
    assert root.unique and 2 in root.interval
    root, = newton(lambda x: x * derivative(lambda y: _by_hand(y) * x, _one(x) * 3) - 24, MultiInterval(0, 10))
    assert root.unique and 2 in root.interval


def test_a_derivative_inside_apart_from_newton_s_dual():
    root, = newton(lambda x: x * derivative(lambda y: y ** 3, _one(x)) - 9, MultiInterval(0, 10))
    assert root == Root(OutwardMultiInterval(3), True)


@pytest.mark.parametrize('run', [lambda f, **k: newton(f, M(0, 3), **k), lambda f, **k: solve(lambda x: [f(x)], [M(0, 3)], **k),
                                 lambda f, **k: solve(lambda x, y: (f(x), y), [M(0, 3), M(0)], **k)])
def test_tol_and_max_steps_are_checked_before_f_is_called(run):
    """IV-97: a nan or negative tol bisected down to the floats, and a negative max_steps gave the box back, unproved"""
    def never(x):
        raise AssertionError('called')
    for tol in (math.nan, -1, -5e-324, Fraction(-1, 3), -math.inf, np.float32('nan'), Decimal('nan'), Decimal('sNaN'), Decimal(-1)):
        with pytest.raises(ValueError, match='tol must be a number >= 0, got '):
            run(never, tol=tol)
    for tol in ('1e-3', None, 1j, True, M(1), np.timedelta64(1, 's')):
        with pytest.raises(TypeError, match='tol must be a real number, got '):
            run(never, tol=tol)
    for steps in (-1, np.int64(-1), -10 ** 5000, -0.5, math.nan, -math.inf, Decimal('nan')):
        with pytest.raises(ValueError, match='max_steps must be a number >= 0, got '):
            run(never, max_steps=steps)
    for steps in ('5', None, True, 1j, M(5), np.timedelta64(5, 's')):
        with pytest.raises(TypeError, match='max_steps must be a real number, got '):
            run(never, max_steps=steps)

    def f(x):
        return x * x - 2
    for tol in (0, 1e-3, Fraction(1, 1000), 10 ** 400, math.inf, np.float32(1e-3), np.int64(1)):
        assert any(1.4142135623730951 in _hull(r) for r in run(f, tol=tol)), tol
    for steps in (0, 1, np.int32(50)):
        assert any(1.4142135623730951 in _hull(r) for r in run(f, max_steps=steps)), steps
    # any real number will do, as an equal one of another type does
    assert run(f, tol=Decimal('1e-9')) == run(f, tol=Fraction(1, 10 ** 9))
    assert run(f, tol=Decimal('inf')) == run(f, tol=math.inf)
    for steps, same in ((1e6, 10 ** 6), (math.inf, 10 ** 6), (3.5, 3), (Fraction(3), 3), (Decimal(3), 3), (np.float64(3), 3)):
        assert run(f, max_steps=steps) == run(f, max_steps=same), steps


def _hull(root):
    """the first coordinate of a `Root` or a `RootBox`, both ends closed"""
    s = root.interval if isinstance(root, Root) else root.box[0]
    return M(s.inf, s.sup)


# RUNNING OUT OF max_steps (IV-100)

def _flat(x):
    return x * 0  # zero everywhere: a continuum, never finished


def _squares(x, y):
    return x * 0, y * 0


STEP_CALLS = {'newton': lambda **kw: newton(_flat, M(-1, 1), **kw),
              'solve, one variable': lambda **kw: solve(lambda x: (_flat(x),), [M(-1, 1)], **kw),
              'solve, two': lambda **kw: solve(_squares, [M(-1, 1)] * 2, **kw)}


@pytest.mark.parametrize('call', STEP_CALLS.values(), ids=STEP_CALLS)
def test_running_out_of_the_default_max_steps_warns_once_at_the_caller(call, monkeypatch):
    """one `StepLimitWarning` a call, at the line that called, for the default limit or more. the default is
    lowered for the test: the rule is read from `_MAX_STEPS` when the call stops"""
    monkeypatch.setattr(solver, '_MAX_STEPS', 30)
    with pytest.warns(StepLimitWarning, match='reached max_steps') as caught:
        roots = call(max_steps=30)
    assert [(w.category, w.filename) for w in caught] == [(StepLimitWarning, __file__)]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', StepLimitWarning)
        assert call(max_steps=30) == roots
    with pytest.warns(StepLimitWarning):
        call(max_steps=31)


@pytest.mark.parametrize('call', STEP_CALLS.values(), ids=STEP_CALLS)
def test_a_max_steps_below_the_default_is_silent(call):
    """the caller's own budget (the gate makes the library's warnings errors, so one here fails)"""
    assert call(max_steps=1) and call(max_steps=200)


def test_the_default_max_steps_warns():
    """the signature's own default, and `tol` = 0 so that nothing is narrow enough to output"""
    with pytest.warns(StepLimitWarning) as caught:
        roots = newton(_flat, M(-1, 1), tol=0)
    assert len(caught) == 1 and caught[0].filename == __file__
    assert _hull(roots[0]).inf == -1 and max(r.interval.sup for r in roots) == 1


def test_a_finished_call_does_not_warn(monkeypatch):
    """a call whose last piece is the limit's last has nothing left, so it says nothing (`abs(x)` on [-1, 1]: how
    many pieces it takes is found first)"""
    pieces = 1
    while newton(abs, M(-1, 1), max_steps=pieces) != newton(abs, M(-1, 1)):
        pieces += 1
    monkeypatch.setattr(solver, '_MAX_STEPS', 1)
    with pytest.warns(StepLimitWarning):
        newton(abs, M(-1, 1), max_steps=pieces - 1)
    assert newton(abs, M(-1, 1), max_steps=pieces) == newton(abs, M(-1, 1), max_steps=math.inf)


@pytest.mark.parametrize('f', [lambda x: abs(x) - x, _flat], ids=['abs(x) - x', 'f = 0'])
def test_a_continuum_alternates_unique_points_and_unproved_pieces(f):
    """what `newton`'s docstring says of a continuum: unproved pieces of width up to `tol`, with a unique single
    point on every split and end between them, so about half of the `Root`s are `unique` (IV-100)"""
    roots = newton(f, M(0, 1), tol=1e-2)
    assert [r.unique for r in roots] == [True, False] * 128 + [True]
    assert all(r.interval.inf == r.interval.sup for r in roots[::2])
    assert all(0 < r.interval.sup - r.interval.inf <= 1e-2 for r in roots[1::2])
    assert functools.reduce(lambda a, r: a | r.interval, roots, M()) == M(0, 1)


def test_a_step_limit_inside_the_function_of_another_solver_is_silent(monkeypatch):
    """the library's warnings inside f are not the caller's"""
    monkeypatch.setattr(solver, '_MAX_STEPS', 5)

    def f(x):
        newton(_flat, M(-1, 1), max_steps=5)
        return x - 1
    assert newton(f, M(0, 3), max_steps=math.inf)
