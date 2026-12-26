"""
the ends of a piece with one extremum inside (sin, cos) and of a monotone segment of sec, csc, cot are ordered by
their rounded values (`functions._Function.lower_end`, `segment`), not by `elementary.compare` (IV-46, 2026-12-08)

`compare` runs two enclosures until the values separate, which for two values 2^-K apart is K bits: cos over
[-1/3, 1/3 + 2^-64000] timed out at 60 s. rounding is monotone, so the order of the rounded doubles is the
order of the values; where the doubles are equal the closed end wins (IV-93), so `compare` is not needed at all

* the new ends equal the old ones (a test-local copy of the old rule over `elementary.compare`) on drawn
  exact and float ends, both outward and to nearest, but that two float ends to nearest whose values tie give the
  closed one (IV-93)
* `compare` is not called (a spy)
* to nearest, all of floats: the image holds the value at each closed end (IV-93)
* a float end beside an exact one: the outer of the two ends' own results, without `compare` (IV-81)
* the tie rule: sin over [0, a rational just below pi] keeps the exact end 0, closed
* where two ends give one value, which end comes first decides nothing: cos over [-x, x] with x a float at one end
  and exact at the other, and an exact end beside a rounded one of the same number, both open (IV-79)
* cos over [-1/3, 1/3 + 2^-64000] returns within 20 s, in a subprocess (a hang is red, not a stall)
"""
import math
import subprocess
import sys
import time
import warnings
from fractions import Fraction
from pathlib import Path

import gmpy2
import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval as M
from multiinterval import OutwardMultiInterval
from multiinterval import elementary
from multiinterval import functions
from multiinterval import rounding
from multiinterval.rounding import DOWN
from multiinterval.rounding import UP

ROOT = Path(__file__).resolve().parent.parent

EXACT = st.builds(Fraction, st.integers(-400, 400), st.integers(1, 40))
FLOAT = st.floats(-4, 4, allow_nan=False, allow_infinity=False, width=32).map(float)
INT = st.integers(-4, 4)
TINY = st.integers(1, 5).flatmap(lambda k: st.sampled_from([Fraction(k, 10 ** 30), k * 1e-30, Fraction(k, 10 ** 30) + Fraction(1, 2 ** 200)]))
END = st.tuples(st.one_of(EXACT, FLOAT, INT, TINY), st.booleans())


def old_lower_end(f, ends, sign=1):
    """the rule before IV-46: `compare` decides, then the caller rounds the one end"""
    (a, a_closed), (b, b_closed) = ends
    if f.name == 'cos' and a == -b:
        return a, a_closed or b_closed
    return (a, a_closed) if elementary.compare(f.name, a, b) * sign < 0 else (b, b_closed)


def old_segment_ends(f, left_x, right_x):
    low_end = old_lower_end(f, [left_x, right_x])
    high_end = right_x if low_end[0] == left_x[0] else left_x
    return f.between(low_end, high_end)


def distinct(a, b):
    return a[0] != b[0]


@pytest.mark.parametrize('name', ['sin', 'cos'])
@pytest.mark.parametrize('outward', [False, True])
@given(a=END, b=END)
@example(a=(0.0, True), b=(1e-30, False))
@settings(max_examples=300, deadline=None)
def test_lower_end_equals_the_old_rule(name, outward, a, b):
    if not distinct(a, b) and name != 'cos':
        return
    if a[0] == b[0]:
        return
    f = functions._Function(name, outward, None)
    if f._rounds_directed(a[0]) != f._rounds_directed(b[0]):
        return  # the old rule took one end, now it is the outer of the two (IV-81): the tests of that at the end
    ends = [a, b]
    for want in (UP, DOWN):
        if want == DOWN and name == 'cos' and (0.0, True) in ends and f.end(*a, DOWN)[0] == f.end(*b, DOWN)[0] == 1:
            return  # the exact 1 of a closed 0.0 (IV-97) and a cos that rounds to 1: DOWN is never asked with an end at 0
        old = f.end(*old_lower_end(f, ends, -want), want)
        one, other = f.end(*a, want), f.end(*b, want)
        if not f._rounds_directed(a[0]) and one[0] == other[0] and one[1] != other[1]:
            old = old[0], True  # two ends to nearest, tied: the closed one's value is in the result (IV-93)
        assert f.lower_end(ends, want) == old


