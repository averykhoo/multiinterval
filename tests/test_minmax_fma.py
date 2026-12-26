"""
pointwise minimum and maximum, and fma (multiinterval.ops)

min and max are flat wherever the other operand cannot reach (`min(1, y)` is 1 for every y >= 1), so
the applicator's face rule does not decide their ends; they are set operations on the operands. the oracle
here is the definition read on probe points: v is in min(A, B) iff v is in A and B has a point >= v,
or v is in B and A has a point >= v. fma is add(mul) computed exactly, then rounded once.
"""
import math
import warnings
from fractions import Fraction

import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import ops
from multiinterval.applicator import apply_binary
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.fmt import format_cuts
from multiinterval.fmt import parse
from multiinterval.kernel import EMPTY
from multiinterval.kernel import contains_point
from multiinterval.kernel import normalize
from multiinterval.kernel import piece
from multiinterval.kernel import pieces
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import round_rational
from tests.oracles import sample
from tests.strategies import cut_tuples
from tests.strategies import exact_cut_tuples
from tests.strategies import probe_points

INF = math.inf


def show(cuts) -> str:
    return format_cuts(cuts)


# MINIMUM AND MAXIMUM

@pytest.mark.parametrize('a, b, minimum, maximum', [
    ('[3]', '(1, 5)', '(1, 3]', '[3, 5)'),
    ('[0, 1]', '(5, 6)', '[0, 1]', '(5, 6)'),
    ('(0, 1)', '(0, 1)', '(0, 1)', '(0, 1)'),
    ('[0, 1)', '(0, 1]', '[0, 1)', '(0, 1]'),
    ('[1, 2]', '[1, 2]', '[1, 2]', '[1, 2]'),
    ('[1, 2)', '[2]', '[1, 2)', '[2]'),
    ('[-inf, 0]', '[inf]', '[-inf, 0]', '[inf]'),
    ('{ [0] , [10] }', '[5]', '{ [0] , [5] }', '{ [5] , [10] }'),
    ('(-inf, inf)', '[0]', '(-inf, 0]', '[0, inf)'),
])
def test_examples(a, b, minimum, maximum):
    assert show(ops.minimum(parse(a), parse(b))) == minimum
    assert show(ops.maximum(parse(a), parse(b))) == maximum
    assert show(ops.minimum(parse(b), parse(a))) == minimum  # symmetric


def _in_min(v, a, b) -> bool:
    """the definition: min(x, y) == v for some x in a, y in b"""
    reaches_above = lambda s: any(contains_point(s, p) for p in probe_points(s) if p >= v) or contains_point(s, v)
    return (contains_point(a, v) and reaches_above(b)) or (contains_point(b, v) and reaches_above(a))


@settings(max_examples=300, deadline=None)
@given(a=exact_cut_tuples, b=exact_cut_tuples)
def test_minimum_on_probe_points(a, b):
    """exact membership at every endpoint, every gap and beyond: shape and flags together"""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        result = ops.minimum(a, b)
    for v in probe_points(a, b):
        assert contains_point(result, v) == _in_min(v, a, b), (show(a), show(b), v, show(result))


@settings(max_examples=200, deadline=None)
@given(a=exact_cut_tuples, b=exact_cut_tuples)
def test_maximum_mirrors_minimum(a, b):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        assert ops.maximum(a, b) == ops.neg(ops.minimum(ops.neg(a), ops.neg(b)))


@settings(max_examples=100, deadline=None)
@given(a=cut_tuples(max_pieces=3), b=cut_tuples(max_pieces=3), rng=st.randoms(use_true_random=False))
def test_minimum_sound_on_floats(a, b, rng):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        result = ops.minimum(a, b)
    for x in sample(a, 8, rng):
        for y in sample(b, 8, rng):
            assert contains_point(result, min(x, y))


def test_empty_operand():
    with pytest.warns(EmptySetPropagationWarning):
        assert ops.minimum(EMPTY, parse('[1]')) == EMPTY


@pytest.mark.parametrize('op, name', [(ops.minimum, 'minimum'), (ops.maximum, 'maximum')])
@pytest.mark.parametrize('a, b', [(EMPTY, parse('[1]')), (parse('[1]'), EMPTY), (EMPTY, EMPTY)])
def test_an_empty_operand_warns_once(op, name, a, b):
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always')
        assert op(a, b) == EMPTY
    assert [(w.category, str(w.message)) for w in seen] == [
        (EmptySetPropagationWarning, f'{name}: an operand is empty, so the result is empty')]


