"""
to nearest, an open rounded end is closed when the double it rounded to is in the exact set (D-175, IV-106)

the oracle is independent of the library: membership of one double in the exact set, decided with Fractions for the
arithmetic (does the operand meet the preimage of d), and with MPFR at 2400 bits (a function of a subnormal differs from it past 2100) for the functions (is d strictly
between the values at the operands' ends). a property takes open operands, where both directions hold: a finite float
end of a piece that is no point is closed exactly when its double is in the exact set. a point is left out: rounding
that squeezes a piece onto one double keeps it (D-26). where the exact set itself has closed ends inside an open
operand's image (`%`), or a piece can be narrower than a double (the far hull), only "open means not in the set" holds:
a closed end that rounds past its own value stays closed, as before
"""
import math
from fractions import Fraction

import gmpy2
import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

import multiinterval as mi
from multiinterval import MultiInterval as M
from multiinterval import OutwardMultiInterval as O
from multiinterval import elementary
from multiinterval import reverse
from multiinterval import rounding
from multiinterval.errors import PrecisionLimitWarning

pytestmark = pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')

P = M.parse


def floats(lo=-20.0, hi=20.0):
    """doubles whose sums, products and values fall between doubles, and neighbours of round ones"""
    return st.one_of(
        st.integers(int(lo * 10), int(hi * 10)).map(lambda k: k / 10),
        st.floats(lo, hi),
        st.tuples(st.sampled_from([0.1, 0.5, 1.0, 2.0, 3.0]), st.integers(-3, 3))
        .map(lambda t: t[0] + t[1] * math.ulp(t[0])).filter(lambda v: lo <= v <= hi),
    )


def intervals(ends):
    """`(a, b)` with a < b"""
    return st.tuples(ends, ends).filter(lambda t: t[0] != t[1]).map(lambda t: tuple(sorted(t)))


def opened(a, b):
    return M(a, b, start_closed=False, end_closed=False)


FLOATS = intervals(floats())
MIXED = intervals(st.one_of(floats(), st.fractions(-20, 20, max_denominator=30)))
POSITIVE = intervals(floats(0.1, 20.0))


def check(result, member, where=lambda d: True, both=True):
    """each finite float end of a piece that is no point is closed exactly when `member(d)`, or with `both=False` at
    least when it is"""
    for piece in result.pieces:
        lo, hi = piece.inf, piece.sup
        if lo == hi:
            continue
        for d, closed in ((lo, piece.inf_closed), (hi, piece.sup_closed)):
            if type(d) is float and not math.isinf(d) and where(d):
                inside_set = member(d)
                assert closed == inside_set if both else closed or not inside_set, \
                    (result, d, 'closed' if closed else 'open')


# THE EXACT ORACLES

def meets(a, lo, hi):
    """whether the open interval a meets the open interval (lo, hi), exactly"""
    return max(Fraction(a[0]), lo) < min(Fraction(a[1]), hi)


def inside(a, v):
    return Fraction(a[0]) < v < Fraction(a[1])


def times(k, a):
    return tuple(sorted((k * Fraction(a[0]), k * Fraction(a[1]))))


def over(k, a):
    """the pieces of `k / y` for y in the open a without 0, k != 0"""
    lo, hi = Fraction(a[0]), Fraction(a[1])
    parts = [(lo, min(hi, 0)), (max(lo, 0), hi)]
    out = []
    for u, v in parts:
        if u < v:
            ends = [k / e if e else (math.inf if (k > 0) == (e is u) else -math.inf) for e in (u, v)]
            out.append(tuple(sorted(ends)))
    return out


def in_sum(d, a, b):
    return meets(a, Fraction(d) - Fraction(b[1]), Fraction(d) - Fraction(b[0]))


def in_product(d, a, b):
    if d == 0:
        return inside(a, 0) or inside(b, 0)
    return any(meets(a, lo, hi) for lo, hi in over(Fraction(d), b))


def in_quotient(d, a, b):
    if d == 0:
        return inside(a, 0)
    return meets(a, *times(Fraction(d), (min(b[0], 0), min(b[1], 0)))) \
        or meets(a, *times(Fraction(d), (max(b[0], 0), max(b[1], 0))))


def product_hull(a, b):
    corners = [Fraction(x) * Fraction(y) for x in a for y in b]
    return min(corners), max(corners)  # open boxes: x * y has no local extremum, so its image is open


