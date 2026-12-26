"""
IV-87: to nearest, a reverse op of a set `c` whose piece has one float and one exact end holds the solution at each
closed end, taken alone: a float end's is its nearest double, an exact end's the exact number or its open one-ulp
enclosure. the float end's double can lie past the exact end's solution, and the piece was cut off there. the mirror of
IV-85 (`test_mixed_function_ends.py`)

* examples: value, type and flag, the wrong ones among them, and true gaps
* every op of `branch_preimage` over sets of up to three pieces, against MPFR (gmpy2) at 4000 bits (`_expected`, from
  the solutions' values alone): the ends exactly, on the default x (the periodic ops: a wide one); for an x with ends
  next to a solution, the same set cut by x, without a double at an end of x that no solution in x rounds to (D-176),
  and besides it only the doubles of D-26, where a part of x would be left empty
* `mul_rev` with both operands mixed: every quotient of two closed ends, exactly
* what does not change: all-float and all-exact c (but that a hull, D12, holds the solving ends of x: IV-93,
  `test_far_hull_ends.py`), `OutwardMultiInterval`, the decorated op

`pow_rev1` and `pow_rev2` round every end when an operand has a float (D-62), so they are not here
"""
import math
import struct
import warnings
from fractions import Fraction as F
from itertools import product

import pytest
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import elementary
from multiinterval import kernel
from multiinterval import reverse
from multiinterval.errors import HullWarning
from multiinterval.reverse import cosh_rev
from multiinterval.reverse import mul_rev
from multiinterval.reverse import pown_rev
from multiinterval.reverse import sin_rev
from multiinterval.reverse import sqr_rev
from multiinterval.reverse import tan_rev

M = MultiInterval
INF = math.inf
BITS = 4000
PERIODIC = ('sin', 'cos', 'tan')
OPS = [('sqr', None), ('cosh', None), ('abs', None)] + [('pown', n) for n in (2, 3, 5, 8, -1, -2, -3, -7)] \
    + [(name, None) for name in PERIODIC]
ids = [name if n is None else f'{name}[{n}]' for name, n in OPS]


def _rev(name, n, c, *x):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return getattr(reverse, f'{name}_rev')(c, *(() if n is None else (n,)), *x)


def _piece(lo, hi, lo_closed=True, hi_closed=True):
    return M(lo, hi, start_closed=lo_closed, end_closed=hi_closed)


# EXAMPLES

ONE_BELOW = math.nextafter(1.0, 0.0)
FAR = 10 ** 9


@pytest.mark.parametrize('got, wanted', [
    (lambda: sqr_rev(_piece(F(4, 5), 0.8)),
     '{ (-0.894427190999916, -0.8944271909999159] , [0.8944271909999159, 0.894427190999916) }'),
    (lambda: sqr_rev(_piece(F(4, 5), 0.8), M(0, 1)), '[0.8944271909999159, 0.894427190999916)'),
    (lambda: pown_rev(_piece(F(49, 5), 9.8), 2, M(0, 9)), '[3.1304951684997055, 3.130495168499706)'),
    # an open exact end widens nothing; an open float end stays open unless both solutions round onto it (IV-104)
    (lambda: sqr_rev(_piece(F(49, 5), 9.8, False, True), M(0, 9)), '[3.1304951684997055]'),
    (lambda: sqr_rev(_piece(F(49, 5), 9.8, True, False), M(0, 9)), '[3.1304951684997055, 3.130495168499706)'),
    # a falling branch: the ends swap
    (lambda: pown_rev(_piece(F(1, 5), 0.2), -2, M(0, 9)), '(2.2360679774997894, 2.23606797749979]'),
    # a rational solution is exact, and ends that rounding crossed keep their flags
    (lambda: pown_rev(_piece(F(1, 10 ** 30), 1.0000000000000003e-30, False, True), 5), '[1e-06, 1/1000000)'),
    (lambda: tan_rev(_piece(2.3, F(23, 10)), M(0, 2)), '(1.1606689862534054, 1.1606689862534056]'),
])
def test_examples(got, wanted):
    assert str(got()) == wanted


def test_true_gaps_stay():
    beyond = 9.8 + 8 * math.ulp(9.8)
    for op in (sqr_rev, lambda c: pown_rev(c, 2)):
        assert len(op(_piece(F(49, 5), 9.8) | _piece(beyond, 10)).cuts) == 8
    # a hole of one point, one side a float and the other exact, where the solution is a number: 3/2, and -3/2
    hole = _piece(2.2499999999999996, F(9, 4), True, False) | _piece(2.25, F(23, 10), False, True)
    for op in (sqr_rev, lambda c: pown_rev(c, 2)):
        result = op(hole)
        assert len(result.cuts) == 8 and 1.5 not in result and -1.5 not in result
    # the pole of 1/t ** 3 and that of tan
    assert 0 not in pown_rev(_piece(-1.0, 1), -3)
    assert len(tan_rev(_piece(-0.1, F(1, 10)), M(-1, 4)).cuts) == 4


