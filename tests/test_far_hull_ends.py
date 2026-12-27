"""
IV-88, IV-93: to nearest, the hull that `sin_rev`, `cos_rev` and `tan_rev` give for a piece of x of more than
`ENUMERATION_CAP` pieces (D12). it took its end from the first branch met from an end of x inward, and the solutions of
a later branch can lie one double further out (floats and exact numbers mixed in `c`), or be that end of x itself (any
`c`). IV-75: a later branch can also hold the end that the first one leaves open (`c` of floats reaching sin's exact 1)

* examples: the wrong ones, with value, type and flag
* a far-out x, against MPFR (gmpy2) at 4000 bits: the hull runs from the least to the greatest end of the rounded
  preimages of every branch that can reach an end of x and of each closed end of x that is a solution, a double at an
  end of x that no solution in x rounds to left out of each (D-176). those
  branches lie around the points where a rounding changes, which far out are up to 2**900 branches apart
* the same results, asked only what holds whatever the rounding rules: no closed end of x that is a solution is left
  out, a closed end of the result has a solution that rounds to it, and nothing lies outside the outward result of an x
  one ulp wider
* c is drawn all of floats or all of exact numbers as well: those keep the end of the first branch met, but that
  a closed end of x that is a solution is held
"""
import math
import warnings
from fractions import Fraction as F

import pytest
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import kernel
from multiinterval import reverse
from multiinterval.elementary import round_rational
from tests.test_mixed_reverse_ends import BITS
from tests.test_mixed_reverse_ends import PERIODIC
from tests.test_mixed_reverse_ends import _branches
from tests.test_mixed_reverse_ends import _expected
from tests.test_mixed_reverse_ends import _fraction
from tests.test_mixed_reverse_ends import _gmpy2
from tests.test_mixed_reverse_ends import _mixed_sets
from tests.test_mixed_reverse_ends import _plain
from tests.test_mixed_reverse_ends import _rounds
from tests.test_mixed_reverse_ends import _unreached

M = MultiInterval
INF = math.inf
MAX_ULP = F(2) ** 971


def _rev(name, c, x):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return getattr(reverse, f'{name}_rev')(c, x)


def _piece(lo, hi, lo_closed=True, hi_closed=True):
    return M(lo, hi, start_closed=lo_closed, end_closed=hi_closed)


# EXAMPLES

# a closed float end of x that is a solution: one piece of c, and the item's first case, several pieces and an exact end
ONE_PIECE = 'sin', _piece(F(-41177544417338073253631583408267, 41943040000000000000000000000000), 0.8677429623035371,
                          False, False), _piece(-1.789153555724227e+17, -1.7891535316976224e+17, False, True)
SEVERAL = ('tan', _piece(F(-590000000000000000000000000000000000000001, 5 * 10 ** 39), -118.0) | M(27.6),
           _piece(F(-90000000000000008, 3), -2.9999999999993004e+16, False, True))
# no branch holds the end: the open float end of c rounds onto it wherever the solutions are near it
IN_NO_BRANCH = ('sin', _piece(-0.9220663649182301, F(1173307078531867, 4503599627370496), False, False),
                M(-8.698624909289387e+58, -8.698624909289382e+58))


# every end of c a float and open, rounding onto the closed end of x, which is a solution (IV-93): far out, and near,
# where x holds more than ENUMERATION_CAP pieces
ALL_FLOAT_HIGH = ('sin', _piece(-0.9166283267264026, 0.5934365632513043, False, False),
                  M(3506925376518223.5, 3506925376525256.5))
ALL_FLOAT_LOW = ('sin', _piece(-0.6040480919939414, -0.49765474743214544, False, False),
                 M(1119900303396504.0, 6213842508248906.0))
ALL_FLOAT_CAPPED = ('tan', _piece(0.25933624960962326, 0.30933624960962325, False, False), M(0.3, 8000))

# an exact x of a few doubles' width, no branch's rounded preimage in it: the doubles its ends round to (D-26)
FEW_DOUBLES = ('sin', _piece(-0.5, 1.0, False, False), M(-9444732965739292262400, -9444732965739290689536))

# IV-75: c's floats reach the image end 1, so the first branch met is open at a double that the next one holds
NEXT_CLOSES_LOW = ('cos', _piece(-0.49999999999999994, 1.0, False),
                   M(4.9286593718955475e+17, 4.9286593718955475e+17 + 6400))
NEXT_CLOSES_HIGH = ('cos', _piece(0.9999999999999999, 1.0, False), M(26626639140.529907, 26626646191.529907))

# all floats but for the exact image end 1 in place of c's 1.0: x's end is no solution, so the hull stays open there
# (master's fuzz at a0ff6c6, a wrong oracle then)
IMAGE_END = ('sin', _piece(F(-1, 2), 0, False, False) | _piece(0.0, 1.0, False),
             M(-4.102918456915194e+16, -4.102918456914493e+16))

# a later branch's float solution meets x's exact end of the same number: the end is that exact number (D-31, a tie), which
# the oracle's flag alone lost (the fuzz at f0df4ad, a wrong oracle then)
NEXT_CLOSES_EXACT = ('sin', _piece(F(-1, 2), 0, False, False) | _piece(0.0, 1.0, False),
                     M(-1.1307821214581662e+74, int(-1.130782121458166e+74)))