@pytest.mark.parametrize('operands', [FLOATS, MIXED], ids=['floats', 'mixed'])
@settings(max_examples=150)
@given(data=st.data())
def test_arithmetic(operands, data):
    a, b = data.draw(operands), data.draw(operands)
    A, B = opened(*a), opened(*b)
    check(A + B, lambda d: in_sum(d, a, b))
    check(A - B, lambda d: in_sum(d, a, (-b[1], -b[0])))
    check(A * B, lambda d: in_product(d, a, b))
    check(A / B, lambda d: in_quotient(d, a, b))
    check(A.reciprocal(), lambda d: d != 0 and inside(a, 1 / Fraction(d)))


@settings(max_examples=200)
@given(a=intervals(floats()), distance=st.one_of(floats(0.0, 20.0), st.sampled_from([1e-23, 5e-324, 0.1])))
@example(a=(-4.1, 4.0), distance=1e-23)
def test_expand(a, distance):
    lo, hi = Fraction(a[0]) - Fraction(distance), Fraction(a[1]) + Fraction(distance)
    check(opened(*a).expand(distance), lambda d: lo < Fraction(d) < hi)


@settings(max_examples=100)
@given(a=intervals(floats()), b=intervals(floats()))
def test_cancel(a, b):
    """`x + b` lies in the open a for x strictly inside `(a1 - b1, a2 - b2)` when b is closed"""
    if Fraction(a[1]) - Fraction(a[0]) <= Fraction(b[1]) - Fraction(b[0]):
        return
    for method, sign in (('cancel_minus', 1), ('cancel_plus', -1)):
        c = b if sign == 1 else (-b[1], -b[0])
        lo, hi = Fraction(a[0]) - Fraction(c[0]), Fraction(a[1]) - Fraction(c[1])
        check(getattr(opened(*a), method)(M(*b)), lambda d: lo < Fraction(d) < hi)


@pytest.mark.parametrize('operands', [FLOATS, MIXED], ids=['floats', 'mixed'])
@settings(max_examples=100)
@given(data=st.data())
def test_fma(operands, data):
    a, b, c = (data.draw(operands) for _ in range(3))
    p = product_hull(a, b)
    check(opened(*a).fma(opened(*b), opened(*c)), lambda d: in_sum(d, p, c))


@settings(max_examples=150)
@given(a=intervals(floats()), n=st.sampled_from([2, 3, 4, 7, -1, -2, -3]))
def test_power(a, n):
    if n < 0 and a[0] <= 0 <= a[1]:
        return
    lo, hi = Fraction(a[0]) ** n, Fraction(a[1]) ** n

    def member(d):
        v = Fraction(d)
        if n % 2 == 0 and a[0] < 0 < a[1]:
            return 0 <= v < max(lo, hi)
        return min(lo, hi) < v < max(lo, hi)
    check(opened(*a) ** n, member)


def mpfr(name, *args):
    with gmpy2.context(precision=2400, emax=gmpy2.get_emax_max(), emin=gmpy2.get_emin_min()):
        values = [gmpy2.mpfr(x) for x in args]
        return values[0] ** values[1] if name == 'pow' else getattr(gmpy2, name)(*values)


def between(d, values):
    return min(values) < d < max(values)


MONOTONE = {'sqrt': POSITIVE, 'exp': FLOATS, 'exp2': FLOATS, 'log': POSITIVE, 'log2': POSITIVE, 'log10': POSITIVE,
            'atan': FLOATS, 'cbrt': FLOATS, 'sinh': FLOATS, 'tanh': intervals(floats(-5, 5)), 'asinh': FLOATS,
            'cosh': POSITIVE, 'acos': intervals(floats(-1, 1)), 'asin': intervals(floats(-1, 1))}


@pytest.mark.parametrize('name', sorted(MONOTONE))
@settings(max_examples=40)
@given(data=st.data())
def test_monotone_functions(name, data):
    a = data.draw(MONOTONE[name])
    values = [mpfr(name, x) for x in a]
    check(getattr(opened(*a), name)(), lambda d: between(d, values))


