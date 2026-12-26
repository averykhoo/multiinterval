"""
IV-62: fma, `%`, `//`, hypot and cancel_minus decide each result end from the operand ends that produce it,
as `+ - * /` do (D29, D31): with operands that mix floats and exact numbers, an end only exact operand ends
give stays exact, and every other end is rounded as before. with no float the result is the exact set,
and with every finite end a float it is the exact result rounded once, both unchanged

* examples, one or more per op, in both classes: type, value and flag of each end
* the oracle on mixed operands: each op applied to the operands read exactly (each float as the Fraction it
  denotes). an exact-typed end of the result is one of the exact result's own cuts; a float end is the exact
  end rounded (outward: down at a start, up at an end, open where it moved; to nearest: the nearest double,
  or an exact corner a hair inside that end which lies further out than its double, IV-83).
  outward, the exact result is inside the result (containment), and the result is inside what the op gave
  before IV-62 (`float_cuts` of the exact result: tighten only)
* all-float and all-exact operands give what they gave before, types included, but for a one-double gap of an all-float
  `%` that the exact result lacks (IV-72; `test_all_float_gaps.py`)
* to nearest, each end of fma and hypot is the outermost of all corners, each rounded by its own rule, and the op at
  closed ends lies in the op over the pieces, for `%` and `//` too (IV-83): corners and roots are computed here
* the same for `+`, `-` and `expand`, whose open corners inside a box do not count (IV-84); `*` and `/` are checked too
* `+ - * /` run under the same oracle since IV-72: a gap to nearest only where the exact result has one;
  `**`, `expand` and the even functions (IV-75) have their own tests of that
"""
import itertools
import math
import warnings
from fractions import Fraction

import numpy as np
import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import functions
from multiinterval import kernel
from multiinterval import modulo
from multiinterval import ops
from multiinterval.applicator import split_pieces
from multiinterval.cuts import Cut
from multiinterval.cuts import Side
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.kernel import is_subset
from multiinterval.kernel import pieces
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import float_cuts
from multiinterval.rounding import has_finite_float
from multiinterval.rounding import is_float
from multiinterval.rounding import round_piece
from multiinterval.rounding import round_rational
from tests.strategies import cut_tuples
from tests.strategies import infinities

M, O = MultiInterval, OutwardMultiInterval
F = Fraction
THIRD = F(1, 3)
_NEAR_ONE = 1 - F(1, 10 ** 20)


def _inf(v):
    return v in (-math.inf, math.inf)  # math.isinf raises on an int past the double range


def _ends(x):
    """each piece's ends as `(value, its type, closed)`"""
    return [((lo, type(lo), lo_closed), (hi, type(hi), hi_closed)) for lo, lo_closed, hi, hi_closed in pieces(x.cuts)]


# EXAMPLES: the end an exact corner gives stays exact

def test_fma_keeps_the_exact_end():
    """`(1.5, 2) * 1 + 1/3`'s high end is `2 * 1 + 1/3`: no float in it, so fma keeps 7/3 as `* +` does"""
    for cls, lo_closed in ((O, False), (M, True)):
        got = cls(1.5, 2).fma(1, THIRD)
        assert _ends(got) == [((1.8333333333333333, float, lo_closed), (F(7, 3), F, True))]
        assert repr(got) == repr(cls(1.5, 2) * 1 + THIRD)
    assert _ends(O(THIRD, 2.5).fma(3, F(1, 7))) == [((F(8, 7), F, True), (7.642857142857143, float, False))]


def test_fma_keeps_its_one_rounding():
    """all floats: still one rounding, the exact point 2**-54, where `*` then `+` rounds twice"""
    for cls in (O, M):
        assert _ends(cls(0.1).fma(10.0, -1.0)) == [((2.0 ** -54, float, True), (2.0 ** -54, float, True))]
    assert _ends(O(0.1).fma(10, -1)) == [((2.0 ** -54, float, True), (2.0 ** -54, float, True))]  # 0.1 is float in every corner


def test_mod_keeps_the_exact_ends():
    """`[1/7, 0.25] % 3/7`: 1/7 is `1/7 mod 3/7`, exact; `[0, 5.5] % 3/7` ends at the divisor's own 3/7, open"""
    for cls in (O, M):
        assert _ends(cls(F(1, 7), 0.25) % F(3, 7)) == [((F(1, 7), F, True), (0.25, float, True))]
        assert _ends(cls(0, 5.5) % F(3, 7)) == [((0.0, float, True), (F(3, 7), F, False))]
    # the 0 a box with a float end reaches is a float, as python's `0 % 2.5` is
    assert _ends(O(0) % 2.5) == [((0.0, float, True), (0.0, float, True))]


@pytest.mark.parametrize('cls', [O, M])
def test_mod_has_a_gap_only_where_the_exact_result_has_one(cls):
    """IV-68: `%` splits the dividend at 0, and to nearest the box pieces `(-2, 0)` and `(-inf, -2 + 4.2e-257)` were
    rounded before the union, both open at -2, so the interior point -2 was lost: `(-inf, -2.0) | (-2, 0]`"""
    tiny = 4.244776083817099e-257

    def open_piece(lo, hi):
        return cls.from_cuts((Cut(lo, Side.ABOVE), Cut(hi, Side.BELOW)))
    for dividend, divisor, zero in ((-2, -2, 0), (-2, -2.0, 0.0), (-2.0, -2, 0.0)):
        for got in (open_piece(dividend, tiny) % open_piece(-math.inf, divisor),
                    divmod(open_piece(dividend, tiny), open_piece(-math.inf, divisor))[1]):
            assert _ends(got) == [((-math.inf, float, False), (zero, type(zero), True))]
            assert -2 in got
    # mirrored, a positive divisor
    assert _ends(open_piece(-tiny, 2) % open_piece(2, math.inf)) == [((0, int, True), (math.inf, float, False))]
    # a gap the exact result has stays: 2 % 3 .. 4 % 3 never reaches (1, 2)
    assert _ends(cls(2, 4.0) % 3) == [((0.0, float, True), (1.0, float, True)), ((2, int, True), (3, int, False))]
    # to nearest a box's end that rounds past another box's exact end still counts (D-29, D-138): python's
    # `-1e-20 % 3` is 3.0, so the 3 is closed; and `(-1.3e-179, 0) % 5/3` is `(5/3 - 1.3e-179, 5/3)`, whose low end
    # rounds to 1.6666666666666667, past 5/3: that was a piece of its own beside `[0.0, 5/3)`
    nearest = cls is M
    assert _ends(cls(-1e-20, 5.0) % 3) == [((0.0, float, True), (3, int, nearest))]
    # the exact union's end, 2 - 0.09999999999999999, rounds to 1.9, short of the other box's exact end 19/10: 1.9 is inside
    # the exact result, so closed (python's `-0.09999999999999999 % (2 - F(1, 10**18))` is 1.9)
    if nearest:
        assert _ends(cls(F(-1, 10), -0.09999999999999999) % open_piece(0, 2)) == [((0.0, float, True), (1.9, float, True))]
    dividend = open_piece(-1.3199842219447736e-179, 0.0).cuts + open_piece(0.0, 3.0).cuts
    assert _ends(cls.from_cuts(dividend) % F(5, 3)) == [
        ((0.0, float, True), (1.6666666666666667, float, False) if nearest else (F(5, 3), F, False))]


def _set(*parts):
    return M.from_cuts(kernel.normalize(kernel.piece(*p) for p in parts))


def _points(*values):
    return _set(*((v, v) for v in values))


def test_arithmetic_has_a_gap_only_where_the_exact_result_has_one():
    """IV-72: `+ - * /` to nearest rounded each box before the union, so two boxes that overlap by less than an ulp
    could both end open at one double, which was then in neither"""
    unit, double = _set((0.0, 1.0, False, False)), _set((1.0, 2.0, False, False))
    assert _ends(unit + _points(0, _NEAR_ONE)) == [((0.0, float, False), (2.0, float, False))]
    assert _ends(_points(0, _NEAR_ONE) + unit) == [((0.0, float, False), (2.0, float, False))]
    assert _ends(unit - _points(0, -_NEAR_ONE)) == [((0.0, float, False), (2.0, float, False))]
    assert _ends(double * _points(1, 2 * _NEAR_ONE)) == [((1.0, float, False), (4.0, float, False))]
    assert _ends(double / _points(1, F(1, 2) / _NEAR_ONE)) == [((1.0, float, False), (4.0, float, False))]
    # the same between an exact end and a float one: the start `0.0 + 2 - 10**-17` rounds to 2.0, past the exact end 2 - 10**-18
    a, b = _set((0.0, 1 - F(1, 10 ** 18), False, False)), _points(1, 2 - F(1, 10 ** 17))
    assert _ends(a + b) == [((1.0, float, False), (3 - F(1, 10 ** 17) - F(1, 10 ** 18), F, False))]
    # a gap the exact result has stays, one point or less than an ulp wide
    for step in (1, 1 + F(1, 10 ** 20)):
        assert _ends(unit + _points(0, step)) == [((0.0, float, False), (1.0, float, False)),
                                                  ((1.0, float, False), (2.0, float, step > 1))]  # D-175: 2 < 1 + step


def test_arithmetic_fills_a_false_gap_between_two_exact_ends():
    """IV-72: inside one box a float corner can round back past an exact corner, so both ends facing a false gap can be
    exact numbers; they still round to one double"""
    high, tiny = F(0.7) + F(1, 10 ** 17), F(1, 2 * 10 ** 17)
    a, b = _set((0.7, high)), _set((F(1, 2), F(3, 2)), (F(3, 2) + tiny, F(5, 2), False, True))
    got, inside = a * b, F(3, 2) * high + F(1, 10 ** 19)
    assert _ends(got) == [((0.35, float, True), (1.75, float, True))]
    y = F(3, 2) + F(1, 10 ** 17)
    assert y in b and inside / y in a and inside in got  # it was in neither piece
    b = _set((F(1, 3), F(4, 3), False, False), (-F(2, 3) + tiny, F(1, 3) - F(1, 10 ** 18), False, True))
    assert len(_ends(a / b)) == len(_ends(M.from_cuts(exact_cuts(a.cuts)) / b)) == 2  # one at each side of 0


