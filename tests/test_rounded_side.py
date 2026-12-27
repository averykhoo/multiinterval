"""
IV-112: a rounding to nearest tells which side of its double the value is on, where that comes for free, and the
D-175 closing reads that instead of rounding the value again; the exact comparisons it uses
"""
import math
from fractions import Fraction

import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import strategies as st

from multiinterval import elementary
from multiinterval import functions
from multiinterval import kernel
from multiinterval import MultiInterval
from multiinterval import mul_rev
from multiinterval import ops
from multiinterval import reverse
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import told_past

_FLOATS = st.floats(allow_nan=False, allow_infinity=False)
_EXACT = st.one_of(_FLOATS.map(Fraction), st.fractions(), st.integers(-10 ** 20, 10 ** 20))


def _check(rounded, told):
    """`rounded(direction, told=...)`: what is told answers as the two directed roundings do"""
    r = rounded(NEAREST, told=told)
    assert r == rounded(NEAREST)
    if told:
        down, up = rounded(DOWN), rounded(UP)
        for d in (math.nextafter(r, -math.inf), r, math.nextafter(r, math.inf)):
            assert told_past(told, d, DOWN) in (None, down < d)
            assert told_past(told, d, UP) in (None, up > d)


@given(st.sampled_from(('exp', 'log', 'sin', 'cos', 'tan', 'atan', 'sqrt', 'cosh', 'tanh', 'coth', 'asinh', 'log1p')),
       st.one_of(st.floats(-700, 700).map(Fraction), st.fractions(-100, 100)))
def test_the_side_of_a_function_value(name, x):
    outside = (name in ('log', 'sqrt') and x <= 0) or (name == 'log1p' and x <= -1) or (name == 'coth' and x == 0)
    if outside or elementary.exact(name, x) is not None:
        return
    _check(lambda direction, **kw: elementary.rounded(name, x, direction, **kw), [])


@given(_EXACT, st.integers(-2, 2))
def test_the_side_of_an_angle(q, m):
    if q == 0 and m == 0:
        return
    _check(lambda direction, **kw: elementary.rounded_angle(q, m, direction, **kw), [])


@given(st.fractions(Fraction(1, 100), 100), st.fractions(-50, 50))
def test_the_side_of_a_power(x, y):
    if elementary.exact_pow(x, y) is not None:
        return
    _check(lambda direction, **kw: elementary.rounded_pow(x, y, direction, **kw), [])


@pytest.mark.parametrize('name, x', [('exp', 1), ('sin', 2), ('log', 10), ('atan', 3), ('sqrt', 2)])
def test_an_easy_value_is_told_its_side(name, x, monkeypatch):
    monkeypatch.setattr(elementary.backend, 'fast', None)  # the pure path's alone: MPFR's answer tells nothing
    told = []
    elementary.rounded(name, x, NEAREST, told=told)
    assert told_past(told, told[0][0], DOWN) is not None


def test_a_value_settled_past_the_first_precision_tells_nothing(monkeypatch):
    """there a directed rounding may give up, so it has to be asked (and `_WORK_BUDGET` to have its say)"""
    monkeypatch.setattr(elementary.backend, 'fast', None)
    midpoint = Fraction(3, 2) + Fraction(1, 2 ** 53)
    x, _ = elementary._enclose('log', midpoint + Fraction(1, 2 ** 200), 300)  # exp(x) is just above it
    told = []
    assert elementary.rounded('exp', x, NEAREST, told=told) == math.nextafter(1.5, 2)
    assert told == []


def test_an_enclosure_that_holds_its_double_answers_nothing():
    told = [(1.0, 1 - Fraction(1, 2 ** 70), 1 + Fraction(1, 2 ** 70))]
    assert [told_past(told, d, want) for d in (0.5, 1.0, 2.0) for want in (DOWN, UP)] == [None] * 6
    assert told_past([], 2.0, DOWN) is None
    for lo, hi in ((1, Fraction(5, 4)), (Fraction(3, 4), 1)):  # one that ends on its double holds it
        assert [told_past([(1.0, Fraction(lo), Fraction(hi))], 1.0, want) for want in (DOWN, UP)] == [None, None]


@given(st.sampled_from((ops.ADD, ops.SUB, ops.MUL, ops.DIV, ops.RECIPROCAL)),
       st.one_of(_FLOATS, st.fractions(), st.integers()), st.one_of(_FLOATS, st.fractions(), st.integers()), _FLOATS)