# THE ORACLE

def _fraction(v):
    q = _gmpy2().mpq(v)
    return F(int(q.numerator), int(q.denominator))


def _gmpy2():
    return pytest.importorskip('gmpy2')


def _solution(name, n, k, v):
    """
    the solution t of f(t) = v on f's k-th branch, `(t, whether t is exactly this number)`: a Fraction at `BITS` bits,
    or ±inf. the branches: the t >= 0 (k = 0) and the t <= 0 (k = 1); for sin, cos and tan the k-th piece between two
    extrema or poles
    """
    gmpy2 = _gmpy2()
    with gmpy2.context(precision=BITS, emax=gmpy2.get_emax_max(), emin=gmpy2.get_emin_min()):
        if name in PERIODIC:
            y = gmpy2.mpfr(v if v in (INF, -INF) else gmpy2.mpq(F(v)))
            pi = gmpy2.const_pi()
            if name == 'cos':
                t = k * pi + gmpy2.acos(y) if k % 2 == 0 else (k + 1) * pi - gmpy2.acos(y)
                zero = v == 1 and k in (0, -1)
            else:
                t = k * pi + (gmpy2.atan(y) if name == 'tan' else (-1 if k % 2 else 1) * gmpy2.asin(y))
                zero = v == 0 and k == 0
            return (F(0), True) if zero else (_fraction(t), False)
        sign = -1 if k else 1
        if name == 'abs' or v in (INF, -INF) and not (name == 'pown' and n < 0):
            return sign * abs(v if v in (INF, -INF) else F(v)), True
        if name == 'cosh':
            return (F(0), True) if v == 1 else (sign * _fraction(gmpy2.acosh(gmpy2.mpfr(gmpy2.mpq(F(v))))), False)
        n = 2 if name == 'sqr' else n
        if v == 0 or v in (INF, -INF):  # n < 0 for an infinite v
            return (F(0) if (v == 0) == (n > 0) else sign * INF), True
        y = abs(F(v)) if n > 0 else 1 / abs(F(v))
        t = _fraction(gmpy2.rootn(gmpy2.mpfr(gmpy2.mpq(y)), abs(n)))
        near = t.limit_denominator(10 ** 500)
        exact = near ** abs(n) == y
        return sign * (near if exact else t), exact


def _image(name):
    return {'sin': (-1, 1), 'cos': (-1, 1), 'tan': (-INF, INF), 'cosh': (1, INF)}.get(name, (0, INF))


def _branches(name, n, x, more=3):
    """`(k, values of f there)`: each branch, and the piece of f's values it takes, for a periodic f `more` past x"""
    if name in PERIODIC:
        with _gmpy2().context(precision=BITS):
            pi = _fraction(_gmpy2().const_pi())
        shift = F(1, 2) if name != 'cos' else 0
        lo, hi = (math.floor(F(v) / pi + shift) for v in (x.inf, x.sup))
        closed = name != 'tan'
        return [(k, _piece(*_image(name), closed, closed)) for k in range(lo - more, hi + more + 1)]
    if name != 'pown':
        return [(k, _piece(*_image(name))) for k in (0, 1)]
    up, down = _piece(0, INF, True, n > 0), _piece(-INF, 0, n > 0, True)
    return [(0, up), (1, up if n % 2 == 0 else down)]


def _alone(solution, v, closed):
    """what the solution at one end gives, taken alone: `((low, closed), (high, closed))`"""
    t, exact = solution
    as_float = isinstance(v, float) and math.isfinite(v)
    if t in (INF, -INF) or exact and not as_float:
        return (t, closed), (t, closed)
    if as_float:
        r = elementary.round_rational(t, 0)
        return (r, closed), (r, closed)
    return (elementary.round_rational(t, -1), False), (elementary.round_rational(t, 1), False)