@pytest.mark.parametrize('name', ['cos', 'sec'])
@pytest.mark.parametrize('cls', [M, OutwardMultiInterval])
@given(b=FLOAT | st.integers(1, 5).map(lambda k: k * 1e-30), closed=st.booleans())
@example(b=1e-30, closed=False)
@settings(max_examples=100, deadline=None)
def test_a_closed_float_zero_gives_what_the_exact_zero_gives(name, cls, b, closed):
    """the value and its type at every end: the exact 1 at the closed end 0, and nothing else moves (IV-97)"""
    if b == 0:
        return

    def image(zero):
        ends = ((zero, b, True, closed),) if b > 0 else ((b, zero, closed, True),)
        return [(type(cut.value), cut) for cut in getattr(cls.from_pieces(ends), name)().cuts]

    assert image(0.0) == image(0)


@pytest.mark.parametrize('name', ['sec', 'csc', 'cot'])
@pytest.mark.parametrize('outward', [False, True])
@given(a=END, b=END)
@settings(max_examples=300, deadline=None)
def test_segment_equals_the_old_rule(name, outward, a, b):
    if a[0] == b[0] or a[0] == 0 or b[0] == 0 or (name == 'sec' and a[0] == -b[0]):
        return  # equal ends are a point; 0 is the pole of csc and cot; a sec segment is monotone, so never holds +-x
    f = functions._Function(name, outward, None)
    with rounding.unclosed():  # the old rule's values and flags, before an end is closed (D-175)
        assert f.segment(None, a, None, b) == old_segment_ends(f, a, b)


EXACT_ENDS = [(Fraction(1, 3), True), (Fraction(5, 2), False), (Fraction(-7, 5), True), (Fraction(1, 7), False),
              (Fraction(-1, 3), True), (Fraction(1, 3) + Fraction(1, 2 ** 300), False), (0, True), (2, False)]


@pytest.fixture
def spy(monkeypatch):
    calls = []
    real = elementary.compare

    def counted(name, x, y, op=None):
        calls.append((name, x, y))
        return real(name, x, y, op)

    monkeypatch.setattr(elementary, 'compare', counted)
    return calls


@pytest.mark.parametrize('name', ['sin', 'cos', 'sec', 'csc', 'cot'])
def test_compare_is_not_called_on_exact_ends(spy, name):
    f = functions._Function(name, False, None)
    for a in EXACT_ENDS:
        for b in EXACT_ENDS:
            if a[0] == b[0] or (name in ('csc', 'cot') and 0 in (a[0], b[0])) or (name == 'sec' and a[0] == -b[0]):
                continue
            f.lower_end([a, b], DOWN)
            f.lower_end([a, b], UP)
            f.segment(None, a, None, b)
    assert spy == []


@pytest.mark.parametrize('flip', [False, True])
def test_two_float_ends_to_nearest_whose_values_tie_give_the_closed_one(spy, flip):
    f = functions._Function('sin', False, None)
    ends = [(1.5, True), (1.5000000000000002, False)]
    assert f.end(*ends[0], DOWN)[0] == f.end(*ends[1], DOWN)[0]
    assert f.lower_end(ends[::-1] if flip else ends, DOWN) == (0.9974949866040544, True)
    assert spy == []


def test_the_tie_of_a_float_zero_and_an_exact_end_is_decided_without_compare(spy):
    """outward, sin of 0.0 and of a rational 1100 bits below pi both round DOWN to 0.0: the closed one is the end"""
    pi = Fraction(elementary._pi(1200)[0], 2 ** 1200)
    b = Fraction(round((pi - Fraction(1, 2 ** 1100)) * 2 ** 1200), 2 ** 1200)
    f = functions._Function('sin', True, None)
    assert f.lower_end([(0.0, True), (b, False)], DOWN) == (0.0, True)
    assert f.lower_end([(b, False), (0.0, True)], DOWN) == (0.0, True)
    assert spy == []