def preimages(name, d):
    """the x with `f(x) == d` in [-10, 10], with MPFR"""
    with gmpy2.context(precision=2400, emax=gmpy2.get_emax_max(), emin=gmpy2.get_emin_min()):
        v, pi = gmpy2.mpfr(d), gmpy2.const_pi()
        if name in ('cosh', 'sech'):
            v = v if name == 'cosh' else 1 / v
            return [s * gmpy2.acosh(v) for s in (1, -1)] if v >= 1 else []
        if name in ('coth', 'csch'):
            return [gmpy2.atanh(1 / v) if name == 'coth' else gmpy2.asinh(1 / v)] if name == 'csch' or abs(v) > 1 else []
        if name == 'cot':
            return [gmpy2.atan(1 / v) + k * pi for k in range(-5, 6)] if v else [pi / 2 + k * pi for k in range(-5, 5)]
        if abs(v) < 1:
            return []
        if name == 'sec':
            return [s * gmpy2.acos(1 / v) + 2 * k * pi for s in (1, -1) for k in range(-3, 4)]
        return [t + 2 * k * pi for t in (gmpy2.asin(1 / v), pi - gmpy2.asin(1 / v)) for k in range(-3, 4)]


@pytest.mark.parametrize('name', ['cosh', 'sech', 'coth', 'csch', 'cot', 'csc', 'sec'])
@settings(max_examples=60)
@given(a=intervals(floats(-8, 8)))
@example(a=(-1.0, 2.0))
def test_functions_by_preimage(name, a):
    # a closed end here can be the extremum (±1, an int) or the pole's ±inf, neither a float
    check(getattr(opened(*a), name)(), lambda d: any(a[0] < t < a[1] for t in preimages(name, d)))


@pytest.mark.parametrize('name', ['sqrt', 'exp', 'log', 'atan', 'cbrt', 'sinh'])
@settings(max_examples=60)
@given(a=intervals(st.one_of(floats(0.1, 20.0), st.fractions(Fraction(1, 10), 20, max_denominator=30))))
def test_mixed_functions(name, a):
    values = [mpfr(name, x) for x in a]
    check(getattr(opened(*a), name)(), lambda d: between(d, values), both=False)


@settings(max_examples=40)
@given(a=intervals(floats(0.999, 1.001)), n=st.sampled_from([100000, -100001]))
@example(a=(1.0 - 2 ** -53, 1.0 + 2 ** -52), n=100000)
def test_power_too_long_to_build(a, n):
    values = [mpfr('pow', x, n) for x in a]
    check(opened(*a) ** n, lambda d: between(d, values))


def extrema(name, a):
    """the extreme values (±1) sin or cos takes inside the open a"""
    with gmpy2.context(precision=2400):
        pi = gmpy2.const_pi()
        shift = gmpy2.mpfr(0) if name == 'cos' else pi / 2
        first = int(gmpy2.floor((gmpy2.mpfr(a[0]) - shift) / pi)) + 1
        k = [k for k in range(first, first + 20) if a[0] < k * pi + shift < a[1]]
    return {1 if i % 2 == 0 else -1 for i in k}


@pytest.mark.parametrize('name', ['sin', 'cos'])
@settings(max_examples=150)
@given(a=intervals(floats(-8, 8)))
@example(a=(3.0, 3.3))
@example(a=(-0.5, 0.5))
def test_sin_cos(name, a):
    attained = extrema(name, a)
    values = [mpfr(name, x) for x in a] + list(attained)
    check(getattr(opened(*a), name)(), lambda d: d in attained or between(d, values))


@settings(max_examples=150)
@given(a=intervals(floats(-4, 4)))
def test_tan(a):
    with gmpy2.context(precision=2400):
        pi = gmpy2.const_pi()
        poles = sum(a[0] < k * pi + pi / 2 < a[1] for k in range(-3, 3))
    if poles > 1:
        return
    low, high = mpfr('tan', a[0]), mpfr('tan', a[1])
    check(opened(*a).tan(), lambda d: (d > low or d < high) if poles else low < d < high)


def one_sign():
    return st.tuples(POSITIVE, st.sampled_from([1, -1])).map(lambda t: tuple(sorted(t[1] * v for v in t[0])))


@settings(max_examples=150)
@given(y=one_sign(), x=one_sign())
def test_atan2(y, x):
    values = [mpfr('atan2', v, u) for v in y for u in x]
    check(opened(*y).atan2(opened(*x)), lambda d: between(d, values))


