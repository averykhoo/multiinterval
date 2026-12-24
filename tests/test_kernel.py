import copy
import math
import pickle
import random
from fractions import Fraction

import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import strategies as st

from multiinterval.cuts import above
from multiinterval.cuts import below
from multiinterval.kernel import EMPTY
from multiinterval.kernel import REALS
from multiinterval.kernel import Builder
from multiinterval.kernel import Size
from multiinterval.kernel import complement
from multiinterval.kernel import contains_point
from multiinterval.kernel import difference
from multiinterval.kernel import hull
from multiinterval.kernel import intersection
from multiinterval.kernel import is_subset
from multiinterval.kernel import is_valid
from multiinterval.kernel import normalize
from multiinterval.kernel import overlap_count
from multiinterval.kernel import piece
from multiinterval.kernel import pieces
from multiinterval.kernel import restrict
from multiinterval.kernel import size
from multiinterval.kernel import symmetric_difference
from multiinterval.kernel import union
from tests.strategies import cut_tuples
from tests.strategies import exact_cut_tuples
from tests.strategies import piece_pairs
from tests.strategies import probe_points

inf = math.inf


def mi(*specs):
    """test shorthand: each spec is `(lo, hi, lo_closed, hi_closed)` or a bare point"""
    return normalize(piece(s, s) if not isinstance(s, tuple) else piece(*s) for s in specs)


def naive_contains(cuts, x):
    """membership read straight off the pieces, independent of the bisect in the kernel"""
    return any((lo < x or (lo == x and lo_closed)) and (x < hi or (x == hi and hi_closed))
               for lo, lo_closed, hi, hi_closed in pieces(cuts))


def assert_matches(result, predicate, *operands):
    assert is_valid(result)
    for x in probe_points(result, *operands):
        assert naive_contains(result, x) == predicate(x), x


# NORMALIZATION

@given(st.lists(piece_pairs(), max_size=6))
def test_normalize_is_valid_and_covers_the_same_points(pairs_):
    result = normalize(pairs_)
    assert_matches(result, lambda x: any(naive_contains(p, x) for p in pairs_ if p[0] < p[1]),
                   *[p for p in pairs_ if p[0] < p[1]])


