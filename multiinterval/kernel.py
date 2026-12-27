"""
set algebra over cut tuples

a cut tuple is an immutable, even-length, strictly increasing tuple of `Cut`s, read in pairs as
`(start, end)` pieces. every function here takes and returns cut tuples; only the class file knows
the class. a piece is non-empty iff `start < end`, and two pieces merge iff
`next.start <= current.end` -- there is no distance rule, because equal cuts are the same boundary.
"""
import contextlib
import math
from bisect import bisect_right
from fractions import Fraction
from itertools import groupby
from itertools import zip_longest
from typing import Any
from typing import Callable
from typing import Iterable
from typing import Iterator
from typing import List
from typing import NamedTuple
from typing import Tuple
from typing import Union

from multiinterval.cuts import Cut
from multiinterval.cuts import Value
from multiinterval.cuts import _value_repr
from multiinterval.cuts import above
from multiinterval.cuts import as_end
from multiinterval.cuts import as_start
from multiinterval.cuts import below
from multiinterval.cuts import end_cut
from multiinterval.cuts import flag
from multiinterval.cuts import shown
from multiinterval.cuts import start_cut

Cuts = Tuple[Cut, ...]
Pair = Tuple[Cut, Cut]

EMPTY: Cuts = ()
REALS: Cuts = (below(-math.inf), above(math.inf))  # [-inf, inf]


# CONSTRUCTION

def piece(lo: Value, hi: Value, lo_closed: bool = True, hi_closed: bool = True) -> Pair:
    """
    the cut pair for one piece; reversed values and a nan are a ValueError, `[1, 1)` is an (empty) pair. an end
    that is no number is a TypeError, also beside a nan

    >>> piece(1, 2, hi_closed=False)
    (Cut(1, Side.BELOW), Cut(2, Side.BELOW))
    """
    try:
        start = start_cut(lo, lo_closed)
    except ValueError:  # `lo` is nan
        with contextlib.suppress(ValueError):
            end_cut(hi, hi_closed)
        raise
    end = end_cut(hi, hi_closed)
    if start.value > end.value:
        raise ValueError(f'interval start {shown(lo)} is after end {shown(hi)}')
    return start, end


def checked_piece(lo: Any, hi: Any, lo_closed: bool = True, hi_closed: bool = True) -> Pair:
    """`piece` for flags a user passed: each a bool, else a TypeError (`cuts.flag`)"""
    return piece(lo, hi, flag(lo_closed, 'lo_closed'), flag(hi_closed, 'hi_closed'))


def normalize(pairs: Iterable[Pair]) -> Cuts:
    """
    sort, drop empty pieces, merge pieces that overlap or tile exactly

    a tie goes to the exact type (D32): where two pieces end at equal cuts, one an exact value and one a float
    of the same number, the exact cut is kept, whichever came first; and a point whose two cuts are one
    exact and one float is the exact point

    >>> normalize([piece(-1, 1.0), piece(-1.0, 1)]) == normalize([piece(-1.0, 1), piece(-1, 1.0)])
    True
    >>> normalize([piece(-1.0, 1), piece(-1, 1.0)])
    (Cut(-1, Side.BELOW), Cut(1, Side.ABOVE))
    >>> normalize([piece(0.0, 0)])
    (Cut(0, Side.BELOW), Cut(0, Side.ABOVE))
    >>> normalize([piece(-4, 2.0), piece(2, 2.0)])  # the second is the exact point 2, before it is merged
    (Cut(-4, Side.BELOW), Cut(2, Side.ABOVE))
    """
    # the hot path of every operation: a cut's value is read as `cut[0]`, and a type is compared before a value
    # (a tie costs about 1.2x the plain sweep's time, measured 2026-10-08)
    out: List[Cut] = []
    first = last = None  # the piece being merged into, its cuts not in `out` yet
    for start, end in sorted(pairs):
        if start >= end:
            continue
        if type(start[0]) is not type(end[0]) and start[0] == end[0] and float in (type(start[0]), type(end[0])):
            start, end = _exact_point(start, end)  # before the merge, which may keep only one of its cuts (IV-78)
        if last is None or first is None:
            first, last = start, end
        elif start <= last:
            if end > last or type(last[0]) is float and type(end[0]) is not float and end == last:
                last = end
            if type(first[0]) is float and type(start[0]) is not float and start == first:
                first = start
        else:
            out.append(first)
            out.append(last)
            first, last = start, end
    if first is not None and last is not None:
        out.append(first)
        out.append(last)
    return tuple(out)


def _exact_point(start: Cut, end: Cut) -> Pair:
    """a point's two cuts, of one number in two types, as the exact point's (D32)"""
    value = end[0] if type(start[0]) is float else start[0]
    return below(value), above(value)