def _expected(name, n, c, x, among=lambda k: True):
    """
    the preimage to nearest, before x cuts it, from the solutions' values: each piece of c on each branch runs between
    the solutions at its two ends, each rounded by its own type, and in a piece with one float and one exact end out to
    whatever a closed end gives alone, and the double both solutions round to where they round to one (IV-104). also the exact preimage in x's reach, as pieces of its true ends. `among`
    picks the branches
    """
    rounded, true = [], []
    for k, image in ((k, image) for k, image in _branches(name, n, x) if among(k)):
        for source in kernel.pairs(c.cuts):
            finite = [isinstance(cut.value, float) for cut in source if abs(cut.value) != INF]
            for lo, lo_closed, hi, hi_closed in kernel.pieces(kernel.intersection(source, image.cuts)):
                at = [(_solution(name, n, k, v), v, closed) for v, closed in ((lo, lo_closed), (hi, hi_closed))]
                (low, *_), (high, *_) = at = sorted(at, key=lambda e: e[0][0])
                true.append(kernel.piece(low[0], high[0], at[0][2], at[1][2]))
                images = [_alone(*e) for e in at]
                start, end = images[0][0], images[1][1]
                if start[0] > end[0]:  # rounding crossed them
                    start, end = end, start
                if True in finite and False in finite:
                    for (_, _, closed), image_alone in zip(at, images):
                        if closed:
                            start = _outer(start, image_alone[0], -1)
                            end = _outer(end, image_alone[1], 1)
                nearest = {elementary.round_rational(t, 0) if abs(t) != INF else t for (t, _), _, _ in at}
                # an infinite end is neither float nor exact: `finite`, not the ends' types, says that c is mixed
                if len(nearest) == 1 and True in finite and False in finite and (
                        isinstance(lo, float) != isinstance(hi, float)):
                    start, end = ((e[0], e[1] or e[0] in nearest) for e in (start, end))
                if start[0] == end[0]:
                    rounded.append(kernel.piece(start[0], end[0]))
                else:
                    rounded.append(kernel.piece(start[0], end[0], start[1], end[1]))
    # D-175: an open end whose double is in the exact preimage is closed
    true = kernel.normalize(true)
    closed = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(kernel.normalize(rounded)):
        lo_closed, hi_closed = (flag or isinstance(v, float) and abs(v) != INF and kernel.contains_point(true, F(v))
                                for v, flag in ((lo, lo_closed), (hi, hi_closed)))
        closed.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    return kernel.normalize(closed), true


def _rounds_to(d):
    """the reals that round to `d` to nearest, ties to even; past MAX + half an ulp is ±inf"""
    edge = F(2) ** 1024 - F(2) ** 970
    if abs(d) == INF:
        return kernel.normalize([kernel.piece(edge, INF) if d > 0 else kernel.piece(-INF, -edge)])
    lo, hi = ((F(d) + (F(v) if abs(v) != INF else F(2) ** 1024 * (1 if v > 0 else -1))) / 2
              for v in (math.nextafter(d, -INF), math.nextafter(d, INF)))
    even = struct.unpack('<Q', struct.pack('<d', d))[0] % 2 == 0
    return kernel.normalize([kernel.piece(lo, hi, even, even)])


def _rounds(c):
    """D-176 is about rounding: a c with no finite float end has an exact result, which this leaves alone"""
    return any(isinstance(cut.value, float) and abs(cut.value) != INF for cut in c.cuts)


def _unreached(true, x):
    """
    D-176, what a result may not hold: the double of x that an end of x rounds to, where no solution in x (`true` cut by
    x) rounds to it; and the part of x between the doubles about an end that is no double, where no solution is in it
    """
    solutions = kernel.intersection(true, x.cuts)
    gaps = []
    for v in (cut.value for cut in x.cuts):
        if abs(v) != INF and v != _double(v):
            lo, hi = _down(F(v)), _up(F(v))
            gap = kernel.intersection(x.cuts, kernel.normalize([kernel.piece(lo, hi, False, False)]))
            if not kernel.intersection(solutions, gap):
                gaps.append(gap)
    ends = {elementary.round_rational(cut.value, 0) if abs(cut.value) != INF else cut.value for cut in x.cuts}
    points = [kernel.normalize([kernel.piece(d, d)]) for d in ends
              if kernel.contains_point(x.cuts, d) and not kernel.intersection(solutions, _rounds_to(d))]
    return kernel.union(*points, *gaps)


def _outer(end, other, side):
    """the outer of two ends, closed if either of two equal ones is"""
    if end[0] == other[0]:
        return end[0], end[1] or other[1]
    return end if (end[0] > other[0]) == (side > 0) else other