def test_an_op_is_compared_with_a_double_exactly(desc, a, b, d):
    if desc is ops.RECIPROCAL:
        args, b = (a,), a
    else:
        args = (a, b)
    if b == 0 and desc in (ops.DIV, ops.RECIPROCAL):
        return
    exact = desc.fn(*(Fraction(v) for v in args))
    near = float(max(-10 ** 308, min(10 ** 308, exact)))
    for double in (d, near, math.nextafter(near, -math.inf), math.nextafter(near, math.inf)):
        if math.isfinite(double):
            assert desc.compare(args, double, DOWN) == (exact < double)
            assert desc.compare(args, double, UP) == (exact > double)


_ENDS = st.sampled_from((-math.inf, -2, -0.5, 0, 0.0, Fraction(1, 2), 1, 1.0, 1.5, 7, math.inf))


@example(1, 1.0, False, False)  # a point of two types, which `restrict` gives back as one
@given(_ENDS, _ENDS, st.booleans(), st.booleans())
def test_a_piece_is_cut_into_its_parts_as_by_the_set_operations(a, b, lo_closed, hi_closed):
    lo, hi = sorted((a, b))
    p = (lo, True, hi, True) if lo == hi else (lo, lo_closed, hi, hi_closed)
    for parts in (functions._BASE_PARTS, functions._EXPONENT_PARTS):
        slow = [(tag, q) for tag, part in parts
                for q in kernel.pieces(kernel.restrict(functions._cuts(p), part))]
        fast = functions._tagged_parts(p, parts)
        assert fast == slow
        assert [tuple(map(type, q)) for _, q in fast] == [tuple(map(type, q)) for _, q in slow]


_PIECES = st.lists(st.tuples(_ENDS, _ENDS, st.booleans(), st.booleans()), min_size=1, max_size=5)


def _set_of(pieces):
    return kernel.normalize([
        kernel.piece(min(a, b), max(a, b), a == b or lo_closed, a == b or hi_closed)
        for a, b, lo_closed, hi_closed in pieces])


@example([(2, 3, True, True)], [(1, 2, True, False)], 1.0)  # they touch at 2, which c leaves out
@given(_PIECES, _PIECES, st.sampled_from((-3, -0.5, Fraction(-1, 3), Fraction(1, 2), 1, 2.0, 0)))
def test_a_factor_is_asked_of_c_as_by_the_product(b, c, t):
    b, c, s = _set_of(b), _set_of(c), kernel.normalize([kernel.piece(t, t, True, True)])
    assert reverse._mul_holds(b, c, s) == reverse._mul_solves(b, c, s)


def test_a_factor_is_asked_of_many_pieces_by_bisection():
    """a sweep of c for each end asked made `mul_rev` quadratic in the pieces of c: count what is read, not time"""
    class Counted(tuple):
        reads = 0

        def __getitem__(self, i):
            Counted.reads += 1
            return super().__getitem__(i)

        def __iter__(self):
            raise AssertionError('swept')
    c = Counted(_set_of([(float(i), i + 0.5, False, False) for i in range(4096)]))
    s = kernel.normalize([kernel.piece(3.0, 3.0, True, True)])
    assert reverse._mul_holds(kernel.normalize([kernel.piece(700.0, 700.0, True, True)]), c, s) is False
    assert reverse._mul_holds(kernel.normalize([kernel.piece(700.0, 700.1, True, True)]), c, s) is True
    assert Counted.reads <= 40  # of 8192: two bisections


@pytest.mark.parametrize('t', [Fraction(1, 10 ** 400), Fraction(-1, 10 ** 400), Fraction(10 ** 400), -10 ** 400])
def test_a_factor_out_of_the_float_range_times_infinity(t):
    s = kernel.normalize([kernel.piece(t, t, True, True)])
    b = kernel.normalize([kernel.piece(1.0, math.inf, True, False)])
    for sign in (1, -1):
        c = kernel.normalize([kernel.piece(*sorted((sign * 10 ** 500, sign * 10 ** 501)), True, True)])
        assert reverse._mul_holds(b, c, s) == ((t > 0) == (sign > 0))


def test_mul_rev_by_an_unbounded_set_with_a_tiny_bound():
    """2.3.0 raised `ValueError: nan is not a point of the extended reals`: the product of a tiny Fraction and inf"""
    tiny = Fraction(1, 10 ** 400)
    assert mul_rev(MultiInterval(1.0, math.inf), MultiInterval(0.0, 1.0), MultiInterval(tiny, 1)) \
        == MultiInterval(tiny, 1)