def _exact_points(out: list) -> Cuts:
    """the cut list as a tuple, each point piece of an exact and a float cut made the exact point (D32)"""
    for i in range(0, len(out), 2):
        start, end = out[i], out[i + 1]
        if type(start[0]) is not type(end[0]) and start[0] == end[0]:
            out[i], out[i + 1] = _exact_point(start, end)
    return tuple(out)


def pairs(cuts: Iterable[Cut]) -> Iterator[Pair]:
    """the `(start, end)` cut pairs of a cut tuple"""
    it = iter(cuts)
    return zip(it, it)


def pieces(cuts: Cuts) -> Iterator[Tuple[Value, bool, Value, bool]]:
    """each piece as `(lo, lo_closed, hi, hi_closed)`"""
    for start, end in pairs(cuts):
        yield (*as_start(start), *as_end(end))


def is_valid(cuts: Any) -> bool:
    """
    the representation invariant: a tuple of Cuts, even length, strictly increasing, and no point whose
    two cuts are one exact and one float value of the same number (`normalize` makes it the exact point, D32)

    >>> is_valid((below(2.0), above(2))), is_valid((below(2.0), above(3)))
    (False, True)
    """
    return (isinstance(cuts, tuple)
            and len(cuts) % 2 == 0
            and all(isinstance(cut, Cut) for cut in cuts)
            and all(a < b for a, b in zip(cuts, cuts[1:]))
            and all((type(lo.value) is float) == (type(hi.value) is float)
                    for lo, hi in pairs(cuts) if lo.value == hi.value))


class Builder:
    """
    incremental construction: collect pieces, then sort and sweep once in `build()`

    (compare.py measured one timsort-and-sweep at the end to be the cheap way to build in bulk)
    """
    __slots__ = ('_pairs',)

    def __init__(self) -> None:
        self._pairs: List[Pair] = []

    def add_piece(self, lo: Any, hi: Any, lo_closed: bool = True, hi_closed: bool = True) -> 'Builder':
        """add one piece from `lo` to `hi`; returns self"""
        self._pairs.append(checked_piece(lo, hi, lo_closed, hi_closed))
        return self

    def add_point(self, value: Any) -> 'Builder':
        """add the point `value`; returns self"""
        return self.add_piece(value, value)

    def add(self, cuts: Cuts) -> 'Builder':
        """add every piece of a cut tuple; returns self"""
        self._pairs.extend(pairs(cuts))
        return self

    def build(self) -> Cuts:
        """the union of everything added, as a cut tuple"""
        return normalize(self._pairs)


# SET ALGEBRA

def sweep(cut_tuples: Iterable[Cuts], keep: Callable[[int], bool], first_wins: bool = False) -> Cuts:
    """
    the points covered by a number of the operands for which `keep(number)` is true

    every operand must be normalized, so each covers a point at most once. between two consecutive
    distinct cuts there is always at least one point (even between `(v, BELOW)` and `(v, ABOVE)`:
    the point v), so the depth after each group of equal cuts is the depth of a real region. of a group
    of equal cuts, an exact one is kept over a float of the same number (D32), or with `first_wins` the
    first operand's (`restrict`)

    >>> intersection(normalize([piece(0.0, 1)]), normalize([piece(0, math.inf)]))
    (Cut(0, Side.BELOW), Cut(1, Side.ABOVE))
    """
    events = []
    for i, cuts in enumerate(cut_tuples):
        mine = first_wins and i == 0
        for start, end in pairs(cuts):
            events.append((start, 1, mine))
            events.append((end, -1, mine))
    events.sort()

    out: List[Cut] = []
    depth = 0
    inside = keep(0)
    if inside:
        out.append(REALS[0])
    for cut, group in groupby(events, key=lambda event: event[0]):
        own = None
        for other, delta, mine in group:
            depth += delta
            if mine:
                own = other
            elif type(cut[0]) is float and type(other[0]) is not float:  # of two equal cuts, the exact one (D32)
                cut = other
        if own is not None:
            cut = own
        if keep(depth) != inside:
            inside = not inside
            out.append(cut)
    if inside:
        out.append(REALS[1])
    return normalize(pairs(out))


def overlap_count(cut_tuples: Iterable[Cuts], n: int) -> Cuts:
    """points covered by at least `n` operands (v1's `merge(n_overlaps=)`)"""
    if n < 1:
        raise ValueError(n)
    return sweep(cut_tuples, lambda depth: depth >= n)


def union(*cut_tuples: Cuts) -> Cuts:
    return normalize(pair for cuts in cut_tuples for pair in pairs(cuts))