def _check(name, n, c, x=None):
    window = M(-INF, INF) if x is None else x
    result = _rev(name, n, c, *(() if x is None else (x,)))
    expected, true = _expected(name, n, c, window)
    where = f'{name}_rev[{n}] of {c!r} in {x!r}: {result!r}'
    inside = kernel.intersection(expected, window.cuts)
    if x is None:
        assert result.cuts == inside, where
        # types and all: an exact number exactly where an exact end has a rational solution
        assert [isinstance(c.value, float) for c in result.cuts] == [isinstance(c.value, float) for c in inside], where
        return
    # D-176: and no double at an end of x that no solution in x rounds to
    lost = _unreached(true, window) if _rounds(c) else ()
    inside = kernel.difference(inside, lost)
    assert kernel.is_subset(inside, result.cuts), f'{where} lacks some of {M.from_cuts(inside)!r}'
    extra = kernel.intersection(result.cuts, lost)
    assert not extra, f'{where} holds {M.from_cuts(extra)!r}, with no solution in x behind it'
    # D-26: besides, only a double that a solution in a part of the exact answer rounds to, where nothing else holds
    # that part
    parts = kernel.intersection(true, window.cuts)
    for lo, _, hi, _ in kernel.pieces(kernel.difference(result.cuts, inside)):
        assert lo == hi == _double(lo), f'{where} is wider than {M.from_cuts(inside)!r}'
        assert any(kernel.intersection(part, _rounds_to(lo))
                   and not kernel.intersection(inside, _closed(part[0].value, part[1].value))
                   for part in kernel.pairs(parts)), f'{where} holds {lo}, wider than {M.from_cuts(inside)!r}'
    # and no part of the exact answer is lost, but one whose enclosure runs into another's (D-152 item 3)
    grown = kernel.normalize([kernel.piece(_down(a), _up(b), a_closed and _down(a) == a, b_closed and _up(b) == b)
                              for a, a_closed, b, b_closed in kernel.pieces(true)])
    for a, _, b, _ in kernel.pieces(kernel.intersection(grown, window.cuts)):
        if not kernel.intersection(parts, _closed(a, b)):
            continue
        assert kernel.intersection(result.cuts, _closed(_down(a), _up(b))), \
            f'{where} holds nothing of [{float(a)!r}, {float(b)!r}]'


def _closed(a, b):
    return kernel.normalize([kernel.piece(a, b)])


def _around(d):
    """from the double before d to the one after it"""
    return _closed(math.nextafter(d, -INF), math.nextafter(d, INF))


def _down(t):
    return t if t in (INF, -INF) else elementary.round_rational(t, -1)


def _up(t):
    return t if t in (INF, -INF) else elementary.round_rational(t, 1)


# THE OPERANDS

_EXACT = st.one_of(
    st.builds(F, st.integers(-3000, 3000), st.sampled_from((1, 7, 10, 100, 1000))),
    st.builds(lambda n, e: F(n, 10 ** e), st.integers(-10 ** 9, 10 ** 9), st.sampled_from((20, 300, 310, 325, 330))),
    st.builds(lambda n, e: F(n * 10 ** e), st.integers(-10 ** 9, 10 ** 9), st.sampled_from((3, 20, 290, 299, 305))),
    st.builds(lambda s, n, e: s * (1 + F(n, 10 ** e)), st.sampled_from((-1, 1)), st.integers(-99, 99),
              st.sampled_from((3, 15, 17, 30))),
    st.builds(lambda n, k: F(n) ** k / 7 ** k, st.integers(1, 40), st.integers(2, 5)))
_MOSTLY = st.sampled_from((True, True, True, False))
_STEPS = st.sampled_from((0, 0, 0, 0, 1, -1, 2, -3, 40))


def _fold(name, n, q):
    """q brought into f's image, so that most operands have solutions"""
    if name in ('sin', 'cos'):
        return q if abs(q) <= 1 else q / (1 + abs(q))
    if name == 'cosh':
        return 1 + abs(q)
    return q if name == 'tan' or name == 'pown' and n % 2 else abs(q)


def _double(q):
    try:
        return float(q)
    except OverflowError:
        return 1e308 if q > 0 else -1e308


def _beside(q, steps):
    x = math.nextafter(_double(q), INF if steps > 0 else -INF, steps=abs(steps)) + 0.0
    return x if math.isfinite(x) else _double(q)


def _plain(q):
    return q.numerator if isinstance(q, F) and q.denominator == 1 else q


@st.composite
def _mixed_pieces(draw, name, n, near=None):
    """one float and one exact end, mostly within a few doubles of each other, or of the number `near`"""
    if near is None:
        q = _fold(name, n, draw(_EXACT))
    else:
        q = near + draw(st.integers(-3, 3)) * F(math.ulp(_double(near))) / 2
    x = _beside(q if draw(st.integers(0, 9)) else _fold(name, n, draw(_EXACT)), draw(_STEPS))
    if x == q:
        x = math.nextafter(x, 0.5 if x != 0.5 else 0.0)
    return _piece(*sorted((x, _plain(q))), draw(_MOSTLY), draw(_MOSTLY))


@st.composite
def _mixed_sets(draw, name, n):
    """up to three pieces, the later ones often beside the first or sharing a hole of one point with it"""
    out = draw(_mixed_pieces(name, n))
    for _ in range(draw(st.sampled_from((0, 0, 1, 2)))):
        how = draw(st.integers(0, 3))
        if how == 0:
            out |= draw(_mixed_pieces(name, n))
        elif how == 1:
            out |= draw(_mixed_pieces(name, n, F(out.sup)))
        else:  # a hole of one point: one side a float and the other exact, where a double is
            v = _double(out.sup)
            if math.isfinite(v) and v == out.sup and v < 1e300:
                width = F(math.ulp(v)) * draw(st.sampled_from((F(1, 3), 1, 5, 10 ** 6)))
                out -= M(v)
                left_is_float = bool(out) and isinstance(out.sup, float)
                out |= _piece(_plain(F(v)) if left_is_float else v, _plain(F(v) + width) if not left_is_float
                              else math.nextafter(float(F(v) + width), INF), False, draw(_MOSTLY))
    return out