@settings(max_examples=150)
@given(a=intervals(floats(0.1, 6)), b=intervals(floats(-6, 6)))
def test_pow(a, b):
    # monotone in each of x and y for x > 0, so the extremes are corners, and an open box has an open image
    values = [mpfr('pow', x, y) for x in a for y in b]
    check(opened(*a) ** opened(*b), lambda d: between(d, values))


@settings(max_examples=150)
@given(a=POSITIVE, b=POSITIVE)
def test_hypot(a, b):
    def member(d):
        return d > 0 and Fraction(a[0]) ** 2 + Fraction(b[0]) ** 2 < Fraction(d) ** 2 \
            < Fraction(a[1]) ** 2 + Fraction(b[1]) ** 2
    check(opened(*a).hypot(opened(*b)), member)


def residues(d, a, y):
    """whether `x mod m == d` for an x in the open a and an m in the open y, all positive: `x = d + k m`, m > d"""
    v, lo, hi = Fraction(d), max(Fraction(d), Fraction(y[0])), Fraction(y[1])
    if v < 0 or lo >= hi:
        return False
    if inside(a, v):
        return True
    k = 1
    while v + k * lo < Fraction(a[1]):
        if meets(a, v + k * lo, v + k * hi):
            return True
        k += 1
    return False


@pytest.mark.parametrize('operands', [POSITIVE, intervals(st.one_of(floats(1, 20), st.fractions(1, 20, max_denominator=30)))],
                         ids=['floats', 'mixed'])
@settings(max_examples=100)
@given(data=st.data())
def test_modulo(operands, data):
    a, b = data.draw(operands), data.draw(operands)
    check(opened(*a) % opened(*b), lambda d: residues(d, a, b), both=False)


@settings(max_examples=100)
@given(a=POSITIVE, m=floats(0.1, 20.0))
def test_modulo_by_a_number(a, m):
    def member(d):
        v, k = Fraction(d), 0
        while 0 <= v < Fraction(m) and v + k * Fraction(m) < Fraction(a[1]):
            if inside(a, v + k * Fraction(m)):
                return True
            k += 1
        return False
    check(opened(*a) % m, member, both=False)


# REVERSE: the exact set is the exact preimage met with x

def in_mul_rev(d, b, c):
    return inside(c, 0) if d == 0 else meets(c, *times(Fraction(d), b))


@pytest.mark.parametrize('operands', [FLOATS, MIXED], ids=['floats', 'mixed'])
@settings(max_examples=150)
@given(data=st.data())
def test_mul_rev(operands, data):
    b, c = data.draw(operands), data.draw(operands)
    check(mi.mul_rev(opened(*b), opened(*c)), lambda d: in_mul_rev(d, b, c))


@settings(max_examples=150)
@given(c=FLOATS, n=st.sampled_from([2, 3, 4, -1, -2]))
def test_sqr_and_pown_rev(c, n):
    def member(d):
        return (d != 0 or n > 0) and inside(c, Fraction(d) ** n)
    result = mi.sqr_rev(opened(*c)) if n == 2 else mi.pown_rev(opened(*c), n)
    check(result, member)


@settings(max_examples=100)
@given(c=POSITIVE)
def test_cosh_rev(c):
    check(mi.cosh_rev(opened(*c)), lambda d: c[0] < mpfr('cosh', d) < c[1])


PERIODIC = {'sin': mi.sin_rev, 'cos': mi.cos_rev, 'tan': mi.tan_rev}


@pytest.mark.parametrize('name', sorted(PERIODIC))
@settings(max_examples=60)
@given(c=intervals(floats(-1.5, 1.5)), x=intervals(floats(-9, 9)))
def test_periodic_rev(name, c, x):
    result = PERIODIC[name](opened(*c), opened(*x))
    check(result, lambda d: c[0] < mpfr(name, d) < c[1], where=lambda d: x[0] < d < x[1])


@pytest.mark.parametrize('name', sorted(PERIODIC))
@pytest.mark.parametrize('x', [M(0, 1e5), M(1e300, math.inf), M(-math.inf, math.inf)], ids=['wide', 'far', 'all'])
@pytest.mark.parametrize('c', [(0.25, 0.75), (-0.9, -0.1), (0.1, 0.1000000000001)], ids=['wide', 'negative', 'narrow'])
def test_periodic_rev_hull(name, x, c):
    result = PERIODIC[name](opened(*c), x)
    # x's own end stays as x has it where the rounded preimage passes it (IV-109, not decided)
    check(result, lambda d: c[0] < mpfr(name, d) < c[1], where=lambda d: d not in (x.inf, x.sup),
          both=c[1] - c[0] > 0.1)