# the type of an end (D31, D32, IV-79): an end an exact and a float number reach is exact, whichever operand comes first

@pytest.mark.parametrize('a, b, minimum, maximum', [
    ('[1.0]', '[1]', '[1]', '[1]'),
    ('[0, 1.0]', '[0.0, 1]', '[0, 1]', '[0, 1]'),
    ('[1.0]', '[1, 2]', '[1]', '[1, 2]'),
    ('[1.0]', '(1, 2]', '[1.0]', '(1, 2]'),  # the exact 1 is not in b: only the float reaches it
    ('[0, 1.0]', '(1, 2]', '[0, 1.0]', '(1, 2]'),
    ('[0, 1.0)', '[1, 2]', '[0, 1.0)', '[1, 2]'),
    ('(0.0, 1.0)', '(0, 1)', '(0, 1)', '(0, 1)'),
    ('{ [0.0] , [2.0] }', '{ [0] , [2, 3] }', '{ [0] , [2] }', '{ [0] , [2, 3] }'),
    ('[-inf, 1.0]', '[1, inf]', '[-inf, 1]', '[1, inf]'),
])
def test_a_tie_goes_to_the_exact_number(a, b, minimum, maximum):
    a, b = parse(a), parse(b)
    assert show(ops.minimum(a, b)) == show(ops.minimum(b, a)) == minimum
    assert show(ops.maximum(a, b)) == show(ops.maximum(b, a)) == maximum


def _reached_exactly(value, start, closed, a, b) -> bool:
    """does an exact end of a or b reach this end of min(a, b)? where it is an end of one, the other must have a point
    at or above the value (an open end of the result: at or above the points beside it)"""
    for x, y in ((a, b), (b, a)):
        *_, (_, _, top, top_closed) = pieces(y)
        for lo, lo_closed, hi, hi_closed in pieces(x):
            for end, end_start, end_closed in ((lo, True, lo_closed), (hi, False, hi_closed)):
                if end != value or isinstance(end, float) or end_closed != closed:
                    continue
                if not closed and end_start != start:
                    continue
                if top > value or (top == value and (top_closed if closed else not start)):
                    return True
    return False


TIED = st.sampled_from([-INF, -1, -1.0, 0, 0.0, Fraction(1, 2), 0.5, 1, 1.0, 2, 2.0, INF])


@settings(max_examples=500, deadline=None)
@given(a=cut_tuples(values=TIED, max_pieces=3), b=cut_tuples(values=TIED, max_pieces=3))
@example(a=parse('[0, 1.0]'), b=parse('(1, 2]'))
@example(a=parse('(0, 1.0)'), b=parse('[0.0, 1)'))
def test_the_type_of_an_end_does_not_turn_on_the_order(a, b):
    if not a or not b:
        return
    least, most = ops.minimum(a, b), ops.maximum(a, b)
    assert least == apply_binary(ops.MIN, a, b) and most == apply_binary(ops.MAX, a, b)  # the set, as corners give it
    assert repr(least) == repr(ops.minimum(b, a)) and repr(most) == repr(ops.maximum(b, a))
    assert repr(most) == repr(ops.neg(ops.minimum(ops.neg(a), ops.neg(b))))
    for lo, lo_closed, hi, hi_closed in pieces(least):
        exact = _reached_exactly(lo, True, lo_closed, a, b), _reached_exactly(hi, False, hi_closed, a, b)
        if lo == hi:
            exact = any(exact), any(exact)
        assert exact == (not isinstance(lo, float), not isinstance(hi, float)), (show(a), show(b), show(least))


def test_the_tie_in_every_class():
    for cls in (MultiInterval, OutwardMultiInterval):
        for x, y in ((cls(1.0), cls(1)), (cls(1), cls(1.0))):
            assert repr(x.minimum(y)) == repr(x.maximum(y)) == repr(cls(1))
            decorated = DecoratedInterval(x).minimum(DecoratedInterval(y))
            assert repr(decorated) == repr(DecoratedInterval(cls(1)))


# FMA