def test_an_exact_end_beside_a_rounded_one_is_decided_without_compare(spy):
    """sin over [0, a rational 1100 bits below pi]: sin there rounds DOWN to 0.0, open; the exact 0 is the lower, closed"""
    pi = Fraction(elementary._pi(1200)[0], 2 ** 1200)
    b = Fraction(round((pi - Fraction(1, 2 ** 1100)) * 2 ** 1200), 2 ** 1200)
    f = functions._Function('sin', False, None)
    assert f.lower_end([(0, True), (b, True)], DOWN) == (0, True)
    assert f.lower_end([(b, True), (0, True)], DOWN) == (0, True)
    assert spy == []
    assert M(0, b).sin() == M(0, 1)
    assert spy == []


def test_cos_over_a_hair_wider_than_symmetric_finishes():
    code = (
        'import time\n'
        'from fractions import Fraction as F\n'
        'from multiinterval import MultiInterval as M\n'
        't = time.perf_counter()\n'
        'r = M(F(-1, 3), F(1, 3) + F(1, 2 ** 64000)).cos()\n'
        'print(repr(r), time.perf_counter() - t)\n'
    )
    r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    shown, elapsed = r.stdout.rsplit(' ', 1)
    assert shown == "MultiInterval.parse('(0.9449569463147376, 1]')"
    assert float(elapsed) < 20


def test_a_segment_tied_on_down_is_ordered_by_up(spy):
    """sec at 0 is the exact 1, at 2^-30 it is 1 + 2^-61: both round DOWN to 1.0, UP separates them, no compare"""
    f = functions._Function('sec', False, None)
    ends = [(0, True), (Fraction(1, 2 ** 30), True)]
    assert f.segment(None, ends[0], None, ends[1]) == (1, True, 1.0000000000000002, False)
    assert f.segment(None, ends[1], None, ends[0]) == (1, True, 1.0000000000000002, False)
    assert spy == []


def test_a_float_end_to_nearest_is_not_ordered_by_doubles_against_a_directed_one():
    """sec over (10^-30, 1.25e-30]: the float end to nearest is 1.0, the exact end's DOWN value is 1.0 and its UP
    value 1.0000000000000002: rounding monotone only within one direction, so there compare orders them (the
    first version ordered them by UP against nearest and gave an open 1.0)"""
    f = functions._Function('sec', False, None)
    a, b = (Fraction(1, 10 ** 30), False), (1.2500000000000001e-30, True)
    assert f.segment(None, a, None, b) == old_segment_ends(f, a, b)
    assert f.segment(None, b, None, a) == old_segment_ends(f, b, a)
    assert f.segment(None, a, None, b) == (1.0, True, 1.0, True)  # squeezed to a point, closed


@pytest.mark.parametrize('start_closed', [False, True])
@pytest.mark.parametrize('end_closed', [False, True])
@pytest.mark.parametrize('cls_name, x, closed_if_attained', [
    ('MultiInterval', 0.5, True),  # a float end of a nearest class: the rounded value is attained, so the flag is kept
    ('MultiInterval', Fraction(1, 2), False),  # an exact end: cos(1/2) is irrational, the enclosure's end is open
    ('OutwardMultiInterval', 0.5, False),  # a float end rounded outward is open
    ('OutwardMultiInterval', Fraction(1, 2), False),
])
def test_cos_even_shortcut_keeps_either_ends_flag(cls_name, x, closed_if_attained, start_closed, end_closed):
    """cos over [-x, x] has its low end at cos(x), reached at BOTH ends: closed if either end is (a == -b shortcut)"""
    from multiinterval import multi_interval
    cls = getattr(multi_interval, cls_name)
    result = cls(-x, x, start_closed=start_closed, end_closed=end_closed).cos()
    # D-175: to nearest, the double cos 0.5 rounds to closes its end if it is above cos 0.5, inside (cos 0.5, 1]
    with gmpy2.context(precision=200):
        inside = cls_name == 'MultiInterval' and type(x) is float and result.inf > gmpy2.cos(gmpy2.mpfr(x))
    assert result.inf_closed == (closed_if_attained and (start_closed or end_closed) or inside)