# not far out: the solutions of the last branch in x lie wholly in the slack of the rounding, a period short of 7000
NEAR = 'sin', _piece(0.5068854299491697, F(9, 10), False), M(0, 7000)


@pytest.mark.parametrize('case, wanted', [
    (NEAR, '(0.5315678019406647, 7000]'),
    (ONE_PIECE, '(-1.789153555724227e+17, -1.7891535316976224e+17]'),
    (SEVERAL, '(-90000000000000008/3, -2.9999999999993004e+16]'),
    (IN_NO_BRANCH, '[-8.698624909289387e+58, -8.698624909289382e+58]'),
    (ALL_FLOAT_HIGH, '[3506925376518223.5, 3506925376525256.5]'),
    (ALL_FLOAT_LOW, '[1119900303396504.0, 6213842508248905.0]'),
    (ALL_FLOAT_CAPPED, '[0.3, 7998.794896039613]'),
    (NEXT_CLOSES_LOW, '[4.9286593718955475e+17, 4.9286593718956115e+17]'),
    (NEXT_CLOSES_HIGH, '[26626639145.936775, 26626646189.387505]'),
], ids=['near', 'one piece', 'several', 'in no branch', 'all float, high end', 'all float, low end', 'all float, capped',
        'the next branch closes the low end', 'the next branch closes the high end'])
def test_examples(case, wanted):
    assert str(_rev(*case)) == wanted


# THE ORACLE

def _ulp(v):
    return min(F(math.ulp(round_rational(v, 0))), MAX_ULP) if abs(v) < F(2) ** 1024 else MAX_ULP


def _near(name, c, x, end, side):
    """
    the rounded preimage in x, and the exact one, around one end of x: of the branches from the one before x to the one
    after it, inward (on `side`), those near each point, half an ulp apart, where a rounding changes. of c's pieces of
    floats only the first branch in x gives end values, as for a c of floats alone: a later one differs only where sin's
    exact 1 cuts a piece, by the enclosure of the solution there. whether an end is closed is asked of the two branches
    after the first as well (IV-75), returned third
    """
    e = F(end)
    u = min(_ulp(end), _ulp(math.nextafter(float(end), 0)))  # the gap below a power of two is the smaller one
    points = {e} | {u * (math.floor(e / u) + F(n, 2)) for n in range(-3, 7)}
    windows = [M(p - 1, p + 1) for p in ({min(points), e, max(points)} if u < 1 else points)]
    branches = {k * side: w for w in windows for k, _ in _branches(name, None, w)}
    reach = {k for v in (x.inf, x.sup) for k, _ in _branches(name, None, M(F(v)), 1)}
    pieces = list(kernel.pairs(c.cuts))
    floats = [p for p in pieces if all(isinstance(cut.value, float) for cut in p)]
    rounded, true, later, met = [], [], [], None
    found = []
    for k in sorted(k for k in branches if min(reach) <= k * side <= max(reach)):
        for group in (floats, [p for p in pieces if p not in floats]):
            if group:
                r, t = _expected(name, None, M.from_cuts(kernel.normalize(group)), branches[k], lambda j: j == k * side)
                true.append(t)
                found.append((k, group, kernel.intersection(r, x.cuts)))
    lost = _unreached(kernel.union(*true), x) if _rounds(c) else ()
    for k, group, r in found:
        r = kernel.difference(r, lost)
        if group is not floats or met is None:
            rounded.append(r)
        if group is floats and r and met is None:
            met = k
    if met is not None:
        with _gmpy2().context(precision=BITS):
            pi = _fraction(_gmpy2().const_pi())
        for j in ((met + 1) * side, (met + 2) * side):
            window = M(j * pi - 1, j * pi + 1)
            r, _ = _expected(name, None, M.from_cuts(kernel.normalize(floats)), window, lambda i, j=j: i == j)
            later.append(kernel.difference(kernel.intersection(r, x.cuts), lost))
    return kernel.union(*rounded), kernel.union(*true), kernel.union(*later)


def _solves(name, c, d):
    """whether f(d) is in c, with MPFR at `BITS` bits"""
    gmpy2 = _gmpy2()
    with gmpy2.context(precision=BITS):
        return kernel.contains_point(c.cuts, _fraction(getattr(gmpy2, name)(gmpy2.mpfr(d))))


def _holds(true, v):
    return kernel.contains_point(true, F(v))