def intersection(first: Cuts, *others: Cuts) -> Cuts:
    n = 1 + len(others)
    return sweep((first, *others), lambda depth: depth == n)


def restrict(a: Cuts, region: Cuts) -> Cuts:
    """
    `a ∩ region` where a cut `a` already has keeps its type: the library's clip of an operand to a domain or a
    part of the line (a constant of exact cuts). the clip point a region adds is the region's, exact, and a
    point of an exact and a float cut is exact, as in `intersection` (D32: `acos` clips
    `[-1.0000000000000002, -1.0]` to the exact point -1); an end the operand has stays its own (`[-1.0]` stays
    the float point, so `acos` of it is `[3.141592653589793]` to nearest)

    >>> unit = normalize([piece(-1, 1)])
    >>> restrict(normalize([piece(-1.0, 2.0)]), unit), intersection(normalize([piece(-1.0, 2.0)]), unit)
    ((Cut(-1.0, Side.BELOW), Cut(1, Side.ABOVE)), (Cut(-1, Side.BELOW), Cut(1, Side.ABOVE)))
    >>> restrict(normalize([piece(-1.0000000000000002, -1.0)]), unit)
    (Cut(-1, Side.BELOW), Cut(-1, Side.ABOVE))
    """
    return sweep((a, region), lambda depth: depth == 2, first_wins=True)


def symmetric_difference(*cut_tuples: Cuts) -> Cuts:
    """points covered by an odd number of operands"""
    return sweep(cut_tuples, lambda depth: depth % 2 == 1)


def complement(cuts: Cuts) -> Cuts:
    """
    prepend `[-inf`, append `inf]` and re-pair with the roles shifted: every start becomes an end
    and vice versa. pairs that come out empty (`start >= end`) drop out
    """
    shifted = (REALS[0], *cuts, REALS[1])
    return _exact_points([cut for start, end in pairs(shifted) if start < end for cut in (start, end)])


def difference(minuend: Cuts, *subtrahends: Cuts) -> Cuts:
    return intersection(minuend, complement(union(*subtrahends)))


# MEMBERSHIP

def contains_point(cuts: Cuts, value: Value) -> bool:
    """
    the point lies between `below(value)` and `above(value)`, and no cut can fall strictly between
    those two, so it is inside iff an odd number of cuts are at or before `below(value)`
    """
    return bisect_right(cuts, below(value)) % 2 == 1


def is_subset(inner: Cuts, outer: Cuts) -> bool:
    return intersection(inner, outer) == inner


def hull(cuts: Cuts) -> Cuts:
    return (cuts[0], cuts[-1]) if cuts else EMPTY


def interior(cuts: Cuts) -> Cuts:
    """
    every end opened, the infinite ones too: the interior in the topology of the reals. a
    degenerate piece drops out, and so does a closed end at ±inf, a point with no neighbourhood of
    reals. pieces stay apart, since a normalized tuple has a missing point between any two

    >>> interior(normalize([piece(0, 1), piece(2, 2), piece(3, math.inf)]))
    (Cut(0, Side.ABOVE), Cut(1, Side.BELOW), Cut(3, Side.ABOVE), Cut(inf, Side.BELOW))
    """
    return tuple(cut for start, end in pairs(cuts) if start.value < end.value
                 for cut in (above(start.value), below(end.value)))


# SIZE

class _PastDoubles(float):
    """
    a `Size`'s length that overflowed: the inf or -inf it is as a double, and `exact`, what was rounded to it, so that two
    of opposite signs still add (`_sum_past_doubles`). its own arithmetic is float's, and gives plain floats
    """
    exact: Fraction


def _past_doubles(rounded: float, exact: Fraction) -> float:
    length = _PastDoubles(rounded)
    length.exact = exact
    return length


class Size(NamedTuple):
    """
    a lex-ordered size: `rays` infinite rays, then `length`, then `points` extra endpoints

    think of it as `ω·rays + length + ε·points`. the baseline is a half-open piece, which has
    exactly its length; each closed endpoint adds half a point and each open one removes half, so
    `[1]` is 1 point, `[1, 2)` is `1`, `[1, 2]` is `1 + 1pt` and `(1, 2)` is `1 - 1pt`. a ray
    counts from the origin, so its length is the finite remainder and may be negative:
    `(1, inf]` is `Size(1, -1, 0)`.

    `+` is componentwise, so disjoint sets add: `size(A) + size(B) == size(A | B)`, up to rounding where a
    length is a float, since each is rounded once. a float length past the doubles is `inf` or `-inf`, and stays it
    whatever finite length is added; one of each sign add up to the finite length that the two really have
    """
    rays: int
    length: Union[int, Fraction, float]
    points: int

    def __repr__(self) -> str:
        """`Size(rays=..., length=..., points=...)`"""
        # NamedTuple's own, but for a length past python's int-str limit, in hex (its own raises there)
        return f'{type(self).__name__}(rays={self.rays!r}, length={_value_repr(self.length)}, points={self.points!r})'

    def __add__(self, other: Any) -> 'Size':
        """componentwise, so disjoint sets add: `size(A) + size(B) == size(A | B)`, up to rounding where a length is a float"""
        if not isinstance(other, Size):
            return NotImplemented
        a, b = self.length, other.length
        length = a + b if isinstance(a, float) is isinstance(b, float) else _mixed_sum((a, b))
        if isinstance(length, float) and not math.isfinite(length):
            length = _sum_past_doubles(a, b, length)
        return Size(self.rays + other.rays, length, self.points + other.points)