def power_values(t, ends):
    """the open interval of `t ** y` over the open `ends`, or of `s ** t` over bases"""
    values = [mpfr('pow', t, y) for y in ends]
    return min(values), max(values)


@settings(max_examples=150)
@given(b=intervals(floats(-6, 6)), c=POSITIVE)
def test_pow_rev1(b, c):
    def member(d):
        if d <= 0:
            return False  # 0 ** y is 0, which the positive c does not hold
        if d == 1:
            return inside(c, 1)
        lo, hi = power_values(d, b)
        return max(lo, c[0]) < min(hi, c[1])
    check(mi.pow_rev1(opened(*b), opened(*c)), member)


@settings(max_examples=150)
@given(a=intervals(floats(0.1, 6)), c=POSITIVE)
def test_pow_rev2(a, c):
    def member(d):
        if d == 0:
            return inside(c, 1)
        values = [mpfr('pow', t, d) for t in a]
        return max(min(values), c[0]) < min(max(values), c[1])
    check(mi.pow_rev2(opened(*a), opened(*c)), member)


# EXAMPLES

def test_forward_and_reverse_examples():
    # the double 0.1 is above 1/10, so it is in (1/10, 1/5); the double 0.2 is above 1/5, so it is not
    assert opened(1.0, 2.0) / 10 == P('[0.1, 0.2)')
    assert mi.mul_rev(10.0, opened(1.0, 2.0)) == P('[0.1, 0.2)')
    assert mi.mul_rev(10.0, opened(1.0, 2.0), M(0, 1)) == P('[0.1, 0.2)')
    # exact operands and the outward class are as before
    assert opened(1, 2) / 10 == P('(1/10, 1/5)')
    assert O(1.0, 2.0, start_closed=False, end_closed=False) / 10 == O.parse('(0.09999999999999999, 0.2)')


def test_floats_mixed_with_exact_ends_close_too():
    """the ends of a mixed `%` and `hypot`, which are rounded apart from the all-float ones"""
    got = P('[2, 23/7)') % M(-3.9)  # [2, 23/7) - 3.9
    assert Fraction(got.sup) < Fraction(23, 7) - Fraction(3.9) and got.sup_closed
    got = M(3.8).hypot(P('(4/3, 2)'))  # (sqrt(3.8**2 + 16/9), sqrt(3.8**2 + 4))
    assert Fraction(got.sup) ** 2 < Fraction(3.8) ** 2 + 4 and got.sup_closed
    assert Fraction(got.inf) ** 2 < Fraction(3.8) ** 2 + Fraction(16, 9) and not got.inf_closed


@settings(max_examples=200, deadline=None)
@given(t=floats(), b=intervals(floats()), c=intervals(floats()), lc=st.booleans(), bc=st.booleans(), over=st.booleans())
@example(t=2.0, b=(1.0, math.inf), c=(3.0, math.inf), lc=True, bc=True, over=False)
def test_mul_rev_asks_one_point_as_the_product_does(t, b, c, lc, bc, over):
    """the short way for one point gives the answer of the library's exact product"""
    b = (-math.inf, b[1]) if over else b
    bs = M(*b, start_closed=bc, end_closed=lc).cuts
    cs = M(*c, start_closed=lc, end_closed=bc).cuts
    s = M(Fraction(t)).cuts
    assert reverse._mul_holds(bs, cs, s) == reverse._mul_solves(bs, cs, s), (t, b, c)


def test_a_squeezed_point_beside_a_closed_end_stays():
    """D-26: two solutions in x, each rounding onto one double. closing the preimage first closed the second, and the
    first was then not seen to be missing"""
    c = M(1.844514267572137).union(M(1.8445142675721373, 100.0, start_closed=False))
    d, e = 1.0002621154369593, 1.0002621154369595
    assert mi.mul_rev(1.844030918602141, c, M(d, e, start_closed=False)) == M(d).union(M(e))