@st.composite
def _windows(draw, name, n, c):
    """an x around solutions of c's ends, its own ends next to them: doubles and exact numbers, on either side"""
    k = draw(st.sampled_from((0, 1, -1, 2, 7, -40, 10 ** 6, 10 ** 8, 3 * 10 ** 8 + 1, -10 ** 12, 10 ** 15)
                             if name in PERIODIC else (0, 1)))
    lo, hi = _image(name) if name != 'pown' else (0, INF) if n % 2 == 0 else (-INF, 0) if k else (0, INF)
    values = [cut.value for cut in c.cuts if lo <= cut.value <= hi and abs(cut.value) != INF
              and not (cut.value == 0 and name == 'pown' and n < 0)]
    t = F(_solution(name, n, k, draw(st.sampled_from(values)))[0]) if values else F(k)
    ends = []
    for side in (-1, 1):
        how = draw(st.integers(0, 4))
        if how == 0 and name not in PERIODIC:
            ends.append((side * INF, True))
            continue
        base = t if how != 1 else t + side * (1 + abs(t)) * F(1, 3) if name not in PERIODIC else t + side * 5
        if how == 2:  # an exact number as close to the solution as it gets, on either side of it
            end = base + draw(st.sampled_from((-1, 1))) * F(1, 10 ** 40) * max(abs(base), F(1, 10 ** 300))
        elif how == 3:  # an exact number between two doubles
            end = F(_beside(base, draw(st.integers(-2, 2)))) + F(1, 3) * F(math.ulp(_double(base)))
        else:
            end = _beside(base, draw(st.integers(-2, 2)))
        ends.append((_plain(end), draw(_MOSTLY)))
    (lo, lo_closed), (hi, hi_closed) = sorted(ends, key=lambda e: e[0])
    return M(lo) if lo == hi else _piece(lo, hi, lo_closed, hi_closed)


# THE PROPERTIES

@pytest.mark.parametrize('name, n', OPS, ids=ids)
@settings(max_examples=60, deadline=None)
@given(data=st.data())
def test_against_mpfr(name, n, data):
    c = data.draw(_mixed_sets(name, n))
    if name in PERIODIC:
        k = data.draw(st.sampled_from((0, 0, -3, 10 ** 8, 10 ** 15)))
        _check(name, n, c, M(3 * k - 2, 3 * k + 9))
    else:
        _check(name, n, c)


@pytest.mark.parametrize('name, n', OPS, ids=ids)
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_against_mpfr_in_an_x_with_ends_beside_a_solution(name, n, data):
    c = data.draw(_mixed_sets(name, n))
    _check(name, n, c, data.draw(_windows(name, n, c)))


@pytest.mark.parametrize('name, n', OPS, ids=ids)
def test_the_examples_against_mpfr(name, n):
    for c in (_piece(F(4, 5), 0.8), _piece(0.3, F(3, 10)), _piece(F(49, 5), 9.8), _piece(ONE_BELOW, 1),
              _piece(ONE_BELOW, 2), _piece(-1, -ONE_BELOW), _piece(-1.5e-323, 0), _piece(0, 5e-324),
              _piece(9.99e-321, F(1, 10 ** 320)), _piece(1e308, 10 ** 400), _piece(1.0, F(10 ** 17 + 1, 10 ** 17)),
              _piece(0.3, F(3, 10)) | _piece(F(-3, 10), -0.3)):
        if name in PERIODIC:
            for k in (0, 10 ** 6, FAR, FAR + 1, 10 ** 15):
                _check(name, n, c, M(3 * k - 2, 3 * k + 9))
        else:
            _check(name, n, c)


@pytest.mark.parametrize('name, n', [op for op in OPS if op[0] in ('sin', 'cos')], ids=['sin', 'cos'])
def test_two_branches_that_touch(name, n):
    """1 and -1 are taken where two branches meet: far out both float ends round onto one double or its neighbour, and
    the solution of an exact 1 lies between them"""
    for k in [FAR + i for i in range(40)]:
        for c in (_piece(ONE_BELOW, 1), _piece(ONE_BELOW, 2), _piece(-1, -ONE_BELOW), _piece(-3, -ONE_BELOW)):
            x = M(3 * k, 3 * k + 7)
            _check(name, n, c, x)
            assert _rev(name, n, M(1 if c.sup > 0 else -1), x).issubset(_rev(name, n, c, x))