SYMMETRIC = st.one_of(st.floats(0, 8, exclude_min=True), st.integers(1, 7).map(float))


@pytest.mark.parametrize('cls', [M, OutwardMultiInterval])
@given(x=SYMMETRIC, lo_float=st.booleans(), hi_float=st.booleans(), lo_closed=st.booleans(), hi_closed=st.booleans())
@example(x=1.0, lo_float=True, hi_float=False, lo_closed=True, hi_closed=True)  # cos 1.0 to nearest is above cos 1
@example(x=1.0, lo_float=True, hi_float=False, lo_closed=True, hi_closed=False)  # the open exact end is the outer
@example(x=0.25, lo_float=False, hi_float=True, lo_closed=True, hi_closed=False)
@example(x=0.25, lo_float=False, hi_float=True, lo_closed=False, hi_closed=True)  # to nearest it is below, and closed
@settings(max_examples=300, deadline=None)
def test_cos_over_a_symmetric_piece_is_the_union_of_its_halves(cls, x, lo_float, hi_float, lo_closed, hi_closed):
    """
    cos over [-x, x] is the union of cos over its two halves, types and flags included, as cosh is: it holds the image
    of each end, and the mirrored piece gives the same. `[-1.0, 1]` gave the float end's value and `[-1, 1.0]` the exact
    one's (IV-79)
    """
    exact = Fraction(x)
    piece = cls(-x if lo_float else -exact, x if hi_float else exact, start_closed=lo_closed, end_closed=hi_closed)
    result = piece.cos()
    assert repr(result) == repr((-piece).cos())
    assert repr(result) == repr((piece & cls(-10, 0)).cos() | (piece & cls(0, 10)).cos())
    assert repr(DecoratedInterval(piece).cos()) == repr(DecoratedInterval(-piece).cos())


def test_cos_over_a_symmetric_piece_of_a_float_and_an_exact_end():
    below, nearest = 0.5403023058681397, 0.5403023058681398  # cos 1 lies between them, nearer the second
    outer = M(below, 1, start_closed=False)
    assert M(-1.0, 1).cos() == M(-1, 1.0).cos() == outer
    assert M(-1.0, 1, end_closed=False).cos() == M(-1, 1.0, start_closed=False).cos() == outer
    assert M(-1.0, 1.0).cos() == M(nearest, 1) and M(-1, 1).cos() == outer  # as they were
    down = 0.9689124217106447  # cos 1/4 lies above it and rounds to it
    assert M(-0.25, Fraction(1, 4)).cos() == M(Fraction(-1, 4), 0.25).cos() == M(down, 1)
    assert M(-0.25, Fraction(1, 4), start_closed=False).cos() == M(down, 1, start_closed=False)


@pytest.mark.parametrize('cls', [M, OutwardMultiInterval])
def test_an_open_exact_end_beside_a_rounded_one_of_its_value_stays_exact(cls):
    """
    cos over (0, b), b a rational just below 2 pi: the supremum 1 is the exact end's (cos 0), and cos b rounds UP to the
    1.0 it lies below. both are open, and the type was the second end's: 1.0, but 1 over (-b, 0) (IV-79). sin over
    (0, b) likewise with b within the smallest double of pi
    """
    pi = Fraction(elementary._pi(1200)[0], 2 ** 1200)
    b = 2 * pi - Fraction(1, 10 ** 10)
    x = cls(0, b, start_closed=False, end_closed=False)
    assert repr(x.cos()) == repr((-x).cos()) == repr(cls(-1, 1, end_closed=False))
    y = cls(0, pi - Fraction(1, 2 ** 1100), start_closed=False)
    assert repr(y.sin()) == repr(-(-y).sin()) == repr(cls(0, 1, start_closed=False))


# IV-81: A FLOAT END BESIDE AN EXACT ONE