@pytest.mark.parametrize('a, b, c, expected', [
    ('[1, 2]', '[3]', '[1]', '[4, 7]'),
    ('[-1, 1]', '[-1, 1]', '[0]', '[-1, 1]'),
    ('[1/3]', '[3]', '[-1]', '[0]'),
    ('[0, 1]', '[inf]', '[5]', '[inf]'),  # 0 * inf has no value; the limit along [0, 1] is inf
    ('[1]', '[inf]', '[-inf]', ''),
])
def test_fma_examples(a, b, c, expected):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', IndeterminateResultWarning)
        result = ops.fma(parse(a), parse(b), parse(c))
    assert (show(result) if result else '') == expected


def test_fma_rounds_once():
    """0.1 * 10 is 1 + 2**-54 exactly, which rounds to 1.0, so two roundings lose what one keeps"""
    a, b, c = MultiInterval(0.1), MultiInterval(10), MultiInterval(-1)
    assert a * b + c == MultiInterval(0.0)
    assert a.fma(b, c) == MultiInterval(5.551115123125783e-17)
    assert OutwardMultiInterval(0.1).fma(10, -1) == OutwardMultiInterval(5.551115123125783e-17)


def test_fma_empty_and_indeterminate():
    with pytest.warns(EmptySetPropagationWarning):
        assert ops.fma(parse('[1]'), EMPTY, parse('[1]')) == EMPTY
    with pytest.warns(IndeterminateResultWarning):
        assert ops.fma(parse('[0]'), parse('[inf]'), parse('[1]')) == EMPTY


@pytest.mark.parametrize('a, b, c, expected', [
    ('{ [0] , [1] }', '{ [inf] , [1] }', '[-inf]', '[-inf]'),  # the product and the sum both have a part without a value
    ('[0]', '[inf]', '[1]', ''),  # the product alone
    ('[1]', '[inf]', '[-inf]', ''),  # the sum alone
    ('{ [0.0] , [1] }', '{ [inf] , [1/3] }', '{ [-inf] , [0.1] }', None),  # mixed ends: the rounding warns of nothing more
])
def test_fma_gives_one_indeterminate_warning_of_its_own(a, b, c, expected):
    """IV-97: there were two for one call, named mul and add"""
    for outward in (False, True):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            result = ops.fma(parse(a), parse(b), parse(c), outward)
        assert [w.category for w in caught] == [IndeterminateResultWarning]
        assert str(caught[0].message).startswith('fma: ')
        assert expected is None or (show(result) if result else '') == expected


@settings(max_examples=150, deadline=None)
@given(a=exact_cut_tuples, b=exact_cut_tuples, c=exact_cut_tuples)
def test_fma_is_mul_then_add_on_exact_sets(a, b, c):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        assert ops.fma(a, b, c) == ops.add(ops.mul(a, b), c)


def _rounded(cuts, outward):
    out = []
    for lo, lc, hi, hc in pieces(cuts):
        rlo = lo if lo in (-INF, INF) else round_rational(lo, -1 if outward else 0)
        rhi = hi if hi in (-INF, INF) else round_rational(hi, 1 if outward else 0)
        # to nearest, an open end is closed where its double is inside the exact piece (D-175)
        lc, hc = (lc and rlo == lo, hc and rhi == hi) if outward else (lc or lo < rlo < hi, hc or lo < rhi < hi)
        out.append(piece(rlo, rhi, True, True) if rlo == rhi else piece(rlo, rhi, lc, hc))
    return normalize(out)


@settings(max_examples=150, deadline=None)
@given(a=cut_tuples(max_pieces=2), b=cut_tuples(max_pieces=2), c=cut_tuples(max_pieces=2))
def test_fma_with_floats_rounds_the_exact_result_once(a, b, c):
    if not any(isinstance(x.value, float) and math.isfinite(x.value) for x in a + b + c) or ops.mixed(a, b, c):
        return  # no float: the exact set (above); floats mixed with exact ends: per end, tests/test_mixed_operand_ends.py
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        exact = ops.add(ops.mul(exact_cuts(a), exact_cuts(b)), exact_cuts(c))
        for outward in (False, True):
            assert ops.fma(a, b, c, outward=outward) == _rounded(exact, outward), (show(a), show(b), show(c))


# THE CLASS

def test_methods():
    a = MultiInterval(0, 10)
    assert a.minimum(MultiInterval(3, 5)) == MultiInterval(0, 5)
    assert a.maximum(7) == MultiInterval(7, 10)
    assert a.fma(2, Fraction(1, 2)) == MultiInterval(Fraction(1, 2), Fraction(41, 2))
    with pytest.raises(TypeError):
        a.minimum('3')