@pytest.mark.parametrize('name, n', OPS[-3:], ids=ids[-3:])
def test_a_wide_x_gives_the_hull_with_both_ends(name, n):
    """D12: far more branches than the cap, whose hull ends at a closed exact end's solution"""
    c = _piece(F(4, 5), 0.8)
    for k in range(-3, 4):
        near = M(3 * k, 3 * k + 7)
        first = _rev(name, n, c, near)
        hull = _rev(name, n, c, M(3 * k, 10 ** 6))
        assert len(hull.cuts) == 2 and hull.cuts[0] == first.cuts[0]
        hull = _rev(name, n, c, M(-10 ** 6, 3 * k + 7))
        assert len(hull.cuts) == 2 and hull.cuts[1] == first.cuts[-1]


@pytest.mark.parametrize('top, start', [
    (1, (3000000018.6881657, False)), (2, (3000000018.6881657, False)),
    (1.0, (3000000018.688166, True)), (2.0, (3000000018.688166, True))])
def test_a_hull_that_starts_where_two_branches_touch(top, start):
    """the first branch alone gives the hull its end. a piece of floats that sin's exact 1 cuts stays one of floats: its
    end is the double nearest to the solution of 1.0, as before"""
    x = M(3 * (FAR + 6), 3 * (FAR + 6) + 10 ** 5)
    for c in (M(ONE_BELOW, top), M(ONE_BELOW, top) | M(F(-1, 3)), M(ONE_BELOW, top) | M(-0.3)):
        with pytest.warns(HullWarning):
            result = sin_rev(c, x)
        assert next(kernel.pieces(result.cuts))[:2] == start


def test_a_mixed_c_outside_the_image_has_no_solution():
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        for c in (M(1.5, 2), M(-3, -1.5) | M(1.5, 2)):
            assert sin_rev(c) == M() and sin_rev(c, M(0, 10 ** 6)) == M()


@pytest.mark.parametrize('side', [1, -1])
@pytest.mark.parametrize('name, n, d', [('sqr', None, 1.5), ('pown', -3, 1.5), ('cosh', None, 0.5), ('sin', None, 0.5),
                                        ('tan', None, 0.5)])
def test_where_a_rounding_gives_up(monkeypatch, name, n, d, side):
    """a solution too close to a double to round within the budget is one double wider: the piece still holds it"""
    if name in ('cosh', 'sin', 'tan'):  # an exact number whose solution is a hair from d
        gmpy2 = _gmpy2()
        with gmpy2.context(precision=600):
            q = _fraction(getattr(gmpy2, name)(gmpy2.mpfr(d)))
    else:
        q = F(d) ** (2 if name == 'sqr' else n)
    q += side * F(1, 2 ** 400)
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 0)
    monkeypatch.setattr(elementary, '_beyond', lambda *args: None)
    x = M(0, 3)
    for v in (math.nextafter(float(q), INF), math.nextafter(float(q), -INF), float(q)):
        if v != q:
            c = _piece(*sorted((v, q)))
            for end in (q, v):
                assert _rev(name, n, M(end), x).issubset(_rev(name, n, c, x)), (d, c)


# MUL_REV, WITH BOTH OPERANDS MIXED

def _quotient(v, w):
    q = F(v) / F(w)
    return elementary.round_rational(q, 0) if isinstance(v, float) or isinstance(w, float) else q


@settings(max_examples=300, deadline=None)
@given(data=st.data())
def test_mul_rev_holds_the_quotient_of_every_two_closed_ends(data):
    """it divides by the library's `/`, whose ends are the outermost of all the corners"""
    b, c = (data.draw(_mixed_sets('pown', 3)) for _ in range(2))
    result = _rev('mul', None, b, c)
    for w, v in product(_closed_ends(b), _closed_ends(c)):
        if w != 0:
            assert _quotient(v, w) in result, f'mul_rev({b!r}, {c!r}) = {result!r} lacks {v!r} / {w!r}'
            assert _rev('mul', None, M(w), M(v)).issubset(result)
    # and no true gap is filled, nor the set widened, by over a double
    exact = _rev('mul', None, _exactly(b), _exactly(c))
    grown = kernel.normalize([kernel.piece(math.nextafter(_down(lo), -INF), math.nextafter(_up(hi), INF))
                              for lo, _, hi, _ in kernel.pieces(exact.cuts)])
    assert kernel.is_subset(result.cuts, grown), f'mul_rev({b!r}, {c!r}) = {result!r}'


def _closed_ends(a):
    """the finite ones"""
    return [v for lo, lo_closed, hi, hi_closed in kernel.pieces(a.cuts)
            for v, closed in ((lo, lo_closed), (hi, hi_closed)) if closed and abs(v) != INF]


def _exactly(a):
    return M.from_cuts(tuple(cut._replace(value=F(cut.value)) if abs(cut.value) != INF else cut for cut in a.cuts))


