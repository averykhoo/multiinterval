"""
the ends of a piece with one extremum inside (sin, cos) and of a monotone segment of sec, csc, cot are ordered by
their rounded values (`functions._Function.lower_end`, `segment`), not by `elementary.compare` (IV-46, 2026-12-08)

`compare` runs two enclosures until the values separate, which for two values 2^-K apart is K bits: cos over
[-1/3, 1/3 + 2^-64000] timed out at 60 s. rounding is monotone, so the order of the rounded doubles is the
order of the values, and `compare` is left to the one corner where it is still needed (equal doubles, different
flags, no exact end among them)

* the new ends equal the old ones (a test-local copy of the old rule over `elementary.compare`) on drawn
  exact and float ends, both outward and to nearest
* `compare` is not called, except in the tie corner (a spy)
* the tie rule: sin over [0, a rational just below pi] keeps the exact end 0, closed
* cos over [-1/3, 1/3 + 2^-64000] returns within 20 s, in a subprocess (a hang is red, not a stall)
"""
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from multiinterval import MultiInterval as M
from multiinterval import elementary
from multiinterval import functions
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
@settings(max_examples=300, deadline=None)
def test_lower_end_equals_the_old_rule(name, outward, a, b):
    if not distinct(a, b) and name != 'cos':
        return
    if a[0] == b[0]:
        return
    f = functions._Function(name, outward, None)
    ends = [a, b]
    assert f.lower_end(ends, DOWN) == f.end(*old_lower_end(f, ends), DOWN)
    assert f.lower_end(ends, UP) == f.end(*old_lower_end(f, ends, -1), UP)


@pytest.mark.parametrize('name', ['sec', 'csc', 'cot'])
@pytest.mark.parametrize('outward', [False, True])
@given(a=END, b=END)
@settings(max_examples=300, deadline=None)
def test_segment_equals_the_old_rule(name, outward, a, b):
    if a[0] == b[0] or a[0] == 0 or b[0] == 0 or (name == 'sec' and a[0] == -b[0]):
        return  # equal ends are a point; 0 is the pole of csc and cot; a sec segment is monotone, so never holds +-x
    f = functions._Function(name, outward, None)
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


def test_compare_is_called_in_the_tie_corner_only(spy):
    """a float end to nearest and an exact end a hair above it round to the same double with different flags"""
    f = functions._Function('sin', False, None)
    x = 1e-30
    a, b = (x, True), (Fraction(x) + Fraction(1, 2 ** 200), False)
    assert f.lower_end([a, b], DOWN) == f.end(*old_lower_end(f, [a, b]), DOWN)
    assert len(spy) >= 2  # the old call above, and the new one
    spy.clear()
    f.lower_end([(x, True), (x * 2, True)], DOWN)  # the doubles differ: no compare
    f.lower_end([(Fraction(x), True), (Fraction(x) + Fraction(1, 2 ** 200), False)], DOWN)  # equal doubles, both open
    assert spy == []
    f.lower_end([a, b], DOWN)
    assert len(spy) == 1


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
    assert result.inf_closed == (closed_if_attained and (start_closed or end_closed))