def test_arithmetic_without_a_false_gap_is_unchanged():
    """IV-72: with no false gap to fill the result is the union of the rounded boxes, as before: an exact end inside the
    exact result stays, although the exact result's own end is a float one (D-138: no answer is lost)"""
    a, b = _set((-0.9, -0.9), (F(-9, 10), F(1, 10))), _set((1, 7))
    assert F(-9, 10) * 7 == F(-63, 10) and F(-63, 10) < -6.3
    assert _ends(a * b) == [((F(-63, 10), F, True), (F(7, 10), F, True))]
    # an exact end past the doubles is not replaced by the inf that another box's end overflowed to
    got = _set((4.999999999999999, 4.999999999999999), (5, 5)) * _set((2 * 10 ** 309, math.inf))
    assert _ends(got) == [((10 ** 310, int, True), (math.inf, float, True))]


def test_arithmetic_fills_a_false_gap_and_leaves_the_other_pieces():
    """IV-72: a double that two ends share in one place changes no other piece; the pieces beside a false gap become one,
    its outer ends as they were"""
    far = _set((F(-9, 10), 5e-324, True, False), (1000, 1000)) / _set((2.0, F(200000000000000000001, 10 ** 20)))
    assert _ends(far)[0] == ((-0.45, float, True), (0, int, True))
    unit = _set((0.0, 1.0, False, False), (F(100), 100.1, False, True))
    got = _ends(unit + _points(0, _NEAR_ONE))
    assert got == [((0.0, float, False), (2.0, float, False)), ((100, int, False), (100.1, float, True)),
                   ((100 + _NEAR_ONE, F, False), (101.1, float, True))]
    # the false gap below an exact end: the end of the joined piece is that exact number, not its double
    a = _set((0.0, 1.0, False, False), (1, F(4, 3)))
    assert _ends(a + _points(0, _NEAR_ONE))[-1][1] == (F(7, 3) - F(1, 10 ** 20), F, True)


def test_arithmetic_keeps_an_exact_point_one_point():
    """D31 across boxes: `(1/3 - 0.1) + 0.1` is exactly 1/3, as `1/3 + 0` is: one point, not `{[1/3], [0.3333333333333333]}`"""
    rest = THIRD - F(0.1)
    a, b = _points(THIRD, rest), _points(0, 0.1)
    got = _ends(a + b)
    assert ((THIRD, F, True), (THIRD, F, True)) in got
    assert len(got) == 3  # rest, 1/3 (from two boxes), 1/3 + 0.1


def test_arithmetic_drops_the_double_of_an_exact_point():
    """D-31 across boxes (IV-72): 1/2 / 3 is the point 1/6, and python's 0.5 / 3.0, the double of that same exact value,
    is no member beside it, as `{-5/2, 0.5} % -1/3` is -1/6 alone"""
    got = _points(F(-1, 2), 0.5) / _points(-3.0, 3)
    assert 0.5 / -3.0 not in got
    assert _ends(got) == [((F(-1, 6), F, True),) * 2, ((0.16666666666666666, float, True),) * 2]
    # past the doubles the exact number stays, not the inf that 1e200 * 1e200 overflows to
    big = int(1e200)
    assert _ends(_points(1e200, -big) * _points(big, -big)) == [((v, int, True),) * 2 for v in (-big ** 2, big ** 2)]
    # a double that is another exact point's answer too stays, here of 1/3 + 10**-20, which only a float gives
    near = float(THIRD)
    third_from_float, beside = THIRD - F(0.1), THIRD - F(0.1) + F(1, 10 ** 20)
    got = _ends(_points(THIRD, third_from_float, beside) + _points(0, 0.1))
    assert ((THIRD, F, True),) * 2 in got and ((near, float, True),) * 2 in got


def test_arithmetic_keeps_pythons_float_answers():
    """D-138: a box's float end that rounds past another box's exact end still counts, as python's own answer does: here
    `0.0625 + t` is a hair below 1/10 and rounds to 0.1, which is above 1/10"""
    tiny = F(1, 10 ** 20)
    t = F(1, 10) - F(1, 16) - tiny
    assert 0.0625 + t == 0.1 and F(0.1) > F(1, 10)
    got = _set((0, 0.0625), (F(1, 16) + tiny,) * 2) + _set((0, t))
    assert _ends(got) == [((0, int, True), (0.1, float, True))]


def test_arithmetic_keeps_the_crossed_shape():
    """D-29, D-138: a piece whose float end rounds past its exact one is the piece between the two values, each end
    keeping its flag, beside another box too"""
    lo, hi = F(0.1) + F(1, 3), F(0.1) + F(1, 3) + F(1, 10 ** 20)  # [0.1, 0.1 + 10**-20) + 1/3, 0.1 a float
    a = _set((0.1, F(0.1) + F(1, 10 ** 20), True, False))
    near = float(lo)
    assert near > hi
    crossed = [((hi, F, False), (near, float, True))]
    assert _ends(a + THIRD) == crossed
    assert _ends(a + _points(THIRD, 5))[0] == crossed[0]


def test_all_float_arithmetic_has_no_gap_the_exact_result_lacks():
    """D-158, IV-72 (until then the gap stayed, D-134): 0.1 + 0.4 is a hair above the double it rounds to. the whole
    rule for all-float operands is tested in `test_all_float_gaps.py`"""
    total = 0.1 + 0.4
    assert F(0.1) + F(0.4) > F(total)
    got = _set((0.0, 0.1, False, False)) + _points(0.4, total)
    assert F(0.1 + total) < F(0.1) + F(total)  # so the end's double is in the exact set, and closed (D-175)
    assert _ends(got) == [((0.4, float, False), (0.1 + total, float, True))]


_HAIR = F(1, 10 ** 20)


def _mirrored(v):
    """`(-v, 0] | (v - 10**-20, 9)`, v a float in the first piece: |x| covers [0, 9) without a gap"""
    return _set((-v, 0, False, True), (F(v) - _HAIR, 9, False, False))


def test_an_even_power_has_a_gap_only_where_the_exact_result_has_one():
    """IV-72: `x ** n` maps the two sides of 0 onto each other for an even n, and rounded each piece before the union"""
    a = _mirrored(1.1)
    assert _ends(a) == _ends(M.parse('(-1.1, 0]') | M(F(1.1) - _HAIR, 9, start_closed=False, end_closed=False))
    for n in (2, 2.0, 4):
        assert _ends(a ** n) == [((0, int, True), (9 ** int(n), int, False))]
    for n in (-2, -4):
        assert _ends(a ** n) == [((F(1, 9 ** -n), F, False), (math.inf, float, True))]
    # a gap the exact result has stays, one point or less than an ulp wide
    for low in (F(1.1), F(1.1) + _HAIR):
        assert len(_ends(_set((-1.1, 0, False, True), (low, 9, False, False)) ** 2)) == 2
    # an odd power is one-to-one: a piece per piece
    assert len(_ends(a ** 3)) == len(_ends(a ** -3)) == 2
    # the double of a point an exact operand gives goes (D-31, as in `/`)
    assert _ends(_points(-0.1, F(0.1)) ** 2) == [((F(0.1) ** 2, F, True),) * 2]
    # all floats too: 1.1 itself is missing here
    a = _set((-1.1, -1.0, False, False), (1.0, math.nextafter(1.1, 0.0), False, False), (1.1, 2.0, False, False))
    # the gap is 1.1 ** 2, which is no double: 1.2100000000000002 lies on one side of it, so it closes (D-175)
    assert F(1.1) ** 2 != F(1.2100000000000002)
    assert _ends(a ** 2) == [((1.0, float, False), (4.0, float, False))]


@pytest.mark.parametrize('name, v, high', [('cosh', 1.1, 9), ('sech', 1.2, 9), ('cos', 1.1, Fraction(5, 4)),
                                           ('sec', 0.9712880809378350, Fraction(5, 4))])
def test_an_even_function_has_a_gap_only_where_the_exact_result_has_one(name, v, high):
    """IV-75: as the even power, `{(-v, 0], (v - 10**-20, high)}` has no gap in |x|, and f had one at the double that
    both its ends round to (for a v whose f(v) rounds away from the exact piece's open enclosure)"""
    def f(low, first=(-v, 0, False, True)):
        return _ends(getattr(_set(first, (low, high, False, False)), name)())
    got = f(F(v) - _HAIR)
    assert len(got) == 1
    assert (1, int, True) in got[0]  # f(0)
    # a gap with no double in it closes: the double f(v) rounds to is in f of the float side (D-175)
    assert len(f(F(v))) == len(f(F(v) + _HAIR)) == 1
    assert len(f(F(v) + F(1, 10 ** 9))) == 2  # a gap holding doubles stays
    a = _set((-v, 0, False, True), (F(v) - _HAIR, high, False, False))
    assert len(_ends(getattr(O.from_cuts(a.cuts), name)())) == 1  # outward never had one


def test_an_even_power_too_long_to_build_fills_its_false_gap():
    """IV-72: which pieces overlap is read off |x|, so no power is built for it"""
    one = math.nextafter(1.0, 2.0)
    for n in (10 ** 9, 10 ** 15):
        a = _set((-one, 0, False, True), (F(one) - F(1, 10 ** 40), F(3, 2), False, False))
        got = _quiet(lambda: a ** n)
        assert _ends(got)[0][0] == (0, int, True) and len(_ends(got)) == 1