def test_mul_rev_examples():
    b, c = _piece(0.3, F(3, 10)), _piece(F(7, 10), 0.7000000000000001)
    result = mul_rev(b, c)
    assert F(7, 3) in result and 0.7 / 0.3 in result
    assert result.issubset(M(2.333333333333333, 2.3333333333333344))


# WHAT DOES NOT CHANGE

def _show(result):
    return str(getattr(result, 'interval', result))


@pytest.mark.parametrize('got, wanted', [
    (lambda: sqr_rev(M(0.8, 0.8000000000000002), M(0, 1)), '[0.8944271909999159, 0.894427190999916]'),  # floats only
    # exact numbers only
    (lambda: sqr_rev(M(F(4, 5), F(81, 100)), M(0, 1)), '(0.8944271909999159, 9/10]'),
    # outward
    (lambda: sqr_rev(OutwardMultiInterval(F(4, 5), 0.8), M(0, 1)), '(0.8944271909999159, 0.894427190999916)'),
    (lambda: cosh_rev(OutwardMultiInterval(1.5, F(3, 2) + F(1, 10 ** 20)), M(0, 1)),
     '(0.9624236501192068, 0.9624236501192069)'),
    (lambda: sqr_rev(DecoratedInterval(OutwardMultiInterval(F(4, 5), 0.8)), DecoratedInterval(M(0, 1))),
     '(0.8944271909999159, 0.894427190999916)'),
])
def test_unchanged(got, wanted):
    assert _show(got()) == wanted


@pytest.mark.parametrize('c, calls', [
    (_piece(F(4, 5), 0.8), 3), (_piece(F(1, 5), 0.8), 2), (_piece(0.2, F(4, 5)), 2), (_piece(F(1, 10 ** 320), 1e-300), 2),
    (_piece(-3.0, -1 + F(1, 10 ** 40)), 2), (_piece(0.3, F(3, 10)), 3), (OutwardMultiInterval(0.3, F(3, 10)), 2),
    (M(0.7999999999999999, 0.8), 2)])
def test_only_ends_next_to_each_other_cost_a_third_value(monkeypatch, c, calls):
    seen = []
    end = reverse._end
    monkeypatch.setattr(reverse, '_end', lambda *args, **kwargs: seen.append(args) or end(*args, **kwargs))
    reverse.branch_preimage(c.cuts, reverse._SIN.branch(0), isinstance(c, OutwardMultiInterval))
    assert len(seen) == calls


def test_two_parts_of_x_with_one_enclosure_hold_one_solution():
    """the double 1.0 of the first piece's solutions lies outside x, and the second piece's fills their enclosure
    (D-152 item 3)"""
    c = M(1, 1.0000000000000002, start_closed=False) | M(1.0000000000000004, F(9007199254740997, 9007199254740992),
                                                         start_closed=False)
    _check('pown', 2, c, M(1 + F(1, 10 ** 40), INF))


def test_a_part_of_x_adds_only_the_double_it_rounds_to():
    """
    x starts in the first piece's solutions: what is left of them, [7.737796263485003, asin 0.99..694], rounds to
    7.737796263485003 alone. the next double was added too, because the second piece's enclosure starts there: it solves
    nothing, and an exact end's enclosure is open (D-155)
    """
    c = _piece(F(2476099, 2492906), 0.9932580690968694, True, False) \
        | _piece(F(559154583733425, 562949953421312), 0.9932580690968696)
    x = M(7.737796263485003, 12.737796263485002)
    result = sin_rev(c, x)
    assert 7.737796263485003 in result and 7.737796263485004 not in result and 7.737796263485005 in result
    _check('sin', None, c, x)


# SQUEEZED ONTO ONE DOUBLE (IV-104, D-26): where both ends of a mixed piece round to nearest onto d, d is held

def _nearest_in_the_branch_of(name, n, d, v):
    """the double nearest the t with f(t) = v on the branch that holds d, by MPFR; None where it has none"""
    gmpy2 = _gmpy2()
    with gmpy2.context(precision=BITS):
        w = gmpy2.mpq(v.numerator, v.denominator) if isinstance(v, F) else gmpy2.mpq(*v.as_integer_ratio())
        sign = -1 if d < 0 else 1
        if name == 'sqr':
            return None if w < 0 else sign * float(gmpy2.sqrt(w))
        if name == 'cosh':
            return None if w < 1 else sign * float(gmpy2.acosh(w))
        if name == 'pown':
            if (w < 0) != (n % 2 == 1 and d < 0) or w == 0:
                return None
            root = gmpy2.rootn(abs(w), abs(n))
            return sign * float(1 / root if n < 0 else root)
        if name != 'tan' and abs(w) > 1:
            return None
        pi, t = gmpy2.const_pi(), gmpy2.mpfr(d)
        if name == 'cos':
            k = int(gmpy2.floor(t / pi))
            return float(k * pi + gmpy2.acos(w) if k % 2 == 0 else (k + 1) * pi - gmpy2.acos(w))
        k = int(gmpy2.rint(t / pi))
        return float(k * pi + (-1) ** (k if name == 'sin' else 0) * (gmpy2.asin if name == 'sin' else gmpy2.atan)(w))