@given(cut_tuples(), st.randoms(use_true_random=False))
@example((above(0), below(5e-324)), random.Random(0))  # (0 + 5e-324) / 2 is 0.0
def test_normalize_is_canonical(cuts, rnd):
    # re-express the same set as split, duplicated and shuffled pieces. a piece is split only at a
    # midpoint strictly inside it: between adjacent floats the midpoint rounds onto an end, and the
    # split would add that end as a point (the oracle's bug found 2026-09-27, not the kernel's)
    parts = []
    for lo, lo_closed, hi, hi_closed in pieces(cuts):
        mid = (lo + hi) / 2 if math.isfinite(lo) and math.isfinite(hi) else None
        if mid is not None and lo < mid < hi:
            parts += [piece(lo, mid, lo_closed, False), piece(mid, hi, True, hi_closed)]
        else:
            parts.append(piece(lo, hi, lo_closed, hi_closed))
    parts += rnd.sample(parts, len(parts) // 2)
    rnd.shuffle(parts)
    assert normalize(parts) == cuts


@pytest.mark.parametrize('pieces_, expected', [
    # equal cuts tile: [1,2) | [2,3] = [1,3]
    ([(1, 2, True, False), (2, 3)], mi((1, 3))),
    # [1,2] | (2,3] = [1,3]
    ([(1, 2), (2, 3, False, True)], mi((1, 3))),
    # [1,2) | (2,3]: the point 2 is missing
    ([(1, 2, True, False), (2, 3, False, True)], (below(1), below(2), above(2), above(3))),
    # empty pieces drop out
    ([(1, 1, True, False), (1, 1, False, False)], EMPTY),
    ([(-inf, inf)], REALS),
])
def test_normalize_table(pieces_, expected):
    assert normalize(piece(*p) for p in pieces_) == expected


def test_reversed_values_are_an_error():
    with pytest.raises(ValueError):
        piece(2, 1)


# SET ALGEBRA

@given(cut_tuples(), cut_tuples())
def test_union(a, b):
    assert_matches(union(a, b), lambda x: naive_contains(a, x) or naive_contains(b, x), a, b)


@given(cut_tuples(), cut_tuples())
def test_intersection(a, b):
    assert_matches(intersection(a, b), lambda x: naive_contains(a, x) and naive_contains(b, x), a, b)


@given(cut_tuples(), cut_tuples())
def test_difference(a, b):
    assert_matches(difference(a, b), lambda x: naive_contains(a, x) and not naive_contains(b, x), a, b)


@given(cut_tuples(), cut_tuples(), cut_tuples())
def test_symmetric_difference(a, b, c):
    assert_matches(symmetric_difference(a, b, c),
                   lambda x: (naive_contains(a, x) + naive_contains(b, x) + naive_contains(c, x)) % 2 == 1,
                   a, b, c)


@given(cut_tuples())
def test_complement(a):
    assert_matches(complement(a), lambda x: not naive_contains(a, x), a)


@given(st.lists(cut_tuples(), min_size=1, max_size=4), st.integers(1, 4))
def test_overlap_count(operands, n):
    assert_matches(overlap_count(operands, n),
                   lambda x: sum(naive_contains(c, x) for c in operands) >= n, *operands)


@given(cut_tuples(), cut_tuples())
# adjacent doubles: the gap between them has no float midpoint, found by the suite 2026-09-25
@example(a=mi((-20.0, -2, False, False)), b=mi((-19.999999999999996, -2, True, False)))
def test_is_subset(a, b):
    expected = all(naive_contains(b, x) for x in probe_points(a, b) if naive_contains(a, x))
    assert is_subset(a, b) == expected


@given(cut_tuples(), st.one_of(st.sampled_from([-inf, -1, 0, 0.5, 1, inf]), st.fractions(-3, 3)))
def test_contains_point(a, x):
    assert contains_point(a, x) == naive_contains(a, x)


@given(cut_tuples())
def test_complement_is_an_involution(a):
    assert complement(complement(a)) == a


@given(cut_tuples(), cut_tuples())
def test_de_morgan(a, b):
    assert complement(union(a, b)) == intersection(complement(a), complement(b))
    assert complement(intersection(a, b)) == union(complement(a), complement(b))


@given(cut_tuples())
def test_excluded_middle(a):
    assert union(a, complement(a)) == REALS
    assert intersection(a, complement(a)) == EMPTY
    assert union(a, a) == intersection(a, a) == a


@given(cut_tuples(), cut_tuples(), cut_tuples())
def test_commutative_and_associative(a, b, c):
    assert union(a, b) == union(b, a)
    assert intersection(a, b) == intersection(b, a)
    assert union(union(a, b), c) == union(a, union(b, c)) == union(a, b, c)
    assert intersection(intersection(a, b), c) == intersection(a, intersection(b, c)) == intersection(a, b, c)
    assert difference(a, b) == intersection(a, complement(b))


def test_complement_table():
    assert complement(EMPTY) == REALS
    assert complement(REALS) == EMPTY
    # (-inf, inf) leaves both infinities
    assert complement(mi((-inf, inf, False, False))) == mi(-inf, inf)
    assert complement(mi((1, 2))) == mi((-inf, 1, True, False), (2, inf, False, True))


def test_hull():
    assert hull(EMPTY) == EMPTY
    assert hull(mi((1, 2, False, True), 5)) == mi((1, 5, False, True))


def test_builder():
    built = Builder().add_piece(3, 4).add_point(1).add(mi((0, 1, True, False))).add_piece(4, 5, False, False).build()
    assert built == mi((0, 1), (3, 5, True, False))


# SIZE

@pytest.mark.parametrize('cuts, expected', [
    (mi(1), Size(0, 0, 1)),
    (mi((1, 2, True, False)), Size(0, 1, 0)),
    (mi((1, 2)), Size(0, 1, 1)),
    (mi((1, 2, False, False)), Size(0, 1, -1)),
    (mi((1, inf, False, True)), Size(1, -1, 0)),
    (mi((1, inf, True, False)), Size(1, -1, 0)),
    (mi((-inf, 1)), Size(1, 1, 1)),
    (mi((-inf, -1)), Size(1, -1, 1)),
    (REALS, Size(2, 0, 1)),
    (mi((-inf, inf, False, False)), Size(2, 0, -1)),
    (mi(inf), Size(0, 0, 1)),
    (EMPTY, Size(0, 0, 0)),
])
def test_size_table(cuts, expected):
    assert size(cuts) == expected


def test_size_tiling_table():
    assert size(mi(1)) + size(mi((1, 2, False, False))) + size(mi(2)) == size(mi((1, 2)))
    assert size(mi((0, 1, True, False))) + size(mi((1, 2, True, False))) == size(mi((0, 2, True, False)))
    assert size(mi((0, inf, True, False))) + size(mi(inf)) == size(mi((0, inf)))
    assert size(mi((-inf, 0, True, False))) + size(mi((0, inf))) == size(REALS)


@given(exact_cut_tuples, exact_cut_tuples)
def test_size_is_additive_on_disjoint_sets(a, b):
    b = difference(b, a)
    assert size(a) + size(b) == size(union(a, b))


_lengths = st.one_of(st.integers(-9, 9), st.fractions(-9, 9, max_denominator=30), st.floats(-9, 9),
                     st.sampled_from([0.1, 5e-324, 1.7e308, -1.7e308, 10 ** 400, -10 ** 400, -Fraction(1, 10 ** 400)]))


def _rounded_once(values):
    exact = sum(map(Fraction, values), Fraction(0))
    try:
        return float(exact) + 0.0
    except OverflowError:
        return inf if exact > 0 else -inf


@given(st.lists(st.tuples(_lengths, _lengths), min_size=1, max_size=4), st.booleans(), st.booleans())
@example([(Fraction(5, 3), 0.1)], False, False)
@example([(0.5, 10 ** 400)], False, False)  # raised OverflowError
@example([(-Fraction(1, 10 ** 400), 0.0)], True, True)  # underflows from below: 0.0, not -0.0
@example([(-1.7e308, 1.7e308)], False, False)  # one piece, past the doubles
def test_size_length_is_exact_and_rounded_once(ends, left, right):
    """IV-73, IV-80: the length of a set with a float end is the exact length, rounded once; of exact ends, exact"""
    cuts = normalize([piece(min(p), max(p)) for p in ends if p[0] != p[1]]
                     + ([piece(-inf, min(ends[0]))] if left else []) + ([piece(max(ends[-1]), inf)] if right else []))
    measured = [v for lo, _, hi, _ in pieces(cuts) if lo != hi for v in (-lo, hi) if v not in (inf, -inf)]
    if any(isinstance(v, float) for v in measured):
        assert repr(size(cuts).length) == repr(_rounded_once(measured))
    else:
        assert size(cuts).length == sum(measured) and not isinstance(size(cuts).length, float)


_doubles = st.one_of(st.integers(-99, 99).map(lambda n: n / 10), st.floats(allow_nan=False, allow_infinity=False),
                     st.sampled_from([5e-324, 1e16, -1e16, 1.7e308, -1.7e308, 1.6e308, -1.6e308]))


@given(st.sets(_doubles, min_size=2, max_size=10), st.booleans(), st.booleans())
def test_size_length_of_disjoint_float_pieces_is_rounded_once(ends, left, right):
    """IV-80: the ends sorted and paired, so that every one of them is measured"""
    ends = [-inf] * left + sorted(ends) + [inf] * right
    if len(ends) % 2:
        ends.pop(1)
    cuts = normalize([piece(lo, hi) for lo, hi in zip(ends[::2], ends[1::2])])
    measured = [s * v for lo, hi in zip(ends[::2], ends[1::2]) for s, v in ((-1, lo), (1, hi)) if v not in (inf, -inf)]
    assert repr(size(cuts).length) == repr(_rounded_once(measured))


@pytest.mark.parametrize('cuts, length', [
    (mi((-8.9, 4.3), (5.1, 5.8), (7.0, 8.2)), 15.1),
    (mi((-3.0, -2.0), (0.0, 1e16), (10000000000000002.0, 10000000000000004.0)), 10000000000000004.0),
    (mi((-inf, -1e16), (-9999999999999998.0, 1.0), (2.0, inf)), -3.0),
    (mi((-inf, -1.7e308), (-1.6e308, 1.6e308), (1.7e308, inf)), -1.9999999999999992e+307),  # was inf
    (mi((-1.7e308, -1e308), (-9e307, 1.6e308), (1.7e308, 1.75e308)), inf),  # its exact length is past the doubles
    (mi((-inf, 0.1), (0.3, inf)), 0.1 - 0.3),  # two ends are one operation, already rounded once
    (mi((-inf, 1.5), (1.5, inf, False, False)), 0),  # two rays that meet are one piece: no end at all
    (mi((-inf, 1.5, True, False), (1.5, inf, False, True)), 0.0),
    (mi((0.0, inf)), 0.0),  # not -0.0
])
def test_size_length_of_float_ends(cuts, length):
    """IV-80: a running sum rounded, or overflowed, at every step"""
    assert repr(size(cuts).length) == repr(length)


def test_adding_sizes_of_mixed_lengths():
    """IV-73: `Size + Size` had the same fault"""
    big = 10 ** 400
    assert (Size(0, 0.5, 0) + Size(0, Fraction(1, 3), 0)).length == _rounded_once([0.5, Fraction(1, 3)]) == 0.8333333333333334
    assert (Size(0, big, 1) + Size(1, -0.5, 2)) == Size(1, inf, 3)
    assert (Size(0, -inf, 0) + Size(0, big, 0)).length == -inf  # a float length that overflowed stays


def test_adding_sizes_that_overflowed_to_opposite_infinities():
    """IV-97: `inf + -inf` was nan. the exact lengths behind them add"""
    big = 1.7e308
    inside, outside = mi((-big, big)), complement(mi((-big, big)))
    assert size(inside) == Size(0, inf, 1) and size(outside) == Size(2, -inf, 0)
    for a, b in ((inside, outside), (outside, inside)):
        assert size(a) + size(b) == size(union(a, b))[:2] + (1,) == Size(2, 0.0, 1)
    wider = complement(mi((-big, 1.6e308)))
    assert (size(inside) + size(wider)).length == float(Fraction(big) - Fraction(1.6e308))
    # through a sum that overflowed itself, several pieces, a mixed one, and a copy
    assert (size(inside) + size(inside)) + (size(outside) + size(outside)) == Size(4, 0.0, 2)
    pieces_ = mi((-big, -1.0), (1.0, big))
    assert (size(pieces_) + size(outside)).length == -2.0
    mixed = mi((-10 ** 308, big), (Fraction(18 * 10 ** 307), Fraction(181, 10) * 10 ** 307))
    assert size(mixed).length == inf and math.isfinite((size(mixed) + size(outside)).length)
    assert pickle.loads(pickle.dumps(size(inside))) + copy.deepcopy(size(outside)) == Size(2, 0.0, 1)
    # one sign stays infinite, whatever finite is added, and a length made by hand has nothing behind it
    assert size(inside) + size(inside) == Size(0, inf, 2) and (size(inside) + Size(0, -big, 0)).length == inf
    assert math.isnan((Size(0, inf, 0) + Size(0, -inf, 0)).length)
    assert repr(size(inside)) == 'Size(rays=0, length=inf, points=1)' and type(size(inside).length * 2) is float


def test_size_is_lex_ordered():
    assert size(mi((0, inf, True, False))) > size(mi((0, 10 ** 9)))
    assert size(mi((0, 1))) > size(mi((0, 1, True, False))) > size(mi((0, 1, False, False)))


# A TIE GOES TO THE EXACT TYPE (D32)

# each number in an exact and a float form, so equal cuts of different types are common
tie_values = st.sampled_from([-inf, -2, -2.0, -1, -1.0, 0, 0.0, Fraction(1, 2), 0.5, 1, 1.0, 3, 3.0, inf])
tie_cut_tuples = cut_tuples(values=tie_values)


def types(cuts):
    return [type(cut.value) for cut in cuts]


def exact_where_tied(result, *operands) -> bool:
    """no cut of `result` is a float where an operand has an equal exact cut, and no point mixes the two"""
    exact = [cut for cuts in operands for cut in cuts if type(cut.value) is not float]
    return (all(type(cut.value) is not float or cut not in exact for cut in result)
            and all(type(lo) is type(hi) for lo, _, hi, _ in pieces(result) if lo == hi))


@given(tie_cut_tuples, tie_cut_tuples)
@example(mi((-1, 1.0)), mi((-1.0, 1)))
@example(mi((0.0, 1)), mi((0, inf)))
@example(mi((1, 2, True, False), (2.0, 3, False, True)), EMPTY)
def test_a_tie_goes_to_the_exact_cut(a, b):
    """
    the owner, D32 (2026-10-08): where union, intersection or normalization meets two cuts of equal value and
    different type, the exact one is kept. `M(-1, 1.0) | M(-1.0, 1)` was `[-1, 1.0]` and swapped `[-1.0, 1]`: the
    order decided. so every result is the same set in the same types whatever the operands' order, a cut equal to
    an exact cut of an operand is exact, and a point is never one exact and one float cut
    """
    for op in (union, intersection, symmetric_difference):
        result = op(a, b)
        assert result == op(b, a) and types(result) == types(op(b, a))
        assert exact_where_tied(result, a, b), (op.__name__, result)
    assert exact_where_tied(difference(a, b), a, b)
    assert exact_where_tied(complement(a), a)


@given(tie_cut_tuples, tie_cut_tuples)
@example(mi((-1.0, 2.0)), mi((-1, 1)))
@example(mi((-1.0000000000000002, -1.0)), mi((-1, 1)))
def test_restrict_keeps_the_operands_own_cuts(a, region):
    """
    `restrict`, the library's clip of an operand to a region: the set `a ∩ region`, each cut `a` has in `a`'s
    type, a cut only the region has in the region's, and a point of two types exact (D32: an end the user gave
    stays theirs, `acos([-1.0])` is the float `[3.141592653589793]`; a clip point is the region's, exact)
    """
    result = restrict(a, region)
    assert result == intersection(a, region) and is_valid(result)
    own = {cut: type(cut.value) for cut in a}  # Cut(1.0, s) == Cut(1, s), and they hash alike
    points = {cut for lo, hi in zip(result[::2], result[1::2]) if lo.value == hi.value for cut in (lo, hi)}
    for cut in result:
        if cut in own and cut not in points:  # a point of two types is exact, whoever's cuts made it
            assert type(cut.value) is own[cut], (a, region, result)


@pytest.mark.parametrize('pieces_, expected', [
    ([(-1, 1.0), (-1.0, 1)], (below(-1), above(1))),
    ([(-1.0, 1), (-1, 1.0)], (below(-1), above(1))),
    ([(0.0, 0)], (below(0), above(0))),  # one number: the exact point
    ([(0.0, 1), (0, 0)], (below(0), above(1))),
    ([(1, 2.0, True, False), (2, 3)], (below(1), above(3))),  # tiling: the cut goes, nothing to type
    ([(1, 2, True, False), (2.0, 3, False, True)], (below(1), below(2), above(2.0), above(3))),  # different cuts
    # a point of two types is the exact point before it is merged (IV-78): each end below was a float
    ([(-4, 2.0), (2, 2.0)], (below(-4), above(2))),
    ([(0.0, 2.0, True, False), (2, 2.0)], (below(0.0), above(2))),
    ([(0.0, 2.0), (2.0, 2)], (below(0.0), above(2))),
    ([(2.0, 2.0), (2.0, 2)], (below(2), above(2))),
    ([(2.0, 3.0), (2.0, 2)], (below(2), above(3.0))),
])
def test_normalize_tie_table(pieces_, expected):
    for given_ in (pieces_, pieces_[::-1]):
        result = normalize(piece(*p) for p in given_)
        assert result == expected and types(result) == types(expected)


@given(st.lists(st.tuples(tie_values, tie_values, st.booleans(), st.booleans()), max_size=5))
@example([(-4, 2.0, True, True), (2, 2.0, True, True)])
@example([(0.0, 2.0, True, False), (2, 2.0, True, True)])
def test_normalize_in_one_pass_types_each_end_as_the_unions_one_by_one(ends):
    """IV-78: `parse('[-4, 2.0] | [2, 2.0]')` was `[-4, 2.0]`, the union of the two sets `[-4, 2]`. a cut of the
    result is exact iff a piece has it as an exact cut, or is a point there with one exact cut"""
    ps = [piece(*sorted((lo, hi)), lo_closed, hi_closed) for lo, hi, lo_closed, hi_closed in ends]
    result, one_by_one = normalize(ps), EMPTY
    for p in ps:
        one_by_one = union(one_by_one, normalize([p]))
    assert is_valid(result) and result == one_by_one and types(result) == types(one_by_one)
    exact = {cut for start, end in ps if start < end for cut in (start, end)
             if type(cut.value) is not float
             or start.value == end.value and not type(start.value) is type(end.value) is float}
    assert [type(cut.value) is not float for cut in result] == [cut in exact for cut in result]


@pytest.mark.parametrize('s, text', [
    (Size(0, 0, 0), 'Size(rays=0, length=0, points=0)'),
    (Size(1, -1, 0), 'Size(rays=1, length=-1, points=0)'),
    (Size(0, Fraction(1, 3), 1), 'Size(rays=0, length=Fraction(1, 3), points=1)'),
    (Size(2, 0.1, -1), 'Size(rays=2, length=0.1, points=-1)'),
    (Size(0, inf, 1), 'Size(rays=0, length=inf, points=1)'),
])
def test_size_repr_is_the_named_tuples(s, text):
    assert repr(s) == str(s) == f'{s}' == text
    assert eval(repr(s), {'Size': Size, 'Fraction': Fraction, 'inf': inf}) == s


@pytest.mark.parametrize('length', [10 ** 5000, -(10 ** 5000), Fraction(1, 10 ** 5000), Fraction(10 ** 5000, 3)],
                         ids=['int', 'negative', 'denominator', 'numerator'])
def test_size_repr_past_the_int_str_limit(length):
    """an int part python will not write in decimal is in hex, so `repr` neither raises nor loses it (IV-77)"""
    s = Size(0, length, 1)
    assert repr(s).startswith('Size(rays=0, length=') and '0x' in repr(s)
    assert eval(repr(s), {'Size': Size, 'Fraction': Fraction}) == s


def test_reversed_piece_names_a_huge_end_shortened():
    """python's own `Exceeds the limit (4300 digits)` hid the reason (IV-77); an ordinary end reads as before"""
    with pytest.raises(ValueError, match=r'^interval start 0x31e2\w+\.\.\.0000000000 is after end 0$'):
        piece(10 ** 5000, 0)
    with pytest.raises(ValueError, match=r'^interval start Fraction\(1, 3\) is after end 0\.25$'):
        piece(Fraction(1, 3), 0.25)


def test_a_piece_with_an_end_that_is_no_number_is_a_type_error_beside_a_nan():
    """whichever end the nan is (IV-78): `(nan, 'a')` was the nan's ValueError, `('a', nan)` a TypeError"""
    for ends in ((math.nan, 'a'), ('a', math.nan), (math.nan, None), (math.nan, True)):
        with pytest.raises(TypeError, match='expected a real number'):
            piece(*ends)
    for ends in ((math.nan, 1), (1, math.nan), (math.nan, math.nan)):
        with pytest.raises(ValueError, match='nan is not a point'):
            piece(*ends)