@pytest.mark.parametrize('piece, wanted', [
    (M(-0.3, Fraction(3, 10)), '[0.955336489125606, 1]'),
    (M(-1.0, 1 - Fraction(1, 10 ** 30)), '(0.5403023058681397, 1]'),
    (M(0, 2 * math.pi, start_closed=False), '[-1, 1.0]'),
])
def test_cos_holds_the_value_at_a_float_end_and_at_an_exact_one(piece, wanted):
    """each left out one end's value by one double, or by its flag"""
    result = piece.cos()
    assert repr(result) == repr(M.parse(wanted))
    for end, closed in ((piece.inf, piece.inf_closed), (piece.sup, piece.sup_closed)):
        assert not closed or M(end).cos().issubset(result)
    assert repr((-piece).cos()) == repr(result)


@pytest.mark.parametrize('name, piece, wanted', [
    ('cos', M(0.0, 2 * math.pi, start_closed=False), '[-1, 1.0]'),
    ('sin', M(-math.pi / 2, 3 * math.pi / 2, start_closed=False), '[-1.0, 1]'),
    ('cos', M(-1.0, math.nextafter(1.0, 0.0), start_closed=False), '[0.5403023058681398, 1]'),
])
def test_an_all_float_piece_holds_the_value_at_its_closed_end(name, piece, wanted):
    """the open end's double is the closed end's too, and reaches further (IV-93)"""
    for x, shown in ((piece, M.parse(wanted)), (-piece, M.parse(wanted) if name == 'cos' else -M.parse(wanted))):
        assert repr(getattr(x, name)()) == repr(shown)


NEAR_EXTREMA = st.builds(lambda k, n: k * math.pi / 2 + n * math.ulp(k * math.pi / 2),
                         st.integers(-6, 6), st.integers(-3, 3)) | st.floats(-1e-8, 1e-8) | FLOAT


@pytest.mark.parametrize('name', ['sin', 'cos', 'tan', 'sec', 'csc', 'cot'])
@given(a=NEAR_EXTREMA, b=NEAR_EXTREMA, a_closed=st.booleans(), b_closed=st.booleans())
@example(a=0.0, b=2 * math.pi, a_closed=False, b_closed=True)
@example(a=-math.pi / 2, b=3 * math.pi / 2, a_closed=False, b_closed=True)
@settings(max_examples=300, deadline=None)
def test_an_all_float_image_holds_the_value_at_each_closed_end(name, a, b, a_closed, b_closed):
    if a > b:
        a, b, a_closed, b_closed = b, a, b_closed, a_closed
    if a == b:
        return
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        result = getattr(M(a, b, start_closed=a_closed, end_closed=b_closed), name)()
        for end, closed in ((a, a_closed), (b, b_closed)):
            assert not closed or getattr(M(end), name)().issubset(result), end


@pytest.mark.parametrize('name, piece, wanted', [
    ('cos', M(-1.0, 1 + Fraction(1, 2 ** 200000)), '(0.5403023058681397, 1]'),
    ('sin', M(1.0, 3 - Fraction(1, 2 ** 200000)), None),
])
def test_a_long_exact_end_beside_a_float_one_is_fast_and_silent(name, piece, wanted):
    """no comparison of the two values: it took 200000 bits, or the meter's budget and a warning"""
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        start = time.process_time()
        result = getattr(piece, name)()
        assert time.process_time() - start < 5
    assert wanted is None or repr(result) == repr(M.parse(wanted))


@pytest.mark.parametrize('name', ['sin', 'cos'])
@given(a=END, b=END)
@settings(max_examples=300, deadline=None)
def test_a_mixed_piece_takes_the_outer_of_the_two_ends(name, a, b):
    f = functions._Function(name, False, None)
    if f._rounds_directed(a[0]) == f._rounds_directed(b[0]):
        return
    for want in (DOWN, UP):
        got = f.lower_end([a, b], want)
        ends = [f.end(*a, want), f.end(*b, want)]
        assert got in ends
        assert repr(got) == repr(f.lower_end([b, a], want))
        assert all((v - got[0]) * want <= 0 for v, _ in ends)
        assert got[1] == any(closed for v, closed in ends if v == got[0])