def _mixed_sum(numbers: Iterable[Value]) -> Value:
    """
    the exact sum of floats and exact numbers, rounded once to nearest: python's own `+` would round the exact
    ones first, and raise OverflowError for one past the doubles
    """
    numbers = list(numbers)
    overflowed = [v for v in numbers if isinstance(v, float) and not math.isfinite(v)]
    if overflowed:  # the float length past the doubles of a `Size`, beside an exact one, which does not move it
        return sum(overflowed)
    exact = sum((Fraction(v) for v in numbers), Fraction(0))
    try:
        return float(exact) + 0.0  # no -0.0
    except OverflowError:
        return math.inf if exact > 0 else -math.inf


def _sum_past_doubles(a: Value, b: Value, length: float) -> float:
    """
    the sum of two lengths of a `Size` where python's own is `length`, not a finite double: inf or -inf, or nan for two
    that overflowed to opposite signs, whose exact values are added instead (nan if a `Size` made by hand has none)
    """
    exact = Fraction(0)
    for v in (a, b):
        if isinstance(v, _PastDoubles):
            exact += v.exact
        elif isinstance(v, float) and not math.isfinite(v):
            return length
        else:
            exact += Fraction(v)
    rounded = float(_mixed_sum([exact])) if math.isnan(length) else length
    return rounded if math.isfinite(rounded) else _past_doubles(rounded, exact)


def _float_sum(numbers: List[Any]) -> float:
    """`_mixed_sum` of finite floats alone, about a hundred times as fast"""
    try:
        return math.fsum(numbers) + 0.0  # correctly rounded; no -0.0
    except OverflowError:  # a partial sum left the doubles; the whole one may be back in them
        return float(_mixed_sum(numbers))


def size(cuts: Cuts) -> Size:
    """
    see `Size`; a length with a float end in it is a float, the exact length rounded once to nearest

    >>> size(normalize([piece(0.5, Fraction(5, 3)), piece(2, Fraction(7, 3))]))
    Size(rays=0, length=1.5, points=2)
    >>> size(normalize([piece(-8.9, 4.3), piece(5.1, 5.8), piece(7.0, 8.2)]))  # a running sum gives 15.099999999999998
    Size(rays=0, length=15.1, points=3)
    """
    rays = half_points = 0
    # the ends to measure: a ray (-inf, h] counts h, as (-inf, 0] minus (h, 0] or plus (0, h], and [l, inf) counts -l
    lows: List[Any] = []
    highs: List[Any] = []
    for lo, lo_closed, hi, hi_closed in pieces(cuts):
        half_points += (1 if lo_closed else -1) + (1 if hi_closed else -1)
        if lo == hi:
            continue
        if lo == -math.inf:
            rays += 1
        else:
            lows.append(lo)
        if hi == math.inf:
            rays += 1
        else:
            highs.append(hi)
    assert half_points % 2 == 0
    length: Value
    if len(lows) == 1 == len(highs) and (type(lows[0]) is float) is (type(highs[0]) is float):
        length = highs[0] - lows[0]  # one piece, or two rays: one operation, so rounded once at most
        if isinstance(length, float) and not math.isfinite(length):
            length = _past_doubles(length, Fraction(highs[0]) - Fraction(lows[0]))
        return Size(rays, length, half_points // 2)
    kinds = {*map(type, lows), *map(type, highs)}  # a `Cut` holds plain ints, Fractions and floats
    if float not in kinds:
        # piece by piece: the denominators that the two ends of a piece share cancel before they multiply up
        length = sum(hi - lo for hi, lo in zip_longest(highs, lows, fillvalue=0))
    else:
        ends = highs + [-v for v in lows]
        length = (_float_sum if kinds == {float} else _mixed_sum)(ends)
        if isinstance(length, float) and not math.isfinite(length):
            length = _past_doubles(length, sum(map(Fraction, ends), Fraction(0)))
    return Size(rays, length, half_points // 2)