def _steps(v, k):
    for _ in range(abs(k)):
        v = math.nextafter(v, INF if k > 0 else -INF)
    return v


def _mixed_near_of(v):
    """the fallback: the double below v and the exact number above it"""
    return math.nextafter(v, -INF), True, F(v) + F(1, 3) * F(math.ulp(v)), True


@st.composite
def _mixed_near(draw, v):
    """a piece with one float and one exact end, both within a few doubles of v"""
    near = _steps(v, draw(st.integers(-3, 3)))
    exact = F(v) + F(draw(st.integers(-40, 40)), 10) * F(math.ulp(v))
    lo, hi = sorted([near, exact], key=F)
    if F(lo) == F(hi):  # one number is a point, not a mixed piece
        return _mixed_near_of(v)
    return lo, draw(st.booleans()), hi, draw(st.booleans())


@pytest.mark.parametrize('name, n', [('sqr', None), ('cosh', None), ('pown', 2), ('pown', 3), ('pown', -2),
                                     ('pown', -3), ('sin', None), ('cos', None), ('tan', None)])
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_a_branch_squeezed_onto_one_double_keeps_it(name, n, data):
    d = data.draw(st.floats(0.05, 20)) * data.draw(st.sampled_from([1, -1]))
    if name in PERIODIC and data.draw(st.booleans()):  # far out a whole branch is narrower than a gap of doubles
        d *= data.draw(st.sampled_from([1e17, 1e18, 1e20, 1e300]))
    f = {'sqr': lambda t: t * t, 'pown': lambda t: t ** n, 'cosh': math.cosh, 'sin': math.sin, 'cos': math.cos,
         'tan': math.tan}[name]
    lo, lo_closed, hi, hi_closed = data.draw(_mixed_near(f(d)))
    if name in ('sin', 'cos') and abs(d) > 1e16 and data.draw(st.booleans()):  # any two ends squeeze out here
        lo, hi = F(data.draw(st.integers(-99, -1)), 100), data.draw(st.floats(0.01, 0.99))
    if not all(_nearest_in_the_branch_of(name, n, d, v) == d for v in (lo, hi)):
        return
    c = M(lo, hi, start_closed=lo_closed, end_closed=hi_closed)
    got = _rev(name, n, c, M(math.nextafter(d, -INF), math.nextafter(d, INF)))
    assert d in got, (str(c), got)


FORWARD = ('sqrt', 'exp', 'log', 'atan', 'sinh', 'tanh', 'sin', 'cos', 'tan', 'sec')


@pytest.mark.parametrize('name', FORWARD)
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_a_function_of_a_piece_squeezed_onto_one_double_keeps_it(name, data):
    gmpy2 = _gmpy2()
    lo, lo_closed, hi, hi_closed = data.draw(_mixed_near(data.draw(st.floats(0.05, 20))))
    with gmpy2.context(precision=BITS):
        values = {float(getattr(gmpy2, name)(gmpy2.mpq(*v.as_integer_ratio()))) for v in (lo, hi)}
    if len(values) == 1:
        got = getattr(M(lo, hi, start_closed=lo_closed, end_closed=hi_closed), name)()
        assert all(d in got for d in values), got


@pytest.mark.parametrize('hi', [0.3, 0.9])
def test_narrow_far_x_keeps_its_solutions(hi):
    """every double of x that solves: each branch near is narrower than the gap between two of them"""
    gmpy2 = _gmpy2()
    c, x = _piece(F(-4, 5), hi, True, False), M(1e17, 1.000000000000004e17)
    got = _rev('cos', None, c, x)
    with gmpy2.context(precision=200):
        solving = [d for d in (1e17 + 16 * i for i in range(26))
                   if gmpy2.mpq(-4, 5) <= gmpy2.cos(gmpy2.mpfr(d)) < gmpy2.mpq(hi)]
    assert len(solving) == {0.3: 10, 0.9: 15}[hi]
    assert [d for d in solving if d not in got] == []


def test_the_oracle_reads_an_infinite_end_as_neither_float_nor_exact():
    """`_expected` took the -inf of an exact c for a float end and closed ends whose doubles solve nothing"""
    c, x = M(-math.inf, -10 ** 20), M(0, 2)
    assert 1.5707963267948966 not in tan_rev(c, x)  # just below pi/2, where tan is 1.6e16; the solutions are above it
    _check('tan', None, c, x)
