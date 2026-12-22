"""
IV-62: fma, `%`, `//`, hypot and cancel_minus decide each result end from the operand ends that produce it,
as `+ - * /` do (D29, D31): with operands that mix floats and exact numbers, an end only exact operand ends
give stays exact, and every other end is rounded as before. with no float the result is the exact set,
and with every finite end a float it is the exact result rounded once, both unchanged

* examples, one or more per op, in both classes: type, value and flag of each end
* the oracle on mixed operands: each op applied to the operands read exactly (each float as the Fraction it
  denotes). an exact-typed end of the result is one of the exact result's own cuts; a float end is the exact
  end rounded (outward: down at a start, up at an end, open where it moved; to nearest: the nearest double).
  outward, the exact result is inside the result (containment), and the result is inside what the op gave
  before IV-62 (`float_cuts` of the exact result: tighten only)
* all-float and all-exact operands give what they gave before, types included
* `+ - * /` run under the same oracle since IV-72: with a mix, a gap to nearest only where the exact result has one;
  `**`, `expand` and the even functions (IV-75) have their own tests of that
"""
import math
import warnings
from fractions import Fraction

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
                                                  ((1.0, float, False), (2.0, float, False))]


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


def test_all_float_arithmetic_keeps_its_gap():
    """D-134: all-float results stay bit for bit, a gap the exact result lacks included (whether they may change is the
    owner's call, IV-72): 0.1 + 0.4 is a hair above the double it rounds to"""
    total = 0.1 + 0.4
    assert F(0.1) + F(0.4) > F(total)
    got = _set((0.0, 0.1, False, False)) + _points(0.4, total)
    assert _ends(got) == [((0.4, float, False), (total, float, False)), ((total, float, False), (0.1 + total, float, False))]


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
    # all-float results keep theirs (D-134)
    a = _set((-1.1, -1.0, False, False), (1.0, math.nextafter(1.1, 0.0), False, False), (1.1, 2.0, False, False))
    assert _ends(a ** 2) == [((1.0, float, False), (1.2100000000000002, float, False)),
                             ((1.2100000000000002, float, False), (4.0, float, False))]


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
    assert len(f(F(v))) == len(f(F(v) + _HAIR)) == 2  # a gap the exact result has stays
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
    assert _ends(a ** _points(F(1, 2), 1)) == [
        ((1.4142135623730951, float, False), (2.0, float, False)),  # sqrt(4.0) and 2.0 ** 1, both missing: a real gap
        ((2.0, float, False), (4.47213595499958, float, False)), ((16.0, float, False), (20.0, float, False))]
    assert _ends(a ** _points(F(-1, 2), -1)) == [
        ((0.05, float, False), (0.0625, float, False)), ((0.22360679774997896, float, False), (0.5, float, False)),
        ((0.5, float, False), (0.7071067811865476, float, False))]
    # 2 ** (2 - 10**-20) is irrational: it is not compared, and the false gap at 4.0 stays
    got = _set((2.0, 4.0, False, False)) ** _points(1, 2 - _HAIR)
    assert _ends(got) == [((2.0, float, False), (4.0, float, False)), ((4.0, float, False), (16.0, float, False))]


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
    assert _ends(a % b)[0] == ((0.0, float, True), (0.5, float, False))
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
            else:
                assert cut.value in {v for v, _ in exact_cuts_set}, why
    if outward or name not in ('mod', *ARITHMETIC) or ops.mixed(*operands):
        # a gap only where the exact result has one: each exact piece is rounded to one piece, and some merge. all-float
        # `% + - * /` to nearest round each box's piece before the union and can leave out a point (kept as is, D-134)
        assert len(list(pieces(result))) <= len(list(pieces(exact))), why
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
    if ops.mixed(a):
        assert len(list(pieces(result))) <= len(list(pieces(exact))), (a, n, result, exact)


@pytest.mark.parametrize('name', sorted(OPS))
@pytest.mark.parametrize('outward', [True, False])
@settings(max_examples=60, deadline=None)
@given(data=st.data())
def test_all_float_and_all_exact_operands_are_unchanged(name, outward, data):
    """every finite end a float: the exact result rounded once (the 1788 layer's case); none: the exact result"""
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