def _check(name, c, x):
    (lo, lo_closed, hi, hi_closed), = kernel.pieces(x.cuts)
    result = _rev(name, c, x)
    where = f'{name}_rev({c!r}, {x!r}) = {result!r}'
    solution_ends, own_ends = [], []
    rounded, later = [], []
    for end, closed, side in ((lo, lo_closed, 1), (hi, hi_closed, -1)):
        near, true, after = _near(name, c, x, end, side)
        rounded.append(near)
        later.append(after)
        if closed and _holds(true, end):
            solution_ends.append(kernel.normalize([kernel.piece(end, end)]))
            own_ends.append(end)
    expected = kernel.union(*rounded)
    if not expected:  # x between two far doubles: the points of D-26 alone (`_keep_squeezed`), an end's own double
        for end in own_ends:
            assert float(end) in result, f'{where} leaves out the double of {end!r}'
        return
    for end in own_ends:
        assert end in result, f'{where} leaves out {end!r}'
    hull = kernel.hull(kernel.union(expected, *solution_ends))
    after = kernel.union(*later)
    for cut in (hull[0], hull[-1]):  # the flag alone: an open end that a later branch holds is closed
        held = kernel.intersection(after, kernel.normalize([kernel.piece(cut.value, cut.value)]))
        if held:  # in the branch's own type: x's exact end met by a float solution is exact (D-31, a tie)
            hull = kernel.union(hull, held)
    for cut in (hull[0], hull[-1]):  # D-175: an open end whose double is a solution in x is closed
        d = cut.value
        if isinstance(d, float) and math.isfinite(d) and kernel.contains_point(x.cuts, d) and _solves(name, c, d):
            hull = kernel.union(hull, kernel.normalize([kernel.piece(d, d)]))
    assert result.cuts == hull, f'{where}, not {M.from_cuts(hull)!r}'
    assert [type(cut.value) for cut in result.cuts] == [type(cut.value) for cut in hull], where
    for v, closed in ((result.inf, result.inf_closed), (result.sup, result.sup_closed)):
        if closed and isinstance(v, float) and _ulp(v) < 32:  # else whole branches round to it
            true = _near(name, c, x, v, 1)[1]
            zone = M(F(v) - _ulp(v) / 2, F(v) + _ulp(v) / 2)
            assert kernel.intersection(true, zone.cuts), f'{where}: no solution rounds to {v!r}'
    # a float's solution just outside x can round onto x's end, so the outward result is that of an x one ulp wider
    outer = _rev(name, OutwardMultiInterval.from_cuts(c.cuts), M(_plain(F(lo) - _ulp(lo)), _plain(F(hi) + _ulp(hi))))
    assert result.issubset(M(outer.inf, outer.sup)), where


# THE OPERANDS

@st.composite
def _sets(draw, name):
    """mixed pieces, and often an exact piece or one of floats beside them"""
    limit = 1 if name != 'tan' else 200
    out = draw(_mixed_sets(name, None)) if draw(st.booleans()) else M()
    for kind in draw(st.sampled_from(('fe', 'ef', 'fe ee', 'ef ff', 'ff ee', 'ff ee fe'))).split():
        a, b = sorted(draw(st.tuples(*[st.floats(-limit, limit, allow_subnormal=False)] * 2)))
        a, b = (v if t == 'f' else _plain(F(v).limit_denominator(1000)) for v, t in zip((a, b), kind))
        if a == b:
            out |= M(a)
        elif a < b:
            out |= _piece(a, b, draw(st.booleans()), draw(st.booleans()))
    return out


@st.composite
def _far(draw):
    """a piece of x wide enough for the hull, each end a double or an exact number between two (rarely narrow, or empty)"""
    exponent = draw(st.one_of(st.floats(49, 62), st.floats(49, 62), st.floats(62, 1023)))
    end = draw(st.sampled_from((-1, 1))) * 2.0 ** exponent
    u = _ulp(end)
    width = max(F(7000), draw(st.integers(1, 5)) * u) + draw(st.integers(0, 60))
    ends = []
    for v in sorted((F(end), F(end) + draw(st.sampled_from((-1, 1))) * width)):
        how = draw(st.integers(0, 3))
        if how < 3 and abs(v) <= F(1.7e308):
            v = round_rational(v, 0)
        else:
            v = _plain(v + u * F(draw(st.integers(-8, 8)), draw(st.sampled_from((8, 24)))))
        ends.append((v, draw(st.sampled_from((True, True, False)))))
    (lo, lo_closed), (hi, hi_closed) = sorted(ends)  # an ulp past 7000: a rounded end can pass the other one
    return _piece(lo, hi, lo_closed, hi_closed)


# THE PROPERTIES

@pytest.mark.parametrize('name', PERIODIC)
@settings(max_examples=60, deadline=None)
@given(data=st.data())
def test_the_hull_against_mpfr(name, data):
    c, x = data.draw(_sets(name)), data.draw(_far())
    image = M(-1, 1)
    if not c or not x or name != 'tan' and (image.issubset(c) or not c & image) or x.sup - x.inf < 6900:
        return
    _check(name, c, x)


@pytest.mark.parametrize('case', [ONE_PIECE, SEVERAL, IN_NO_BRANCH, FEW_DOUBLES, NEXT_CLOSES_LOW, NEXT_CLOSES_HIGH,
                                  NEXT_CLOSES_EXACT, IMAGE_END],
                         ids=['one piece', 'several', 'in no branch', 'a few doubles', 'next closes low', 'next closes high',
                              'next closes at an exact end', 'image end'])
def test_the_examples_against_mpfr(case):
    pytest.importorskip('gmpy2')
    _check(*case)