def test_a_power_with_a_set_of_exponents_fills_a_false_gap_between_rational_ends():
    """IV-72: `(2.0, 4.0) ** 1` and `((4 - 10**-20)**2, 20) ** 1/2` overlap below 4; both round to an open 4.0"""
    a = _set((2.0, 4.0, False, False), ((4 - _HAIR) ** 2, 20, False, False))
    assert F(math.sqrt(2.0)) ** 2 > 2  # in (sqrt 2, 2); 16.0, 0.05 and 0.0625 below are too (D-175)
    assert F(0.05) > F(1, 20) and F(0.0625) < 1 / (4 - _HAIR) ** 2 and (4 - _HAIR) ** 2 < 16
    assert _ends(a ** _points(F(1, 2), 1)) == [
        ((1.4142135623730951, float, True), (2.0, float, False)),  # sqrt(4.0) and 2.0 ** 1, both missing: a real gap
        ((2.0, float, False), (4.47213595499958, float, False)), ((16.0, float, True), (20.0, float, False))]
    assert _ends(a ** _points(F(-1, 2), -1)) == [
        ((0.05, float, True), (0.0625, float, True)), ((0.22360679774997896, float, False), (0.5, float, False)),
        ((0.5, float, False), (0.7071067811865476, float, False))]
    # 2 ** (2 - 10**-20) is irrational, and a directed rounding puts it below 4.0: 4.0 is in that piece, closed (D-175)
    got = _set((2.0, 4.0, False, False)) ** _points(1, 2 - _HAIR)
    assert _ends(got) == [((2.0, float, False), (16.0, float, False))]


def test_expand_has_a_gap_only_where_the_exact_result_has_one():
    """IV-72: `expand` widens each piece and unites them, as `+` does"""
    for low, count in ((3 - _HAIR, 1), (3, 2), (3 + _HAIR, 2)):
        got = _ends(_set((0.0, 1.0, False, False), (low, 4, False, False)).expand(1.0))
        assert len(got) == count and got[0][0] == (-1.0, float, False) and got[-1][1] == (5.0, float, False)


def test_mod_end_that_rounds_to_an_exact_number_is_a_float():
    """IV-72, D-31: 1/2 is the open end of one box, inside the exact result, whose own end 1/2 + 10**-20 comes from the
    float -2.5 and rounds to 0.5: that end is the float, not the exact 1/2"""
    a = _set((F(-46, 9), -2.5, True, False))
    b = _set((0.49999999999999994, F(1, 2), True, False), (3, 3 + _HAIR, False, False))
    exact = _ends(M.from_cuts(exact_cuts(a.cuts)) % M.from_cuts(exact_cuts(b.cuts)))
    assert exact[0][1] == (F(1, 2) + _HAIR, F, False)
    assert _ends(a % b)[0] == ((0.0, float, True), (0.5, float, True))  # 0.5 < 1/2 + 10**-20: in the set (D-175)
    assert _ends(divmod(a, b)[1]) == _ends(a % b)
    # the exact result is [0, 1) and an exact operand gives its 1, so that is exact; the 1.0 the float 2.0 gives closes it
    b = _set((0, 1 + _HAIR, False, True))
    for a, closed in ((_points(-2, 2.0), True), (_points(-2.0, 2), False)):
        (_, (value, kind, flag)), = _ends(a % b)
        assert value == 1 and kind is not float and flag is closed