def steps(v, k):
    for _ in range(abs(k)):
        v = math.nextafter(v, math.copysign(math.inf, k))
    return v


@st.composite
def ulp_scale(draw):
    """a reverse op, its other operand b, c and x, with the ends of c and x within a few doubles of one solution"""
    name = draw(st.sampled_from(['mul_rev', 'pow_rev1', 'pow_rev2']))
    # b, t and the value in one binade, where a step of c moves the solution by about a step of t
    b, t = (draw(st.integers(1, 10 ** 6)) / 10 ** 7 + base for base in
            {'mul_rev': (1.5, 1.0), 'pow_rev1': (1.0, 1.5), 'pow_rev2': (1.5, 1.0)}[name])
    v = {'mul_rev': b * t, 'pow_rev1': t ** b, 'pow_rev2': b ** t}[name]
    one = steps(v, draw(st.integers(-2, 2)))
    two = steps(one, draw(st.integers(1, 2)))
    c = M(one).union(M(two, 100.0, start_closed=draw(st.booleans())))
    lo = steps(t, draw(st.integers(-3, 2)))
    x = M(lo, steps(lo, draw(st.integers(1, 3))), start_closed=draw(st.booleans()), end_closed=draw(st.booleans()))
    return name, b, c, x


@settings(max_examples=400)
@given(ulp_scale())
def test_closing_loses_no_double(case):
    """D-175 only adds: the result holds everything it holds with no end closed, D-26's points among it"""
    name, b, c, x = case
    if not x:
        return
    got = getattr(mi, name)(b, c, x)
    with rounding.unclosed():
        before = getattr(mi, name)(b, c, x)
    assert before.issubset(got), (name, b, c, x, before, got)


def test_an_end_x_leaves_out_stays_open():
    """2.0 ** 2 is in c, but the open x has no 2.0"""
    got = mi.sqr_rev(M(1.0, 9.0), opened(2.0, 5.0))
    assert got == mi.MultiInterval(2.0, 3.0, start_closed=False) and 2.0 not in got


def test_a_set_between_two_doubles_takes_neither():
    third = Fraction(1, 3)
    a = M(third, third + Fraction(1, 10 ** 30), start_closed=False, end_closed=False)
    result = a + 0.0
    assert result == M(1 / 3) and result.inf_closed  # squeezed: the point (D-26)
    # exact beside float: the one double the ends cross is not closed past the other end
    check(opened(third, 0.3333333333333334) + opened(0.0, 1e-30),
          lambda d: in_sum(d, (third, 0.3333333333333334), (0.0, 1e-30)))


def test_underflow_and_overflow():
    tiny = opened(-1.0, 5e-324) * 0.25  # the exact set is (-1/4, 2**-1076), and 2**-1076 rounds to 0.0, which it holds
    assert tiny == P('(-0.25, 0.0]')
    assert opened(1e-300, 2e-300) * 1e-300 == P('[0.0]')
    assert opened(1.0, 1e308) * 10 == M(10.0, math.inf, start_closed=False, end_closed=False)


def test_a_value_given_up_on_leaves_the_end_open(monkeypatch):
    real = elementary.rounded

    def gives_up(name, x, direction, base=None, op=None, told=None):  # tells nothing, so the directed value is asked
        if direction != elementary.NEAREST:
            mi.applicator.warn(PrecisionLimitWarning, 'given up')
        return real(name, x, direction, base, op)
    closed = opened(0.1, 0.7).exp()
    assert closed.inf_closed or closed.sup_closed
    monkeypatch.setattr(elementary, 'rounded', gives_up)
    result = opened(0.1, 0.7).exp()
    assert (result.inf_closed, result.sup_closed) == (False, False)


@pytest.mark.filterwarnings('error::multiinterval.errors.PrecisionLimitWarning')
def test_an_undecided_reverse_end_stays_open_and_warns(monkeypatch):
    c = opened(0.2, 0.6)
    assert any(p.inf_closed or p.sup_closed for p in mi.sin_rev(c, M(0, 4)).pieces)
    monkeypatch.setattr(reverse, '_order', lambda *a, **k: math.nan)
    with pytest.warns(PrecisionLimitWarning, match='sin_rev'):
        result = mi.sin_rev(c, M(0, 4))
    assert not any(p.inf_closed or p.sup_closed for p in result.pieces)
