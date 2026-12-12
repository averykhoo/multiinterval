"""
a crossed piece has one shape, whichever operation makes it (IV-64, D-133 question Q9; q20.md)

to nearest, a float end can round onto a double a hair past the exact end beside it. the piece is then
the one between the two values: the float end closed at the nearest double, the exact end exact and keeping
its own open/closed flag. two producers make it, the applicator (`*`) and the functions (`rootn`); each has
its own pin (`test_rootn_ends_crossed_by_rounding`, the 'ends cross' example of
`test_nearest_class_rounds_the_exact_result_to_nearest`), and the applicator's flags had none. this puts the
two side by side, so neither can drift from the other.
"""
from fractions import Fraction

import pytest

from multiinterval import MultiInterval as MI

TINY = Fraction(1, 10 ** 30)


def _shape(result):
    """(float end, float end closed, exact end, exact end closed) of a one-piece result with one float end"""
    assert len(list(result.pieces)) == 1, result
    lo, hi, lo_closed, hi_closed = result.inf, result.sup, result.inf_closed, result.sup_closed
    if isinstance(lo, float):
        assert not isinstance(hi, float), result
        return lo, lo_closed, hi, hi_closed
    assert isinstance(hi, float), result
    return hi, hi_closed, lo, lo_closed


@pytest.mark.parametrize('exact_closed', [False, True])
def test_the_applicator_and_rootn_cross_the_same_way(exact_closed):
    # `*`: exact low end 1 - 10**-30 (the flag under test) and float high end 1.0, times 1/3: the float end gives
    # the double nearest 1/3, which is past the exact end 333...3/10**30, so the ends cross
    times = MI(1 - TINY, 1.0, start_closed=exact_closed) * Fraction(1, 3)
    # rootn: exact low end 10**-30 and float high end 1.0000000000000003e-30, fifth root: the exact end is
    # 1/10**6, the float end rounds onto 1e-06, below it
    root = MI(TINY, 1.0000000000000003e-30, start_closed=exact_closed).rootn(5)

    f_times, f_times_closed, e_times, e_times_closed = _shape(times)
    f_root, f_root_closed, e_root, e_root_closed = _shape(root)

    assert (f_times, e_times) == (0.3333333333333333, Fraction(1 - TINY) / 3)
    assert (f_root, e_root) == (1e-06, Fraction(1, 10 ** 6))
    # unreversed, the float end would be the high one, below the exact low end: the pieces cross, and are put in order
    assert f_times < e_times and f_root < e_root
    # one shape: the float end closed, the exact end keeping the operand's flag
    assert (f_times_closed, e_times_closed) == (True, exact_closed)
    assert (f_root_closed, e_root_closed) == (True, exact_closed)