def test_floordiv_keeps_the_integer_an_exact_corner_gives():
    """`(1.5, 5) // 1`: 5 is `5 // 1`, exact; 1 comes from 1.5, and 2, 3, 4 lie inside a piece with a float end"""
    for cls in (O, M):
        got = _ends(cls(1.5, 5) // 1)
        assert [lo for lo, _ in got] == [(1.0, float, True), (2.0, float, True), (3.0, float, True),
                                         (4.0, float, True), (5, int, True)]


_BEYOND_MINUS_TWO = ((Cut(-math.inf, Side.ABOVE), Cut(-2.0, Side.BELOW)),  # (-inf, -2.0)
                     (Cut(-math.inf, Side.BELOW), Cut(-2.0, Side.ABOVE)))  # [-inf, -2.0]
_BEYOND_TWO = ((Cut(2.0, Side.ABOVE), Cut(math.inf, Side.BELOW)),  # (2.0, inf)
               (Cut(2.0, Side.BELOW), Cut(math.inf, Side.ABOVE)))  # [2.0, inf]


@pytest.mark.parametrize('cls', [O, M])
def test_mod_of_an_exact_point_past_a_float_divisor_is_the_point(cls):
    """IV-69 (the 2.1.0 install trial): `-1/3 % (-inf, -2.0)` is -1/3 for every divisor, the quotient 0 never reads
    the divisor, so the result is the exact point; 2.1.0 gave `[-1/3, -0.3333333333333333]` to nearest, a point
    split in two (`x - y * 0` was tagged as read from the float -2.0), and `(-0.33333333333333337, -1/3]` outward"""
    for divisor in _BEYOND_MINUS_TWO:
        assert _ends(cls(-THIRD) % cls.from_cuts(divisor)) == [((-THIRD, F, True), (-THIRD, F, True))]
    for divisor in _BEYOND_TWO:
        assert _ends(cls(THIRD) % cls.from_cuts(divisor)) == [((THIRD, F, True), (THIRD, F, True))]
    # an exact piece below every divisor is its own remainder, both ends exact
    assert _ends(cls(F(1, 7), THIRD) % cls.from_cuts(_BEYOND_TWO[1])) == [((F(1, 7), F, True), (THIRD, F, True))]


@pytest.mark.parametrize('cls', [O, M])
def test_floordiv_and_divmod_of_an_exact_point_past_a_float_divisor(cls):
    """IV-69: `divmod(-1/3, (-inf, -2.0))` is `([0], [-1/3])`, the exact quotient 0 and the exact remainder"""
    for divisor in _BEYOND_MINUS_TWO:
        assert _ends(cls(-THIRD) // cls.from_cuts(divisor)) == [((0, int, True), (0, int, True))]
        quotient, remainder = divmod(cls(-THIRD), cls.from_cuts(divisor))
        assert _ends(quotient) == [((0, int, True), (0, int, True))]
        assert _ends(remainder) == [((-THIRD, F, True), (-THIRD, F, True))]
        quotient, remainder = divmod(-THIRD, cls.from_cuts(divisor))  # the trial's falsifying case, a scalar dividend
        assert _ends(remainder) == [((-THIRD, F, True), (-THIRD, F, True))]
    for divisor in _BEYOND_TWO:
        quotient, remainder = divmod(cls(THIRD), cls.from_cuts(divisor))
        assert _ends(quotient) == [((0, int, True), (0, int, True))]
        assert _ends(remainder) == [((THIRD, F, True), (THIRD, F, True))]


@pytest.mark.parametrize('cls', [O, M])
def test_an_exact_corner_beats_a_float_one_of_the_same_value(cls):
    """IV-69's siblings (D31: an exact corner beats a float one of the same value). `%` across boxes: -5/2 and 0.5 both
    give -1/6 mod -1/3, so the result is the exact point, which 2.1.0 gave as `{[-1/6], [-0.16666666666666666]}`.
    `cancel_plus` within a piece: a point whose one end exact ends give is that exact point"""
    dividend = M.from_cuts(kernel.union(M(-F(5, 2)).cuts, M(0.5).cuts))
    assert _ends(cls.from_cuts(dividend.cuts) % cls(-THIRD)) == [((-F(1, 6), F, True), (-F(1, 6), F, True))]
    tiny = F(1, 10 ** 400)
    a, b = (Cut(-tiny, Side.ABOVE), Cut(2.5, Side.ABOVE)), (Cut(-tiny, Side.BELOW), Cut(F(5, 2), Side.BELOW))
    v = F(5, 2) - tiny  # 2.1.0: `[v, 2.5]` to nearest, `[v, 2.5)` outward
    assert _ends(cls.from_cuts(a).cancel_plus(cls.from_cuts(b))) == [((v, F, True), (v, F, True))]


def _closure(cuts):
    return kernel.normalize(kernel.piece(lo, hi, True, True) for lo, _, hi, _ in pieces(cuts))


def test_a_nearest_end_crossing_an_exact_one_keeps_the_crossed_shape():
    """D-29 (Q20): to nearest, a rounded end that crosses the exact end beside it gives the piece between the two
    values, each end keeping its flag, as 2.1.0 gave it (IV-69 kept it for 2.1.1, D-137). that piece lies outside
    the outward result's closure by construction: outward's end there is the exact one, and the double the other
    end rounds to is past it"""
    tiny = F(1, 10 ** 400)
    a = (Cut(-5e-324, Side.BELOW), Cut(tiny, Side.BELOW))  # [-5e-324, 10**-400)
    # 7/3 - 5e-324 rounds to nearest 2.3333333333333335, past the exact high end 7/3 + 10**-400
    crossed = [((F(7, 3) + tiny, F, False), (2.3333333333333335, float, True))]
    nearest, outward = M.from_cuts(a).cancel_minus(M(-F(7, 3))), O.from_cuts(a).cancel_minus(O(-F(7, 3)))
    assert _ends(nearest) == crossed
    assert _ends(outward) == [((2.333333333333333, float, False), (F(7, 3) + tiny, F, False))]
    assert _ends(M.from_cuts(a).cancel_plus(M(F(7, 3)))) == crossed
    assert not is_subset(nearest.cuts, _closure(outward.cuts))
    # -10**400 + 0.5 overflows to nearest -inf, past the exact low end -10**400
    dividend, big = (Cut(-1, Side.ABOVE), Cut(0.5, Side.BELOW)), -10 ** 400  # (-1, 0.5)
    nearest, outward = M.from_cuts(dividend) % big, O.from_cuts(dividend) % big
    assert _ends(nearest)[0] == ((-math.inf, float, False), (big, int, False))
    assert _ends(outward)[0] == ((big, int, False), (-1.7976931348623157e308, float, False))


def test_hypot_keeps_the_exact_end():
    """`hypot(3/7, 4/7)` is 5/7 exactly; the float 1.5 gives the high end"""
    assert _ends(O(F(3, 7), 1.5).hypot(F(4, 7))) == [((F(5, 7), F, True), (1.605157503874588, float, False))]
    assert _ends(M(F(3, 7), 1.5).hypot(F(4, 7))) == [((F(5, 7), F, True), (1.605157503874588, float, True))]


def test_cancel_minus_keeps_the_exact_end():
    """`[1/3, 10.5]` minus `[0, 1]`: the low end `1/3 - 0` is exact, the high `10.5 - 1` a float"""
    for cls in (O, M):
        assert _ends(cls(THIRD, 10.5).cancel_minus(cls(0, 1))) == [((THIRD, F, True), (9.5, float, True))]
        assert _ends(cls(THIRD, 10.5).cancel_plus(cls(-1, 0))) == [((THIRD, F, True), (9.5, float, True))]
    # a rounded end still moves outward and opens
    assert _ends(O(F(1, 10), 1.0).cancel_minus(O(0, 1e-20))) == [((F(1, 10), F, True), (1.0, float, False))]


# THE ORACLE ON MIXED OPERANDS

def _quiet(fn, *args):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return fn(*args)


OPS = {
    'fma': (3, ops.fma),
    'mod': (2, modulo.mod),
    'floordiv': (2, modulo.floordiv),
    'hypot': (2, functions.hypot),
    'cancel_minus': (2, ops.cancel_minus),
}

# `+ - * /` decided each end per corner before IV-62 and join the oracle for IV-72 (one piece per exact piece)
ARITHMETIC = {'add': (2, ops.add), 'sub': (2, ops.sub), 'mul': (2, ops.mul), 'div': (2, ops.div)}
ORACLE_OPS = {**OPS, **ARITHMETIC}

mixed_tuples = cut_tuples(max_pieces=2)


def _old_hypot(a, b, outward):
    """hypot before IV-62: every end under the float rules when an operand has a float"""
    squares = ops.add(ops.power(exact_cuts(a), 2), ops.power(exact_cuts(b), 2))
    fn = functions._Function('sqrt', outward, None, float_operands=has_finite_float(a) or has_finite_float(b))
    return kernel.normalize(kernel.piece(lo, hi, lo_c, hi_c) for p in kernel.pieces(squares)
                            for lo, lo_c, hi, hi_c in fn.monotone(p))


def _old_mod(a, b, outward):
    """`%` before IV-62 with a float operand: each box's piece rounded whole (`round_piece`), then the union"""
    dividend, divisor = kernel.restrict(a, modulo._FINITE), kernel.restrict(b, modulo._NONZERO)
    xs = split_pieces([modulo._exact(p) for p in kernel.pieces(dividend)], (0,))
    ys = [modulo._exact(p) for p in kernel.pieces(divisor)]
    return kernel.normalize(kernel.piece(lo, hi, lo_c, hi_c) for x in xs for y in ys for p in modulo._box(x, y)
                            for lo, lo_c, hi, hi_c in (round_piece(p, outward),))


def _before(name, operands, outward):
    """what the op gave before IV-62: the exact result, every finite end rounded once if a float is in"""
    arity, fn = ORACLE_OPS[name]
    if name == 'hypot':
        return _quiet(_old_hypot, *operands, outward)
    if name == 'mod' and any(has_finite_float(x) for x in operands):
        return _quiet(_old_mod, *operands, outward)
    exact = _quiet(fn, *(exact_cuts(x) for x in operands))
    return float_cuts(exact, outward) if any(has_finite_float(x) for x in operands) else exact


def _exact_corner_values(name, operands):
    """the op's rational values at one exact end of each operand; none for cancel_minus, which has no such value"""
    if name == 'fma':
        return {q for q, _, from_float, _ in _quiet(_fma_corners, *operands) if not from_float}
    if name == 'hypot':
        return {_root_candidate(q, True, False, True)[0] for q, _, from_float, _ in _hypot_corners(*operands)
                if not from_float}
    if name in ('mod', 'floordiv'):
        ends = [[kernel.normalize([kernel.piece(q, q)]) for q, _, from_float in _finite_ends(x) if not from_float]
                for x in operands]
        return {cut.value for pair in itertools.product(*ends) for cut in _quiet(ORACLE_OPS[name][1], *pair)}
    return set()


def _pieces_of_the_exact_result(name, operands, exact):
    """how many there are; for hypot of the squares, since the enclosures of two irrational roots can run together"""
    if name == 'hypot' and exact:
        exact = ops.add(*(ops.power(exact_cuts(x), 2) for x in operands))
    return len(list(pieces(exact)))


def _cut_set(cuts):
    return {(cut.value, cut.side) for cut in cuts}


@pytest.mark.parametrize('name', sorted(ORACLE_OPS))
@pytest.mark.parametrize('outward', [True, False])
@settings(max_examples=120, deadline=None)
@given(a=mixed_tuples, b=mixed_tuples, c=mixed_tuples)
# CI fuzz run 48965999176 (2026-12-12): `(-2, 4.2e-257) % (-inf, -2)` to nearest was `(-inf, -2.0) | (-2, 0]`,
# the box `[0, 4.2e-257) % (-inf, -2)` = `(-inf, -2 + 4.2e-257)` rounded onto the other box's exact -2 (IV-68)
@example(a=(Cut(-2, Side.ABOVE), Cut(4.244776083817099e-257, Side.BELOW)),
         b=(Cut(-math.inf, Side.ABOVE), Cut(-2, Side.BELOW)), c=())
# the same with a float divisor end: the hole was between two ends whose value the exact result holds inside
@example(a=(Cut(-2, Side.ABOVE), Cut(4.244776083817099e-257, Side.BELOW)),
         b=(Cut(-math.inf, Side.ABOVE), Cut(-2.0, Side.BELOW)), c=())
# to nearest the high end was 10**-400 / 2, one box's exact end but inside the exact result, whose own end (10**-400,
# from the float 0.0 dividend end's box) rounds to 0.0 (IV-68)
@example(a=(Cut(0.0, Side.BELOW), Cut(F(1, 10 ** 400), Side.BELOW)),
         b=(Cut(-F(12, 11), Side.BELOW), Cut(1.65, Side.ABOVE)), c=())
# IV-72: `(0.0, 1.0) + {0, 1 - 10**-20}` to nearest was `(0.0, 1.0) | (1.0, 2.0)`; the exact result is one piece
@example(a=(Cut(0.0, Side.ABOVE), Cut(1.0, Side.BELOW)),
         b=(Cut(0, Side.BELOW), Cut(0, Side.ABOVE), Cut(_NEAR_ONE, Side.BELOW), Cut(_NEAR_ONE, Side.ABOVE)), c=())
# the same for `*` and `/`: (1.0, 2.0) scaled by 1 and by a hair under 2, or over 1/2
@example(a=(Cut(1.0, Side.ABOVE), Cut(2.0, Side.BELOW)),
         b=(Cut(1, Side.BELOW), Cut(1, Side.ABOVE), Cut(2 * _NEAR_ONE, Side.BELOW), Cut(2 * _NEAR_ONE, Side.ABOVE)), c=())
@example(a=(Cut(1.0, Side.ABOVE), Cut(2.0, Side.BELOW)),
         b=(Cut(F(1, 2) / _NEAR_ONE, Side.BELOW), Cut(F(1, 2) / _NEAR_ONE, Side.ABOVE), Cut(1, Side.BELOW), Cut(1, Side.ABOVE)), c=())
# both ends facing the false gap are exact numbers: a float corner rounded back past an exact one of its box
@example(a=(Cut(0.7, Side.BELOW), Cut(F(0.7) + F(1, 10 ** 17), Side.ABOVE)),
         b=(Cut(F(1, 2), Side.BELOW), Cut(F(3, 2), Side.ABOVE), Cut(F(3, 2) + F(1, 2 * 10 ** 17), Side.ABOVE), Cut(F(5, 2), Side.ABOVE)), c=())
# a `%` end took the exact type of a number inside the exact result that it only rounds to (IV-72)
@example(a=(Cut(F(-46, 9), Side.BELOW), Cut(-2.5, Side.BELOW)),
         b=(Cut(0.49999999999999994, Side.BELOW), Cut(F(1, 2), Side.BELOW), Cut(3, Side.ABOVE),
            Cut(3 + _HAIR, Side.BELOW)),
         c=())
def test_each_end_is_exact_or_the_exact_end_rounded(name, outward, a, b, c):
    arity, fn = ORACLE_OPS[name]
    operands = (a, b, c)[:arity]
    result = _quiet(fn, *operands, outward)
    exact = _quiet(fn, *(exact_cuts(x) for x in operands), outward)
    before = _before(name, operands, outward)
    exact_cuts_set = _cut_set(exact)
    why = (name, outward, [list(pieces(x)) for x in operands], list(pieces(result)), list(pieces(exact)))
    assert bool(result) == bool(exact), why
    for cut in result:
        if not is_float(cut.value) and not _inf(cut.value):  # an exact end: the exact result's own cut
            # (to nearest, a float piece rounded onto an exact end of another merges into it, and the kernel's tie
            # rule keeps the exact number with the union's flag: a flag to nearest is conservative, the value exact)
            if outward:
                assert (cut.value, cut.side) in exact_cuts_set, why
            elif name in ARITHMETIC:  # within one box, a float corner can round past an exact corner a hair inside it
                assert round_rational(cut.value, NEAREST) in {v if _inf(v) else round_rational(v, NEAREST) for v, _ in exact_cuts_set}, why
            elif cut.value not in {v for v, _ in exact_cuts_set}:  # the same for these at a corner's value (IV-83)
                assert cut.value in _exact_corner_values(name, operands), why
                near = round_rational(cut.value, NEAREST)
                ends = {v if _inf(v) else round_rational(v, NEAREST) for v, _ in exact_cuts_set}
                if name == 'hypot':  # an irrational end of the exact result is given as the double beyond it
                    ends |= {math.nextafter(v, to) for v in ends for to in (-math.inf, math.inf)}
                assert near in ends, why
    # a gap only where the exact result has one: each exact piece is rounded to one piece, and some merge
    assert len(list(pieces(result))) <= _pieces_of_the_exact_result(name, operands, exact), why
    if outward:
        assert is_subset(exact, result), why  # containment: never lost
        assert is_subset(result, before), why  # tighten only: never wider than before
    if result and exact and name != 'hypot':  # hypot's exact class encloses an irrational root: `before` decides it
        (lo, lo_closed, *_), (*_, hi, hi_closed) = list(pieces(exact))[0], list(pieces(exact))[-1]
        (got_lo, got_lo_closed, *_), (*_, got_hi, got_hi_closed) = list(pieces(result))[0], list(pieces(result))[-1]
        for end, closed, got, got_closed, direction in ((lo, lo_closed, got_lo, got_lo_closed, DOWN),
                                                        (hi, hi_closed, got_hi, got_hi_closed, UP)):
            if _inf(end):
                assert got == end, why
            elif outward:
                assert got == end or got == round_rational(end, direction), why
                assert got_closed == (closed and got == end), why  # a moved end is open, a kept one keeps its flag
            else:  # to nearest a piece's ends can cross, so a hull end is between the exact end and its nearest double
                near = round_rational(end, NEAREST)
                assert (min(end, near) <= got <= max(end, near)
                        or name in ARITHMETIC and not _inf(got) and round_rational(got, NEAREST) == near), why


@settings(max_examples=150, deadline=None)
@given(a=mixed_tuples, n=st.sampled_from([2, 4, -2, -4, 3, -1, -3]))
@example(a=_mirrored(1.1).cuts, n=2)
@example(a=_mirrored(0.7).cuts, n=-4)
@example(a=_points(-0.1, F(0.1)).cuts, n=2)
def test_a_mixed_power_has_no_more_pieces_than_the_exact_one(a, n):
    result, exact = _quiet(ops.power, a, n), _quiet(ops.power, exact_cuts(a), n)
    assert len(list(pieces(result))) <= len(list(pieces(exact))), (a, n, result, exact)


@pytest.mark.parametrize('name', sorted(OPS))
@pytest.mark.parametrize('outward', [True, False])
@settings(max_examples=60, deadline=None)
@given(data=st.data())
def test_all_float_and_all_exact_operands_are_unchanged(name, outward, data):
    """every finite end a float: the exact result rounded once (the 1788 layer's case); none: the exact result. a gap of
    one double in an all-float `%` is filled where that double lies inside a piece of the exact result (IV-72)"""
    arity, fn = OPS[name]
    floats = cut_tuples(values=st.one_of(st.floats(-20, 20, allow_nan=False, allow_infinity=False),
                                         st.sampled_from([0.0, 0.5, 2.0, -1.0]), infinities), max_pieces=2)
    exacts = cut_tuples(values=st.one_of(st.integers(-20, 20), st.fractions(-20, 20, max_denominator=6),
                                         infinities), max_pieces=2)
    for strategy in (floats, exacts):
        operands = tuple(data.draw(strategy) for _ in range(arity))
        result = _quiet(fn, *operands, outward)
        before = _before(name, operands, outward)
        assert not ops.mixed(*operands)  # so the per-end machinery is never entered
        if name == 'mod' and not outward:
            exact = _quiet(fn, *(exact_cuts(x) for x in operands), outward)
            for end, start in zip(before[1::2], before[2::2]):
                d = end.value
                if d == start.value and any(lo < d < hi for lo, _, hi, _ in pieces(exact)):
                    before = kernel.union(before, kernel.normalize([kernel.piece(d, d)]))
        typed = [(type(cut.value), cut.value, cut.side) for cut in result]
        assert typed == [(type(cut.value), cut.value, cut.side) for cut in before], (name, operands)


def test_kept_end_needs_the_same_side():
    """`exact_ends` keeps an exact cut only where the probe has the same value on the same side"""
    keep = ops.exact_ends(kernel.normalize([kernel.piece(F(1, 3), 0.5, True, False)]))
    assert keep(F(1, 3), True, True) and not keep(F(1, 3), True, False) and not keep(F(1, 3), False, True)
    assert not keep(0.5, False, False)  # a float cut of the probe is no exact end


def test_a_hypot_end_crossing_an_exact_one_keeps_the_crossed_shape():
    """D-29 for hypot: to nearest, the float end of `hypot([3/19, nextafter(3/19, inf)], [4/19])` rounds to
    0.2631578947368421, below the exact low end 5/19, and the piece is the one between the two values, each end
    keeping its flag, as 2.1.0 gave it (D-137); it holds python's `math.hypot(nextafter(3/19, inf), 4/19)`"""
    a, b = (F(3, 19), math.nextafter(3 / 19, math.inf)), F(4, 19)
    nearest, outward = M(*a).hypot(M(b)), O(*a).hypot(O(b))
    assert _ends(nearest) == [((0.2631578947368421, float, True), (F(5, 19), F, True))]
    assert _ends(outward) == [((F(5, 19), F, True), (0.26315789473684215, float, False))]
    assert math.hypot(a[1], 4 / 19) in nearest
    assert not is_subset(nearest.cuts, _closure(outward.cuts))
    assert M(b).hypot(M(*a)) == nearest


@pytest.mark.parametrize('cls', [O, M])
def test_a_hypot_point_an_exact_corner_gives_stays_the_point(cls):
    """IV-69's hypot sibling (D31): `hypot(10**-400, 0)` is the exact point 10**-400. beside the float piece
    `[4.2e-257, 7.0]`, whose squares round outward down past 10**-800 in the probe, only one end of the squares'
    point read as exact, so 2.1.0 split it: `[0.0, 1/10**400]` to nearest, `[1/10**400, 5e-324)` outward"""
    tiny = F(1, 10 ** 400)
    b = cls.from_cuts(kernel.union(cls(0).cuts, cls(4.2e-257, 7.0).cuts))
    assert _ends(cls(tiny).hypot(b))[0] == ((tiny, F, True), (tiny, F, True))


# IV-83: TO NEAREST, THE OP AT CLOSED ENDS LIES IN THE OP OVER THE PIECES

def test_fma_reaches_an_exact_corner_beside_a_float_one():
    """a float corner a hair outside an exact one rounds inward past it: the exact one is the end then"""
    a, b, c = M(-3.1, F(-31, 10)), M(F(-9, 2), F(-23, 50)), M(F(1, 10))
    assert F(-3.1) < F(-31, 10)
    got = a.fma(b, c)
    assert _ends(got) == [((F(763, 500), F, True), (14.05, float, True))]
    assert M(F(-31, 10)).fma(M(F(-23, 50)), c) in got
    # the end is open in the exact result, but python's float answer at a closed corner is that very double
    half = F(1, 2) - F(1, 10 ** 20)
    assert _ends(_set((half, 0.5, False, True)).fma(1, 0)) == [((half, F, False), (0.5, float, True))]


def test_fma_with_a_zero_factor():
    """`{0} * b + c`: the exact 0 keeps c's exact ends; a float 0.0 does not; an infinite end of b times 0 is the 0"""
    # python's 0.2 * 0 - F(4, 5) is -0.8, a hair below -4/5
    assert _ends(M(0.2, 1).fma(M(0), M(F(-4, 5), 8))) == [((-0.8, float, True), (8, int, True))]
    beyond = _set((10.0, math.inf, True, False))
    assert _ends(beyond.fma(M(0, 5), M(5, 7.0)))[0][0] == (5, int, True)
    assert _ends(M(0).fma(M(1.5, 2), M(THIRD))) == [((THIRD, F, True),) * 2]
    assert _ends(M(0.0).fma(M(1, 2), M(THIRD))) == [((float(THIRD), float, True),) * 2]


def test_ends_past_the_doubles_and_below_them():
    """the corners that count are those with the end's own double, inf and the subnormals too: no tolerance"""
    top, big = 1.7976931348623157e308, 10 ** 309
    assert _ends(M(top, big).fma(M(1, 2.0), M(0))) == [((top, float, True), (math.inf, float, True))]
    assert M(big).fma(M(1), M(0)) in M(top, big).fma(M(1, 2.0), M(0))
    third = F(5e-324) / 3
    got = M(F(6, 5), 1.7).fma(M(third, 5e-323), M(0))  # both low corners round to 0.0 or are below it
    assert _ends(got) == [((third * F(6, 5), F, True), (8.4e-323, float, True))]
    least, a = 5e-324, F(5e-324) * F(4, 3)
    got = _set((a, 2 * least)).fma(M(1), M(0))  # 4/3 of the least double, which is its double
    assert _ends(got) == [((a, F, True), (2 * least, float, True))]
    assert _ends(M(a).fma(M(1.0, 2), M(0))) == [((least, float, True), (2 * a, F, True))]  # rounded a quarter down


def test_fma_counts_an_exact_zero_factor_and_types_an_end_by_its_own_number():
    assert _ends(M(-1.5, 1.5).fma(M(0), M(THIRD))) == [((THIRD, F, True),) * 2]  # x * 0 is 0 at an x inside, too
    # -2 * -1 is exactly 2, but the end is 2.0 * (1 + 1e-20), a float that rounds onto it (D-31)
    got = _ends(M(-2, 2.0).fma(M(-1, 1 + F(1, 10 ** 20)), M(0)))
    assert got[-1][1] == (2.0, float, True)


def test_mod_keeps_the_dividends_own_exact_end():
    """D-31: with quotient 0 the end is the dividend's own, the float in the divisor only says that it is"""
    a, b = M(F(34, 25), 1.7), M(F(5, 2), 3.0)
    assert _ends(a % b) == _ends(divmod(a, b)[1]) == [((F(34, 25), F, True), (1.7, float, True))]
    assert _ends(-a % -b) == [((-1.7, float, True), (F(-34, 25), F, True))]
    # -9/10 is above -0.9, so it is its own remainder and rounds to -0.9, the open end of the exact result
    assert _ends(M(F(-9, 10)) % M(-0.9)) == [((-0.9, float, True),) * 2]
    assert _ends(M(F(-9, 10), 7) % _set((-0.9, 0.0, True, False))) == [((-0.9, float, True), (0.0, float, True))]
    # with float divisors alone the end is python's float, and it counts beside an exact one where it lies further out
    assert _ends(M(F(1, 7)) % 2.0) == [((1 / 7, float, True),) * 2]
    assert F(1 / 7) < F(1, 7) and F(1 / 3) < THIRD
    assert _ends(M(F(1, 7), THIRD) % M(2, 3.0)) == [((1 / 7, float, True), (THIRD, F, True))]


def test_floordiv_past_the_integers_a_double_holds():
    """an exact quotient past 2**53 lies in the result where a float one rounds inward past it"""
    third = F(5e-324) / 3
    got = _quiet(lambda: M(0.1, 1) // M(0, third))  # 0.1 / third is inf as a float, 1 / third an int below it
    assert _ends(got) == [((1 / third, int, True), (math.inf, float, True))]
    n = 2 ** 60 + 1
    a = _set((float(2 ** 60), n))
    got = _quiet(lambda: a // 1)
    assert float(2 ** 60) in got and n in got
    a = _set((n, float(2 ** 61)), (F(n) + F(1, 3), F(n) + 5))
    assert n in _quiet(lambda: a // M(1, 1.0))


def test_floordiv_types_a_near_tie_by_the_exact_quotient():
    """D-134: -1/10 / 7/5 is the exact high end of the quotient; -0.1 / 7/5, a hair away, hid it from the probe"""
    assert _ends(M(-0.1, F(-1, 10)) // M(1, F(7, 5))) == [((-1, int, True),) * 2]
    assert _ends(M(F(11, 5), 2.2) // M(F(13, 5), F(29, 10))) == [((0, int, True),) * 2]


def test_hypot_reaches_an_exact_corner_beside_a_float_one():
    """2.9 is a hair below 29/10: both roots lie between the same two doubles, the exact one is enclosed by them"""
    a, b = M(F(-29, 10), 2.9), M(F(-8, 5))
    got = a.hypot(b)
    assert F(2.9) < F(29, 10)
    assert _ends(got) == [((F(8, 5), F, True), (3.3120990323358392, float, False))]
    assert M(F(-29, 10)).hypot(b) in got and M(2.9).hypot(b) in got
    # the exact -3 gives sqrt(10) open below its upper double, the float 3.0 that very double: the end is closed
    assert _ends(M(-3).hypot(M(1)))[0][1] == (3.1622776601683795, float, False)
    assert _ends(M(-3, 3.0).hypot(M(1))) == [((1, int, True), (3.1622776601683795, float, True))]


def test_sums_reach_an_exact_corner_beside_a_float_one():
    """IV-84: one float and one exact end a hair apart, each corner rounded by its own type"""
    assert F(1.2) < F(6, 5) and 2 + 1.2 == 3.2 > F(16, 5)
    got = M(2, 8.3) + M(1.2, F(6, 5))
    assert _ends(got) == [((F(16, 5), F, True), (9.5, float, True))]
    assert M(2) + F(6, 5) in got and M(2) + 1.2 in got
    assert _ends(np.add(M(2, 8.3), M(1.2, F(6, 5)))) == _ends(got)
    # and a float one beside an exact one: 7 - 1.4 is 5.6, below 28/5
    got = M(7, 7.8) - M(1.4, F(7, 5))
    assert _ends(got) == [((5.6, float, True), (6.4, float, True))] and M(7) - 1.4 in got
    # an open exact end and a closed float one that rounds onto the same double, beside another piece
    a = _set((F(1, 2) - _HAIR, 0.5, False, True), (3, 4))
    assert _ends(a + 0.5)[0] == ((1.0, float, True),) * 2


def test_expand_reaches_what_a_closed_end_alone_expands_to():
    """IV-84: `[e].expand(d)` lies in `A.expand(d)` for each closed end e, d an int, a Fraction or a float"""
    a = M(F(1, 10), 0.1)
    assert _ends(a.expand(F(1, 5))) == [((F(-1, 10), F, True), (F(3, 10), F, True))]
    # 1/10 - 10**-20 is open, 1/10 closed, and both give one double
    half_open = _set((F(1, 10) - _HAIR, F(1, 10), False, True))
    assert _ends(half_open.expand(0.5)) == [((-0.4, float, True), (0.6, float, True))]
    for a in (M(F(1, 10), 0.1), M(0.7, F(7, 10)), half_open, M(0.3, F(3, 10)) | 2):
        for distance in (0, 1, F(1, 5), F(1, 10 ** 400), 10 ** 400, 0.0, 0.2, 5e-324, 1e308):
            for lo, lo_closed, hi, hi_closed in pieces(a.cuts):
                for end, closed in ((lo, lo_closed), (hi, hi_closed)):
                    assert not closed or M(end).expand(distance) in a.expand(distance), (a, end, distance)


def test_an_open_corner_inside_a_box_does_not_move_an_exact_end():
    """IV-84: 5e-138 - 1/5 rounds to -0.2, below the exact start -1/5, but no pair of the operands has that value. as
    an fma, whose rule takes every corner (D-153), the start is -0.2"""
    a, b = _set((0, 5e-138, False, False)), _set((-math.inf, F(1, 5)))
    assert _ends(a - b) == [((F(-1, 5), F, False), (math.inf, float, True))]
    assert _ends((-b).fma(1, a))[0][0] == (-0.2, float, False)


def test_a_sum_end_that_rounds_to_an_exact_number_is_a_float():
    """D-31, D-153: 1 = 0 + 1 is the exact end of one box, inside the exact result, whose own end there is
    -0.5 + 3/2 + 10**-20, from a float: it rounds to 1.0"""
    got = _ends(_points(-0.5, 0) + _set((F(1, 2), 1), (F(5, 4), F(3, 2) + _HAIR)))
    assert got == [((0.0, float, True), (1.0, float, True)), ((F(5, 4), F, True), (F(3, 2) + _HAIR, F, True))]


def test_a_sum_end_is_closed_only_by_a_closed_corner():
    """IV-84: -1e23 + y rounds to -1e23 for every small y, which closed the open end -1e23 + 30"""
    small, large = _set((30, 1e22, False, False)), 1e23
    for high in (0, math.inf):
        assert _ends(M(-large, high) + small)[0][0] == (-large, float, False)
        assert _ends(M(-high, large) - small)[-1][1] == (large, float, False)
    assert _ends(_set((-math.inf, 0, False, False)).expand(2.0 ** 54))[0][1] == (2.0 ** 54, float, False)


def test_a_number_between_two_pieces_stays_out():
    """IV-84: where one exact piece ends and the next one starts at one number, both open, a corner there counts only
    for the piece its own box lies in. counted for both it filled the gap, or gave an end its neighbour's type"""
    a, b = _set((F(-8, 5), F(-3, 5), True, False), (0.0, 3.0)), _set((F(8, 5), F(11, 5), False, True))
    assert F(1.6) > F(8, 5)  # so 1.6 is in the piece above 8/5, and closed (D-175)
    apart = [((0, int, False), (F(8, 5), F, False)), ((1.6, float, True), (5.2, float, True))]
    for result in (a + b, b + a, a - -b, a.fma(1, b), (-a).fma(-1, b)):
        assert _ends(result) == apart, result
    result = _set((-13, 0, False, True)) + _set((-20, -15, True, False), (-2.0, F(9, 7)))
    assert _ends(result)[1][0] == (-15.0, float, False)
    result = _set((0, F(3, 2), True, False), (2.5, 3, False, True)).expand(F(1, 2))
    assert [ends[0][:2] for ends in _ends(result)] == [(F(-1, 2), F), (2.0, float)]
    assert result == _set((F(-1, 2), 2, True, False), (2.0, F(7, 2), False, True))
    split = _set((1, F(3, 2), True, False), (1.5, 2, False, True))  # a point beside it has no side of its own
    for result in (split + F(1, 10), F(1, 10) + split, split.fma(1, F(1, 10)), M(1).fma(split, F(1, 10))):
        assert _ends(result) == [((F(11, 10), F, True), (F(8, 5), F, False)),  # 1.6 is above 8/5 (D-175)
                                 ((1.6, float, True), (F(21, 10), F, True))]
    for result in (split.hypot(0), M(0).hypot(split)):
        assert [end[:2] for end in (_ends(result)[0][1], _ends(result)[1][0])] == [(F(3, 2), F), (1.5, float)]


@pytest.mark.parametrize('sign', [1, -1])
def test_a_product_or_square_between_two_pieces_stays_out(sign):
    """the same for a product, whose side depends on the factors' signs, and for the root of a sum of squares"""
    a, b = _set((1, F(6, 5), True, False), (1.5, F(5, 2), False, True)), _set((F(8, 5), 2, False, False))
    result = (sign * a).fma(sign * b, F(1, 3))  # 6/5 * 2 = 1.5 * 8/5
    assert F(2.7333333333333334) > F(41, 15)  # D-175
    assert _ends(result) == [((F(29, 15), F, False), (F(41, 15), F, False)),
                             ((2.7333333333333334, float, True), (F(16, 3), F, False))]
    zero = _set((-1, 0, True, False), (0.0, 2, False, True))  # a side beside a factor 0, and beside an infinite one
    for high in (2, math.inf):
        result = (sign * zero).fma(sign * _set((F(1, 2), high, False, False)), F(8, 5))
        assert [end[:2] for end in (_ends(result)[0][1], _ends(result)[1][0])] == [(F(8, 5), F), (1.6, float)]
    a, b = _set((1, F(7, 5), True, False), (4.0, 6, False, True)), _set((3, F(24, 5), False, False))
    ends = _ends((sign * a).hypot(sign * b))  # (7/5)**2 + (24/5)**2 = 4.0**2 + 3**2
    assert [ends[0][1], ends[1][0]] == [(5, int, False), (5.0, float, False)]


def test_mod_and_floordiv_between_two_pieces():
    """`%` and `//` ask closed corners only, so none is a number left out; `%` keeps one exact value exact (IV-69)"""
    a = _set((1, F(6, 5), True, False), (6.0, 7, False, True))
    remainders = _set((1, F(6, 5), True, False), (F(6, 5), F(11, 5), False, True))
    assert a % F(24, 5) == divmod(a, F(24, 5))[1] == remainders
    assert a // F(24, 5) == divmod(a, F(24, 5))[0] == _points(0, 1)


def test_the_short_way_of_a_sum_knows_its_limits():
    """the bounds of `_ends_apart`: a piece under two of its float ulps wide, and exact sums past the doubles"""
    ulp = F(1, 2 ** 52)
    narrow = _set((float(1 + 6 * ulp), 1 + F(77, 10) * ulp))  # 3 + its float start is a tie and rounds past 3 + its end
    assert _ends(_set((3, F(301, 100))) + narrow)[0][0] == (4 + F(77, 10) * ulp, F, True)
    huge = _points(1, 2 ** 1023) + _points(0.5, 2 ** 1023)
    assert _ends(huge)[0][0] == (1.5, float, True) and _ends(huge)[-1][1] == (2 ** 1024, int, True)


def test_a_sum_with_a_box_without_a_value():
    """-inf + inf has none, and the other boxes keep theirs"""
    with pytest.warns(IndeterminateResultWarning):
        result = _points(-math.inf, F(1, 2)) + _points(0.25, math.inf)
    assert result == _points(-math.inf, 0.75, math.inf)


def test_cancel_minus_keeps_an_exact_end_beside_another_piece():
    """the exact end of the second piece is an ulp above the first piece's float end: a probe rounded outward ran the
    two together and the exact end was rounded"""
    assert F(0.3) < F(3, 10)
    a, tiny = _set((-8, 0.3), (F(3, 10), 2.1)), F(-1, 10 ** 17)  # 0.3 - tiny, rounded up, is past 3/10 - tiny
    wanted = [((-8 - tiny, F, True), (0.3, float, True)), ((F(3, 10) - tiny, F, True), (2.1, float, True))]
    assert _ends(a.cancel_minus(M(tiny))) == wanted
    assert _ends(a.cancel_plus(M(-tiny))) == wanted


def _to_nearest(q):
    """the double nearest to the rational q, by its own arithmetic: `float` of a Fraction, inf past the doubles"""
    try:
        return float(q)
    except OverflowError:
        return math.inf if q > 0 else -math.inf


def _root_below(q):
    """the largest double whose square is at most the rational q >= 0, by integers alone"""
    if q == 0:
        return 0.0
    shift = max(0, 1100 - (q.numerator.bit_length() - q.denominator.bit_length()) // 2)
    root = F(math.isqrt((q.numerator << 2 * shift) // q.denominator), 1 << shift)
    low = min(_to_nearest(root), 1.7976931348623157e308)
    while F(low) ** 2 > q:
        low = math.nextafter(low, 0.0)
    while (up := math.nextafter(low, math.inf)) != math.inf and F(up) ** 2 <= q:
        low = up
    return low


def _root_candidate(q, closed, from_float, start):
    """the root of one corner by its own rule: exact if rational and exact operands gave it, the open enclosing double
    if irrational, and the nearest double for a float"""
    q = F(q)
    root = F(math.isqrt(q.numerator), math.isqrt(q.denominator))
    rational = root ** 2 == q
    if not from_float:
        if rational:
            return root, closed
        low = _root_below(q)
        return (low if start else math.nextafter(low, math.inf)), False
    if rational:
        return _to_nearest(root), closed
    low = _root_below(q)
    up = math.nextafter(low, math.inf)
    if up == math.inf:  # the next double would be 2**1024
        return (low if q < F(2 ** 1024 - 2 ** 970) ** 2 else up), closed
    return (low if q < ((F(low) + F(up)) / 2) ** 2 else up), closed  # an irrational root is no midpoint


def _corner_value(q, closed, from_float, start):
    return (_to_nearest(q) if from_float else q), closed


def _finite_ends(cuts):
    return [(F(v), closed, isinstance(v, float)) for lo, lo_closed, hi, hi_closed in pieces(cuts)
            for v, closed in ((lo, lo_closed), (hi, hi_closed)) if not _inf(v)]


def _boxes_with_corners(*operands):
    """each box of one piece per operand, as cuts, with its corners: `(exact ends, closed, a float among them)`"""
    for box in itertools.product(*(kernel.pairs(x) for x in operands)):
        ends = [[(v if _inf(v) else F(v), closed, isinstance(v, float) and not _inf(v))
                 for v, closed in ((lo, lo_closed), (hi, hi_closed))]
                for (lo, lo_closed, hi, hi_closed), in map(pieces, box)]
        yield box, [tuple(zip(*corner)) for corner in itertools.product(*ends)]


def _exact_image(fn, box):
    return _quiet(fn, *(exact_cuts(kernel.normalize([p])) for p in box))


def _fma_corners(a, b, c):
    """`(value, closed, from a float, the exact image of its box)`"""
    out = []
    exact_product = ops.mul(exact_cuts(a), exact_cuts(b))
    zero = []
    if exact_product and exact_product[0].value == exact_product[-1].value == 0:
        zero = _finite_ends(ops.mul(a, b))  # {0} times a set: the type `*` gives
    for box, corners in _boxes_with_corners(a, b, c):
        image = _exact_image(ops.fma, box)
        point_at_infinity = [_inf(p[0].value) and p[0].value == p[1].value for p in box]
        for (x, y, z), (xc, yc, zc), (xf, yf, zf) in corners:
            if _inf(z) or (_inf(x) and y != 0) or (_inf(y) and x != 0):
                continue
            if (_inf(x) and point_at_infinity[0]) or (_inf(y) and point_at_infinity[1]):
                continue  # {inf} alone times values near 0 is inf all the way: no limit 0
            product = 0 if x == 0 or y == 0 else x * y  # 0 times an infinite end is the limit 0
            out.append((product + z, zc and ((xc and yc) or (x == 0 and xc) or (y == 0 and yc)), xf or yf or zf, image))
            out += [(p + z, pc and zc, pf or zf, image) for p, pc, pf in zero]
    return out


def _sum_corners(a, b):
    """of each box its start (lo + lo) and end (hi + hi), and the two others where they are closed (IV-84), each with
    the exact image of its box"""
    out = []
    for p, q in itertools.product(kernel.pairs(a), kernel.pairs(b)):
        image = _exact_image(ops.add, (p, q))
        (p,), (q,) = pieces(p), pieces(q)
        for i, j in itertools.product((0, 2), (0, 2)):
            x, y, closed = p[i], q[j], p[i + 1] and q[j + 1]
            if not (_inf(x) or _inf(y)) and (closed or i == j or p[0] == p[2] or q[0] == q[2]):
                out.append((F(x) + F(y), closed, isinstance(x, float) or isinstance(y, float), image))
    return out


def _expand(a, around):
    """`expand` as an op of cut tuples: `around` is `[-distance, distance]`"""
    return M.from_cuts(a).expand(around[-1].value).cuts


def _as_distance(cuts):
    """`[-d, d]` for the largest finite end of the cuts in size, 1/5 without one"""
    distance = max((abs(cut.value) for cut in cuts if not _inf(cut.value)), default=F(1, 5))
    return kernel.normalize([kernel.piece(-distance, distance)])


CLOSED_END_OPS = {**ORACLE_OPS, 'cancel_plus': (2, ops.cancel_plus), 'expand': (2, _expand)}


def _squares_sum(a, b):
    return ops.add(ops.power(a, 2), ops.power(b, 2))


def _hypot_corners(a, b):
    """the sums of squares, each with the exact image of its box"""
    def squares(x):
        out = [(v * v, closed, from_float and not (v == 0 and closed)) for v, closed, from_float in _finite_ends(x)]
        return out + [(F(0), True, False) for lo, _, hi, _ in pieces(x) if lo < 0 < hi]
    return [(x + y, xc and yc, xf or yf, _exact_image(_squares_sum, (p, q)))
            for p, q in itertools.product(kernel.pairs(a), kernel.pairs(b))
            for x, xc, xf in squares(p) for y, yc, yf in squares(q)]


def _outermost(v, closed, start, corners, rule):
    """the wanted end at the end v of an exact piece: the outermost candidate, closed if one of them is, and an exact
    number only if it is v itself (or no float is there)"""
    candidates = [(v, closed, 0)] if _inf(v) else []
    for q, q_closed, from_float in corners:
        same = q == v and not from_float
        value, value_closed = rule(q, closed if same else q_closed, from_float, start)
        candidates.append((value, value_closed, 1 if isinstance(value, float) else 0 if same else 2))
    best = (min if start else max)(value for value, _, _ in candidates)
    ties = [candidate for candidate in candidates if candidate[0] == best]
    return min(ties, key=lambda candidate: candidate[2])[0], any(tie[1] for tie in ties)


def _closed_where_held(cuts, holds):
    """D-175: each open float end closed where `holds` its double"""
    return kernel.normalize(
        kernel.piece(lo, hi, *(flag or is_float(v) and holds(v) for v, flag in ((lo, lo_closed), (hi, hi_closed))))
        for lo, lo_closed, hi, hi_closed in pieces(cuts))


def _wanted(exact, corners, rule):
    """`exact`, each piece's ends decided by all the corners of the boxes that lie in it, with no notion of `near`"""
    out = []
    for piece in kernel.pairs(exact):
        (lo, lo_closed, hi, hi_closed), = pieces(piece)
        inside = [corner[:3] for corner in corners if is_subset(corner[3], piece)]
        point = [rule(*corner, True)[0] for corner in inside if not corner[2]] if lo == hi else []
        if point and not isinstance(point[0], float):
            out.append(kernel.piece(point[0], point[0]))
            continue
        low, low_closed = _outermost(lo, lo_closed, True, inside, rule)
        high, high_closed = _outermost(hi, hi_closed, False, inside, rule)
        squeezed = low == high
        out.append(kernel.piece(low, high, low_closed or squeezed, high_closed or squeezed))
    return kernel.normalize(out)


@st.composite
def _close_operands(draw, arity):
    """operands whose ends repeat, mirror and nearly repeat each other: floats beside the exact number they stand for,
    or a hair from it, at ordinary, subnormal and huge sizes"""
    base = draw(st.sampled_from([
        st.one_of(st.integers(-40, 40).map(lambda n: n / 10), st.fractions(-5, 5, max_denominator=10),
                  st.integers(-5, 5)),
        st.one_of(st.integers(-6, 6).map(lambda n: n * 5e-324), st.sampled_from([0.5, 1.0, 1, 3, F(1, 7)]),
                  st.integers(-30, 30).map(lambda n: F(n, 7) * F(5e-324))),
        st.one_of(st.floats(-1.7e308, 1.7e308), st.integers(-9, 9).map(lambda n: n * 10 ** 308), st.integers(-3, 3))]))
    pool = draw(st.lists(base, min_size=1, max_size=3))

    def near(v):
        exact = F(v)
        return [v, -v, exact, _to_nearest(exact), exact * (1 + _HAIR), exact * (1 - _HAIR), -exact * (1 + _HAIR)]
    values = st.one_of(st.sampled_from([w for v in pool for w in near(v)]), base, infinities)
    return tuple(draw(cut_tuples(values=values, max_pieces=2)) for _ in range(arity))


@st.composite
def _operands_leaving_out_a_number(draw, arity):
    """`{(.., b), (c, ..)}` and `(e, f)`, b + f == c + e: one piece's sum ends where the other's starts, both open"""
    b, c, f = sorted(draw(st.lists(st.integers(-30, 30), min_size=3, max_size=3)))
    b, c, f = F(b, 10), F(c, 10), F(f, 10)
    c, f = [draw(st.sampled_from([v, F(_to_nearest(v))])) for v in (c, f)]
    e = b + f - c
    far = st.sampled_from([1, F(1, 3), 0.1, 2.5, math.inf])

    def typed(v):  # as a float where that is the same number
        return _to_nearest(v) if F(_to_nearest(v)) == v and draw(st.booleans()) else v

    def out(v, by):
        return by if _inf(by) else _to_nearest(F(v) + F(by)) if isinstance(by, float) else v + by
    split = [kernel.piece(-out(-b, draw(far)), typed(b), draw(st.booleans()), False),
             kernel.piece(typed(c), out(c, draw(far)), False, draw(st.booleans()))]
    between = [kernel.piece(typed(e), typed(f), False, False)] if e < f else [kernel.piece(typed(f), typed(f))]
    a, b = kernel.normalize(split), kernel.normalize(between)
    if draw(st.booleans()):
        a, b = b, a
    if arity == 2:
        return a, b
    one = draw(st.sampled_from([1, 1.0, -1, F(1, 2)]))
    return a, kernel.normalize([kernel.piece(one, one)]), _quiet(ops.mul, b, kernel.normalize([kernel.piece(one, one)]))


def _typed(cuts):
    return [(isinstance(cut.value, float), cut.value, cut.side) for cut in cuts]


@pytest.mark.parametrize('fn', [ops.add, ops.sub])
@settings(max_examples=300, deadline=None)
@given(operands=_close_operands(2))
def test_the_short_way_of_a_sum_gives_what_all_the_corners_give(fn, operands):
    """IV-84: `_ends_apart` and `_boxes_apart` only say where the other corners need not be asked"""
    if not (all(operands) and ops.mixed(*operands)):
        return
    result = _quiet(fn, *operands)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ops, '_ends_apart', lambda pieces: False)
        assert _typed(result) == _typed(_quiet(fn, *operands))


@pytest.mark.parametrize('name', ['fma', 'hypot', 'add', 'sub', 'expand'])
@settings(max_examples=300, deadline=None)
@given(data=st.data())
def test_each_end_to_nearest_is_the_outermost_corner(name, data):
    """IV-83: value, type and flag of every end, against each corner rounded by its own rule, none left out as far"""
    arity = CLOSED_END_OPS[name][0]
    operands = data.draw(st.one_of(_close_operands(arity), _operands_leaving_out_a_number(arity)))
    if name == 'expand':
        operands = operands[0], _as_distance(operands[1])
    if not ops.mixed(*operands):
        return
    if name in ('add', 'sub', 'expand'):  # of the open corners only a box's own two count
        a, b = operands if name != 'sub' else (operands[0], _quiet(ops.neg, operands[1]))
        exact = _quiet(ops.add, exact_cuts(a), exact_cuts(b))
        wanted = _wanted(exact, _sum_corners(a, b), _corner_value)
        wanted = _closed_where_held(wanted, lambda d: kernel.contains_point(exact, d))
    elif name == 'fma':
        exact = _quiet(ops.fma, *(exact_cuts(x) for x in operands))
        wanted = _wanted(exact, _quiet(_fma_corners, *operands), _corner_value)
        wanted = _closed_where_held(wanted, lambda d: kernel.contains_point(exact, d))
    else:
        exact = _quiet(_squares_sum, *(exact_cuts(x) for x in operands))
        wanted = _wanted(exact, _hypot_corners(*operands), _root_candidate)
        wanted = _closed_where_held(wanted, lambda d: d >= 0 and kernel.contains_point(exact, F(d) ** 2))
    result = _quiet(CLOSED_END_OPS[name][1], *operands)
    assert _typed(result) == _typed(wanted), (name, [list(pieces(x)) for x in operands])
    assert len(list(pieces(result))) <= len(list(pieces(exact)))


def test_a_point_at_infinity_times_a_piece_open_at_zero_has_no_finite_end():
    """what the x10 fuzz drew against the corners above, whose limit 0 it is not (IV-97)"""
    operands = [_set(x).cuts for x in ((0, 0.1, False, False), (-math.inf, -math.inf, True, True), (-0.1, 0.1, False, False))]
    exact = _quiet(ops.fma, *(exact_cuts(x) for x in operands))
    wanted = _wanted(exact, _quiet(_fma_corners, *operands), _corner_value)
    assert _typed(_quiet(ops.fma, *operands)) == _typed(wanted) == _typed(_set((-math.inf, -math.inf, True, True)).cuts)


def test_an_infinity_beside_a_factor_gives_fma_no_exact_corner():
    """`{inf}` times a 0 is no exact 0 to type an end by: the float product beside it rounds, as `x * y + z` does (IV-97)"""
    p = M.parse
    for x, y, z, wanted in [('[1.0] | [inf]', '[0]', '[1/10]', '[0.1]'), ('[0]', '[1.0] | [-inf]', '[1/10]', '[0.1]'),
                            ('[0, 2]', '[-inf] | [0.0]', '[-1, 1/3]', '[-inf] | [-1.0, 0.3333333333333333]')]:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            assert _typed(p(x).fma(p(y), p(z)).cuts) == _typed(p(wanted).cuts), (x, y, z)


def _is_its_own_remainder(x, y, divisor):
    """IV-69: an exact x that `% y` leaves as it is stays exact below a piece of the divisor that runs to infinity"""
    return not isinstance(x, float) and y != 0 and F(x) % F(y) == x and any(
        kernel.contains_point(p, y) and (_inf(p[0].value) or _inf(p[1].value))
        for p in kernel.pairs(_quiet(kernel.restrict, divisor, modulo._NONZERO)))


def _assert_the_wide_gaps_are_kept(result, exact, why):
    """a gap of the exact result that no rounding of its two ends can close is one of the result: a piece's end is at
    most its exact end or that rounded. narrower ones hang on the ends' types, as `_wanted` has them"""
    def both(v):
        return [v] if _inf(v) else [F(v), _to_nearest(F(v))]

    for (_, _, end, _), (start, _, _, _) in itertools.pairwise(pieces(exact)):
        below, above = max(both(end)), min(both(start))
        if below < above:
            between = _set((below, above, False, False)).cuts
            assert not is_subset(between, result), why


@pytest.mark.parametrize('name', sorted(CLOSED_END_OPS))
@settings(max_examples=300, deadline=None)
@given(data=st.data())
def test_the_op_at_closed_ends_lies_in_the_op_over_the_pieces(name, data):
    """IV-83, IV-84: and no gap the exact result lacks. a point of the exact result that an exact operand gives stays
    that one number (D-31, D-150), so python's double of it is no member. `cancel_*` solve `x + b = a`: no value
    at ends, so there an end two exact ends give is exact, and every other one is the exact end rounded"""
    arity, fn = CLOSED_END_OPS[name]
    operands = data.draw(st.one_of(_close_operands(arity), _operands_leaving_out_a_number(arity)))
    if name == 'expand':
        operands = operands[0], _as_distance(operands[1])
    if not ops.mixed(*operands):
        return
    result, exact = _quiet(fn, *operands), _quiet(fn, *(exact_cuts(x) for x in operands))
    why = (name, [list(pieces(x)) for x in operands], list(pieces(result)), list(pieces(exact)))
    if name != 'floordiv':  # past 2**53 two of its integers can be one double
        assert len(list(pieces(result))) <= _pieces_of_the_exact_result(name, operands, exact), why
    _assert_the_wide_gaps_are_kept(result, exact, why)
    if name.startswith('cancel'):
        a, b = operands if name == 'cancel_minus' else (operands[0], _quiet(ops.neg, operands[1]))
        allowed = set()
        for side in (0, 1):  # a start is a start less a start, an end an end less an end
            given_exact = {F(x.value) - F(y.value) for x in a[side::2] for y in b[side::2]
                           if not (isinstance(x.value, float) or isinstance(y.value, float))}
            allowed |= {(False, cut.value) if cut.value in given_exact else (True, _to_nearest(cut.value))
                        for cut in exact[side::2]}
        assert {(isinstance(cut.value, float), cut.value) for cut in result} <= allowed, why
        return
    points = [kernel.normalize([p]) for p, (lo, _, hi, _) in zip(kernel.pairs(exact), pieces(exact)) if lo == hi]
    for ends in itertools.product(*([v for lo, lo_closed, hi, hi_closed in pieces(x)
                                     for v, closed in ((lo, lo_closed), (hi, hi_closed)) if closed and not _inf(v)]
                                    for x in operands)):
        single = [kernel.normalize([kernel.piece(v, v)]) for v in ends]
        image = _quiet(ops.add if name == 'expand' else fn, *single)
        if name == 'mod' and _is_its_own_remainder(*ends, operands[1]):
            image = single[0]
        if not is_subset(image, result):
            assert _quiet(ops.add if name == 'expand' else fn, *(exact_cuts(x) for x in single)) in points, (
                why, ends, image)


def test_a_point_product_plus_a_split_addend_keeps_the_gap():
    """the side of a corner of fma is the addend's where the product is one number (IV-84)"""
    got = M(F(2, 5)).fma(M(F(1, 2)), M.parse('[-1.0, 0) | (0.0, 1.0)'))
    assert F(0.2) > F(1, 5) and F(1.2) < F(6, 5)  # both doubles are in the exact set (D-175)
    assert repr(got) == repr(M.parse('[-0.8, 1/5) | [0.2, 1.2]'))
