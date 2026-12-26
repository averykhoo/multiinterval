"""
modulo, floor and floor division over cut tuples

`mod(A, B)` is the set of values `x mod y = x - y * floor(x / y)` over x in A and y in B: python's
floor-mod, so a result has the divisor's sign. every endpoint is closed iff attained. pointwise, with
±inf as ordinary points (D8):

* `±inf mod y` has no value (python gives nan), and neither has `x mod 0`. an operand that loses
  points this way emits one `DomainClippedWarning`
* a finite `x mod inf` is x for x >= 0 and inf for x < 0; `x mod -inf` is x for x <= 0 and -inf for
  x > 0. these are python's values, and the limits along the box (`-3 mod y = y - 3` for y >= 3)

one rule is behind both, and behind `//` below: at an infinite operand, a pair's value is the limit of
the values of its finite neighbours, and a pair with no limit has no value (`inf mod y` oscillates).
python agrees except where its float arithmetic gives nan for a limit that exists (`inf // 3`).

the algorithm is the far-edge one derived in `references/modulo-derivations/claude-fable/`:

1. split the dividend at 0 (0 in both halves) and drop 0 from the divisor, so every box of one
   dividend piece and one divisor piece lies in one closed quadrant. a box with a negative divisor is
   the antipodal image of one with a positive divisor: `(-x) mod (-y) = -(x mod y)`
2. locate the box's image with every end treated closed. the image of a box is the image of its two
   edges furthest from the origin (right and top for a dividend >= 0, left and top for a dividend
   <= 0), and each edge is an interval-mod-scalar or scalar-mod-interval primitive in closed form
3. close each end of each located piece iff some point of the box attains it, by an exact test that
   costs O(1) whatever the operands' size; a degenerate piece whose value is not attained is dropped.
   ends are decided per located piece, before the union, so an unattained value where two pieces
   meet stays a hole
4. union the boxes and normalize

finite values are computed exactly (a float as the Fraction it denotes). a float operand makes the result float,
rounded once at the end (to nearest, or outward with `outward=True`), and a rounded closed end stays closed; to
nearest, an open one is closed where its double is in the exact result (D-175). with operands that mix floats and
exact ends, only an end whose value was computed from a float end is rounded (IV-62): `[1/7, 0.25] % 3/7` is `[1/7,
0.25]`, and `[0, 5.5] % 3/7` is `[0.0, 3/7)`: a value computed from exact ends alone stays exact, and the 0 a box
reaches is a float if the box has a float end (python's `0 % 2.5` is `0.0`). to nearest the value at two closed ends
lies in the result, exact if both are (IV-83): `[34/25, 1.7] % [5/2, 3.0]` is `[34/25, 1.7]`. an isolated exact
point is that number alone, without python's double of it (D-150). to nearest the result has a gap only where the
exact one has: such a mix gives one piece per piece of the exact result (IV-68), and all-float operands round each
box's piece, then join the pieces that one piece of the exact result gave (IV-72). `//` likewise keeps an integer an
exact quotient end gives. to nearest the ends are the exact result's, rounded, and an open one is closed only where
its double is in that result: an answer python rounds onto an end that stays open is outside, a closed end's own too
(IV-93; `MultiInterval.__mod__`).

`floor` enumerates the integers a set holds, up to `FLOOR_ENUMERATION_CAP` of them; above that, or
for an unbounded piece, it returns their hull with a `HullWarning` (`multiinterval.steps`, which also has
ceil, trunc, round and sign).

`floordiv` is `floor(div(A, B))` over the finite divisors, so it follows `div` at a zero divisor
(`[1] // [0, 1]` holds inf) and gives `inf // 3` = inf where python gives nan. an infinite divisor
takes the limit instead, as python does: `x // inf` is -1 for x < 0 and 0 for x >= 0, `x // -inf` is -1
for x > 0 and 0 for x <= 0. **so `//` is not `floor(div)` at an infinite divisor**: `-5 / inf` is 0, a
point with no side, and `floor([-5] / [inf])` is `[0]`, while `[-5] // [inf]` is `[-1]`, the limit of
`floor(-5 / y)` = -1 as y grows. the limit is what keeps the infinite point continuous with its
neighbours (`[-5] // [1, inf]` = `[-5] // [1, inf)`, where floor(div) would add a stray 0) and keeps
`divmod(-5, inf)` = `(-1, inf)`, both parts limits of the same finite pairs. it is the `1/[0]` story
again: the direction a value was approached from is lost at a degenerate point, here the 0 of
`-5 / inf`. `x = q * y + r` itself cannot hold at y = inf (`-1 * inf + inf` has no value).
`divmod` is the pair of the two sets, which does not remember which quotient went with which remainder.

>>> from multiinterval.fmt import format_cuts, parse
>>> format_cuts(mod(parse('[12, 37/2]'), parse('[15/2]')))
'{ [0, 7/2] , [9/2, 15/2) }'
>>> format_cuts(mod(parse('[3, 7]'), parse('{ [4] , [5] }')))
'[0, 5)'
>>> format_cuts(mod(parse('[-7, -3]'), parse('[2, 5]')))
'[0, 5)'
>>> format_cuts(floor(parse('[1, 2)')))
'[1]'
"""
import math
from bisect import bisect_right
from fractions import Fraction
from itertools import product
from typing import Any
from typing import Callable
from typing import List
from typing import Set
from typing import Tuple

from multiinterval import kernel
from multiinterval import ops
from multiinterval import periodic
from multiinterval import steps
from multiinterval.applicator import is_infinite
from multiinterval.applicator import named_by
from multiinterval.applicator import split_pieces
from multiinterval.applicator import warn
from multiinterval.cuts import Cut
from multiinterval.cuts import Side
from multiinterval.cuts import Value
from multiinterval.errors import DomainClippedWarning
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.kernel import Cuts
from multiinterval.kernel import Pair
from multiinterval.applicator import silenced
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import float_cuts
from multiinterval.rounding import has_finite_float
from multiinterval.rounding import is_float
from multiinterval.rounding import round_piece
from multiinterval.rounding import round_rational
from multiinterval.steps import RULES

INF = math.inf

Piece = Tuple[Value, bool, Value, bool]
Span = Tuple[Value, Value]  # a located piece, both ends treated closed

FLOOR_ENUMERATION_CAP = steps.ENUMERATION_CAP

_FINITE: Cuts = kernel.normalize([kernel.piece(-INF, INF, False, False)])
_NONZERO: Cuts = kernel.complement(kernel.normalize([kernel.piece(0, 0)]))
_POSITIVE: Piece = (0, False, INF, False)


# MOD

@named_by('%')
def mod(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    """
    `{x mod y : x in a, y in b}`; see the module docstring

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(mod(parse('[3, 8]'), parse('[8, 12]')))  # 8 mod 8 is 0
    '{ [0] , [3, 8] }'
    >>> format_cuts(mod(parse('[3, 8]'), parse('(8, 12]')))
    '[3, 8]'
    >>> format_cuts(mod(parse('[1, 2]'), parse('(3, 4)')))
    '[1, 2]'
    >>> format_cuts(mod(parse('[-3]'), parse('[inf]')))
    '[inf]'
    """
    if not a or not b:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='%')
        return kernel.EMPTY
    dividend = kernel.restrict(a, _FINITE)
    divisor = kernel.restrict(b, _NONZERO)
    if dividend != a:
        warn(DomainClippedWarning, '±inf mod y has no value, so the dividend\'s infinite points were dropped', op='%')
    if divisor != b:
        warn(DomainClippedWarning, 'x mod 0 has no value, so 0 was dropped from the divisor', op='%')
    rounded = has_finite_float(a) or has_finite_float(b)
    per_end = rounded and ops.mixed(a, b)  # IV-62: only the ends a float end reached are rounded
    exact = _tagged if per_end else _exact
    dividend_pieces = [exact(p) for p in kernel.pieces(dividend)]
    ys = [exact(p) for p in kernel.pieces(divisor)]
    if periodic.EARLY_EXIT and not rounded and len(dividend_pieces) > 1 and len(ys) == 1 and ys[0][0] == ys[0][2] and not is_infinite(ys[0][0]):
        return _mod_by_scalar(dividend_pieces, ys[0])
    xs = split_pieces(dividend_pieces, (0,))
    boxes: List[Tuple[Piece, bool]] = []
    for x, y in product(xs, ys):
        # the 0 a box reaches is no operand's value: float if the box has a float end, as python's `0 % 2.5` is
        box_float = per_end and any(isinstance(v, _FromFloat) for v in (x[0], x[2], y[0], y[2]))
        boxes.extend((p, box_float) for p in _box(x, y))
    # an exact corner beats a float one of the same value (D31), across boxes too (IV-69): `{-5/2, 0.5} % -1/3` is
    # -1/6 from both, the point [-1/6], not -1/6 beside the rounded -0.16666666666666666
    exact_values = {v for p, _ in boxes for v in (p[0], p[2])
                    if per_end and not isinstance(v, _FromFloat) and v != 0 and not is_infinite(v)}
    if per_end and not outward:
        corners = _remainders(dividend, divisor)
        # a box can locate an end by the divisor's float end where an exact end gives the same value (quotient 0):
        # `[34/25, 1.7] % [5/2, 3.0]` starts at 34/25 % 5/2, exact (IV-83). an open corner counts too: where `x % y`
        # is not 0, x / y is no integer, so % is continuous there and the value is a limit
        exact_values |= {v for v, _, from_float, _ in corners if not from_float and v != 0}
        return _nearest_union(boxes, exact_values, corners)
    out = []
    for p, box_float in boxes:
        lo, lo_closed, hi, hi_closed = (_round_tagged(p, outward, box_float, exact_values) if per_end
                                        else round_piece(p, outward) if rounded else p)
        out.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    result = kernel.normalize(out)
    if rounded and not outward and len(result) > 2 and ops.touching(result):
        starts = result[::2]
        return ops.fill_false_gaps(result, [bisect_right(starts, start) - 1 for start, _ in out],
                                   [kernel.piece(lo, hi, lo_closed, hi_closed)
                                    for (lo, lo_closed, hi, hi_closed), _ in boxes])
    return result


def _remainders(a: Cuts, b: Cuts) -> List[ops.Corner]:
    """
    `x % y` at each finite end of a's pieces with each one of b's (which holds no 0), computed exactly. below a piece of
    b that runs to infinity, x is its own remainder whatever y is, so an exact x stays exact beside a float y (IV-69);
    with a bounded one the pair is python's `x % y`, a float if either is
    """
    xs = ops.finite_ends(a)
    out: List[ops.Corner] = []
    for pair in kernel.pairs(b):
        unbounded = is_infinite(pair[0].value) or is_infinite(pair[1].value)
        for (x, x_closed, x_float, _), (y, y_closed, y_float, _) in product(xs, ops.finite_ends(pair)):
            if y != 0:  # an open end of the divisor
                v = x % y
                out.append((v, x_closed and y_closed, x_float or (y_float and not (unbounded and v == x != 0)), 0))
    return out


def _nearest_union(boxes: List[Tuple[Piece, bool]], exact_values: Set[Any], corners: List[ops.Corner]) -> Cuts:
    """
    to nearest with floats and exact ends mixed: the boxes' exact union, each of its pieces rounded to one piece
    (IV-68). rounding each box before the union lost a point where two boxes overlap by less than an ulp:
    `(-2, 4e-257) % (-inf, -2)` is `(-2, 0)` from one box and `(-inf, -2 + 4e-257)` from the other, whose end
    rounds onto -2, open on both sides.

    an end of the union is kept or rounded as `_round_tagged` does it. a box's float end that rounds past it still
    counts, as python's own answers do: `[-1e-20, 5.0] % 3` is `[0.0, 3]`, since `-1e-20 % 3` is 3.0 to nearest.
    so does the value at a closed end of both operands, the closed `corners`, an exact one too (IV-83)
    """
    exact_zeros = set()  # the 0 cuts a box with no float end gives: exact, as (is a start, closed)
    exact = []
    rounded = []
    for p, box_float in boxes:
        lo, lo_closed, hi, hi_closed = p
        if not box_float:
            exact_zeros |= {(start, closed) for v, start, closed in ((lo, True, lo_closed), (hi, False, hi_closed)) if v == 0}
        exact.append(kernel.piece(_untagged(lo), _untagged(hi), lo_closed, hi_closed))
        lo, lo_closed, hi, hi_closed = _round_tagged(p, False, box_float, exact_values)
        rounded.append(kernel.piece(lo, hi, lo_closed, hi_closed))

    def keep(v: Value, start: bool, closed: bool) -> bool:
        return (start, closed) in exact_zeros if v == 0 else v in exact_values

    union = kernel.normalize(exact)
    starts = union[::2]
    out = []
    for pair in zip(starts, union[1::2]):
        low, high = ops.round_ends(pair, keep, outward=False)
        out.append((low, high))
    for (box_start, _), (box_low, box_high) in zip(exact, rounded):
        i = bisect_right(starts, box_start) - 1  # the union's piece this box lies in
        low, high = out[i]
        out[i] = _further(low, box_low, box_low < low), _further(high, box_high, box_high > high)
    near = ops.by_double(union, [corner for corner in corners if corner[1]])
    for i, (start, end) in enumerate(kernel.pairs(union)):
        if start.value != end.value or is_float(out[i][0].value):  # an exact point stays that one point (D-31)
            out[i] = _with_corners(start.value, end.value, out[i], near)
    return kernel.normalize(out)  # an open end at a solution is closed by `round_ends` above (D-175)


def _with_corners(lo: Value, hi: Value, rounded: Pair, near: ops.Near) -> Pair:
    """
    `rounded`, the piece `lo` to `hi` of the exact result as it was rounded, out to the corners in that piece. they are
    closed, so none of them is the number between two pieces, and none needs its side (`ops.Corner`)
    """
    starts, ends = ([corner for corner in near(v) if lo <= corner[0] <= hi] for v in (lo, hi))
    if not starts and not ends:
        return rounded
    low, high = rounded
    start, start_closed = ops.outer_end(lo, False, True, starts, found=(low.value, low.side is Side.BELOW))
    end, end_closed = ops.outer_end(hi, False, False, ends, found=(high.value, high.side is Side.ABOVE))
    return kernel.piece(start, end, start_closed, end_closed)


def _further(end: Cut, box_end: Cut, past: bool) -> Cut:
    """
    the union's rounded end, or a box's where that is further out (`past`): a float (or the infinity it overflowed
    to), or the same value closed. a box's own exact end inside the union is not an end of the result, but it shows that
    the union reaches past `end`'s value, which is then inside it: `end`, closed. where the two are one number, `end`
    keeps its own type: exact where the result's exact end is that number, a float where it only rounds to it (IV-72)
    """
    if past:
        if isinstance(box_end.value, float) and box_end.value != end.value:
            return box_end
        return Cut(end.value, Side.BELOW if box_end < end else Side.ABOVE)
    return end


def _mod_by_scalar(dividend_pieces: List[Piece], y: Piece) -> Cuts:
    """
    `x mod m` for a finite m != 0 and several exact dividend pieces, with the sorted early exit (`multiinterval.periodic`).
    the range is `[0, m)` for m > 0 and `(m, 0]` for m < 0, and a piece strictly wider than |m| holds every residue
    (an open piece of exactly |m| misses the residue of its ends, so the bound is strict). only exact operands (no float
    anywhere, `rounded` is False): a float result rounds each piece's ends and keeps their flags, so a skipped piece's
    rounded end could carry a flag the covering pieces' do not, and the union would differ. no piece of a scalar mod
    warns, so there is nothing to hold or drop. divmod keeps its quotient out of this: the quotient set needs every
    piece's integers, so no piece can be skipped for it, and `divmod_` calls `floordiv` unchanged and this for the remainder
    """
    m = y[0]
    full = (Fraction(0), True, m, False) if m > 0 else (m, False, Fraction(0), True)

    def mapped(p: Piece) -> List[Piece]:
        return [q for x in split_pieces([p], (0,)) for q in _box(x, y)]

    out, _, _ = periodic.sorted_early_exit(dividend_pieces, mapped, full, abs(m))
    return kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in out)


def _box(x: Piece, y: Piece) -> List[Piece]:
    """the image of one box: x on one side of 0 (or [0]), y on one side of 0 and not holding it"""
    if y[2] <= 0:  # 0 itself was dropped, so this piece is negative
        return [_negated(p) for p in _box(_negated(x), _negated(y))]
    out: List[Piece]
    if y[0] == INF:  # y is [inf]
        out = [x] if x[0] >= 0 else [(INF, True, INF, True)]
        if x[0] < 0 and x[2] == 0 and x[3]:
            out.append((0, True, 0, True))
        return out
    out = []
    for lo, hi in _shape(x, y):
        lo_closed, hi_closed = _attained(lo, x, y), _attained(hi, x, y)
        if lo < hi or (lo_closed and hi_closed):
            out.append((lo, lo_closed, hi, hi_closed))
    return out


# SHAPE: the image of a box with every end treated closed, y > 0

def _shape(x: Piece, y: Piece) -> List[Span]:
    x0, _, x1, _ = x
    y0, _, y1, _ = y
    if x0 >= 0:
        if x1 == INF:  # every residue below any y of B
            return [(0, y1)]
        return _interval_mod_scalar(x0, x1, y1) + _scalar_mod_interval_nonnegative(x1, y0, y1)
    if x0 == -INF:
        return [(0, y1)]
    return _interval_mod_scalar(x0, x1, y1) + _scalar_mod_interval_negative(x0, y0, y1)


def _interval_mod_scalar(x0: Any, x1: Any, m: Any) -> List[Span]:
    """`[x0, x1] mod m` for one-signed x and m > 0 (the top edge); m may be inf"""
    if m == INF:
        if x0 >= 0:
            return [(x0, x1)]
        head: List[Span] = [(INF, INF)]
        return head + ([(0, 0)] if x1 == 0 else [])
    n = math.floor(x1 / m) - math.floor(x0 / m)
    r0, r1 = _fmod(x0, m), _fmod(x1, m)
    if n == 0:
        return [(r0, r1)]
    if n == 1:
        return [(0, r1), (r0, m)]
    return [(0, m)]


def _scalar_mod_interval_nonnegative(c: Any, y0: Any, y1: Any) -> List[Span]:
    """
    `c mod [y0, y1]` for c >= 0 (the right edge). with a = floor(c / y1) and b = floor(c / y0) the
    quotient runs from a to b as y falls; each quotient k is one sector, where `c - k * y` rises from 0
    to `c / k` as y falls, so the sectors past the first two are covered by the one next to y1
    """
    if c == 0:
        return [(0, 0)]
    a = 0 if y1 == INF else math.floor(c / y1)
    b = INF if y0 == 0 else math.floor(c / y0)
    if a == b:
        return [(_fmod(c, y1), _fmod(c, y0))]
    right = (c, c) if a == 0 else (_fmod(c, y1), c / (a + 1))
    if b == a + 1:
        return [(0, _fmod(c, y0)), right]
    return [(0, c / (a + 2)), right]


def _scalar_mod_interval_negative(c: Any, y0: Any, y1: Any) -> List[Span]:
    """
    `c mod [y0, y1]` for c < 0 (the left edge). on the sector floor(c / y) = -m, `c + m * y` rises
    with y, from 0 at y = -c/m to `-c / (m - 1)` (unbounded for m = 1). with m_lo = -floor(c / y1)
    and m_hi = -floor(c / y0) the sector m_lo holds y1, the sector m_lo + 1 is the largest of the
    ones below it, and every sector below that gives a subset of it
    """
    m_lo = 1 if y1 == INF else -math.floor(c / y1)
    m_hi = INF if y0 == 0 else -math.floor(c / y0)
    top = _fmod(c, y1)
    if m_lo == m_hi:
        return [(_fmod(c, y0), top)]
    if m_hi == m_lo + 1:
        return [(0, top), (_fmod(c, y0), -c / m_lo)]
    return [(0, top), (0, -c / m_lo)]


def _fmod(x: Any, y: Any) -> Any:
    """x mod y for finite x and y > 0, exact; y may be inf"""
    if y == INF:
        return x if x >= 0 else INF
    return x - y * math.floor(x / y)


# ATTAINMENT: exact, y > 0

def _attained(v: Any, x: Piece, y: Piece) -> bool:
    """
    does some point of the box give v? with y > 0 that needs 0 <= v < y and `x = v + k * y` for an
    integer k: k = 0 is v in x, k >= 1 puts a multiple of y in `x - v`, k <= -1 one in `v - x`
    """
    y0, y0_closed, y1, y1_closed = y
    has_inf = y1 == INF and y1_closed
    if v == INF:
        return has_inf and x[0] < 0
    if v < 0:
        return False
    if has_inf and _contains(x, v):
        return True
    beyond = _meet((y0, y0_closed, y1, y1_closed and y1 != INF), (v, False, INF, False))
    if not _nonempty(beyond):
        return False
    if _contains(x, v):
        return True
    x0, x0_closed, x1, x1_closed = x
    return (_holds_multiple((x0 - v, x0_closed, x1 - v, x1_closed), beyond)
            or _holds_multiple((v - x1, x1_closed, v - x0, x0_closed), beyond))


def _holds_multiple(c: Piece, j: Piece) -> bool:
    """
    is `k * y` in c for some integer k >= 1 and y in j, where j is a non-empty piece of finite
    positive values? the k with `k * j` meeting c's hull run from ceil(inf c / sup j) to
    floor(sup c / inf j), and any k strictly between those two meets c's interior, so only the two
    ends need an exact check
    """
    c = _meet(c, _POSITIVE)
    if not _nonempty(c):
        return False
    c0, _, c1, _ = c
    j0, j0_closed, j1, j1_closed = j
    if j0 == 0 or c1 == INF:  # an arbitrarily small y, or an arbitrarily large multiple
        return True
    if j1 == INF:  # k * j lies inside j for every k, so k = 1 is enough
        return _nonempty(_meet(c, j))
    k_min, k_max = max(1, math.ceil(c0 / j1)), math.floor(c1 / j0)
    if k_max - k_min >= 2:
        return True
    return any(_nonempty(_meet(c, (k * j0, j0_closed, k * j1, j1_closed))) for k in range(k_min, k_max + 1))


# PIECES

def _exact(p: Any) -> Piece:
    lo, lo_closed, hi, hi_closed = p
    return _exact_value(lo), lo_closed, _exact_value(hi), hi_closed


def _exact_value(v: Any) -> Any:
    return v if is_infinite(v) else Fraction(v)


class _FromFloat(Fraction):
    """
    the exact value of a float end, or a value computed from one: the far-edge code runs on it unchanged,
    and `_round_tagged` rounds it at the end, where an untagged value (exact operand ends and the box's
    constants alone) stays exact (IV-62). arithmetic with it gives it again; it never reaches a `Cut`
    """
    __slots__ = ()

    def __add__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__add__(self, other))

    def __radd__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__radd__(self, other))

    def __sub__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__sub__(self, other))

    def __rsub__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__rsub__(self, other))

    def __mul__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__mul__(self, other))

    def __rmul__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__rmul__(self, other))

    def __truediv__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__truediv__(self, other))

    def __rtruediv__(self, other: Any) -> Any:  # pyrefly: ignore[bad-override]  # Any for the overloads
        return _tag(Fraction.__rtruediv__(self, other))

    def __neg__(self) -> Any:
        return _tag(Fraction.__neg__(self))


def _tag(v: Any) -> Any:
    """a finite result of arithmetic on a `_FromFloat`, tagged; ±inf (a float operand's limit) as it is"""
    return _FromFloat(v) if isinstance(v, Fraction) and not isinstance(v, _FromFloat) else v


def _tagged(p: Any) -> Piece:
    """`_exact`, a finite float end tagged as one"""
    lo, lo_closed, hi, hi_closed = p
    return _tagged_value(lo), lo_closed, _tagged_value(hi), hi_closed


def _tagged_value(v: Any) -> Any:
    return _FromFloat(v) if is_float(v) else _exact_value(v)


def _round_tagged(p: Piece, outward: bool, box_float: bool, exact_values: Any = frozenset()) -> Piece:
    """
    `round_piece`, rounding only the tagged ends and (`box_float`, a box with a float end) an untagged 0, the
    constant the box reaches; any other end stays as it is, exact, and so does a tagged end whose value an
    untagged end gives (`exact_values`, D31)
    """
    lo, lo_closed, hi, hi_closed = p
    if (isinstance(lo, _FromFloat) and lo not in exact_values) or (box_float and lo == 0):
        lo, lo_closed = _round_value(lo, lo_closed, DOWN, outward)
    if (isinstance(hi, _FromFloat) and hi not in exact_values) or (box_float and hi == 0):
        hi, hi_closed = _round_value(hi, hi_closed, UP, outward)
    lo, hi = _untagged(lo), _untagged(hi)  # a kept tagged end, plain
    if lo == hi:
        return lo, True, hi, True
    if lo > hi:  # to nearest, a rounded end beside an exact one can cross it (`functions._settled`)
        return hi, hi_closed, lo, lo_closed
    return lo, lo_closed, hi, hi_closed


def _untagged(v: Any) -> Any:
    return Fraction(v) if isinstance(v, _FromFloat) else v


def _round_value(v: Any, closed: bool, direction: int, outward: bool) -> Tuple[float, bool]:
    if not outward:
        return round_rational(v, NEAREST), closed
    rounded = round_rational(v, direction)
    return rounded, closed and rounded == v


def _negated(p: Piece) -> Piece:
    lo, lo_closed, hi, hi_closed = p
    return -hi, hi_closed, -lo, lo_closed


def _contains(p: Piece, v: Any) -> bool:
    lo, lo_closed, hi, hi_closed = p
    return lo < v < hi or (v == lo and lo_closed) or (v == hi and hi_closed)


def _nonempty(p: Piece) -> bool:
    lo, lo_closed, hi, hi_closed = p
    return lo < hi or (lo == hi and lo_closed and hi_closed)


def _meet(p: Piece, q: Piece) -> Piece:
    (a, a_closed, b, b_closed), (c, c_closed, d, d_closed) = p, q
    lo, lo_closed = (a, a_closed) if a > c else (c, c_closed) if c > a else (a, a_closed and c_closed)
    hi, hi_closed = (b, b_closed) if b < d else (d, d_closed) if d < b else (b, b_closed and d_closed)
    return lo, lo_closed, hi, hi_closed


# FLOOR, FLOORDIV, DIVMOD

def floor(a: Cuts, outward: bool = False) -> Cuts:
    """
    `{floor(x) : x in a}`, with floor(±inf) = ±inf; a float keeps its type (`floor(2.5)` is 2.0)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(floor(parse('{ (-1, 1/2] , (2, 3) }')))
    '{ [-1] , [0] , [2] }'
    """
    return steps.floor(a, outward)


@named_by('//')
def floordiv(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    """
    `floor(div(a, b))` over the finite divisors; an infinite divisor gives the limit (module docstring)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(floordiv(parse('[1, 2)'), parse('[1]')))
    '[1]'
    >>> format_cuts(floordiv(parse('[-5, 5]'), parse('[inf]')))  # floor(div) would give [0]
    '{ [-1] , [0] }'
    """
    if not a or not b:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='//')
        return kernel.EMPTY
    # the quotient is taken exactly and only the integers are made float: a rounded quotient can
    # cross an integer, and the floor turns that ulp into a whole unit (`1 // 0.001` is 999, but the
    # float `1 / 0.001` is 1000.0)
    as_float = has_finite_float(a) or has_finite_float(b)
    per_end = as_float and ops.mixed(a, b)  # IV-62: only the integers a float end reached are made float
    typed_a, typed_b = a, b
    a, b = exact_cuts(a), exact_cuts(b)
    parts = []
    finite_divisor = kernel.intersection(b, _FINITE)
    if finite_divisor:
        quotient = ops.div(a, finite_divisor)
        if not quotient:
            pass  # div has warned of the true reason (`5 // 0`); floor would warn of an empty operand
        elif per_end and not outward:
            parts.append(_nearest_floor(quotient, typed_a, kernel.intersection(typed_b, _FINITE)))
        elif per_end:
            with silenced(Warning):  # the exact call has warned already
                probe = ops.div(typed_a, kernel.intersection(typed_b, _FINITE), outward=True)
            floored, exact = _typed_floor(quotient, ops.exact_ends(probe))
            parts.append(ops.round_ends(floored, lambda v, start, closed: exact(v), outward))
        else:
            parts.append(floor(quotient))
    finite_dividend = kernel.intersection(a, _FINITE)
    for y in (-INF, INF):
        if kernel.contains_point(b, y):
            limit = _floordiv_by_infinity(finite_dividend, y)
            # the limit at an infinite divisor reads only the dividend: float if a finite end of it is
            parts.append(float_cuts(limit, outward) if per_end and has_finite_float(typed_a) else limit)
    if _isolated_infinities(a) and _isolated_infinities(b):
        # the box `[±inf] // [±inf]` has no value, as in div
        warn(IndeterminateResultWarning, '±inf // ±inf has no value at any point (an indeterminate form), so '
                                         'that part contributes nothing', op='//')
    out = kernel.union(*parts) if parts else kernel.EMPTY
    return float_cuts(out, outward) if as_float and not per_end else out


def _nearest_floor(quotient: Cuts, a: Cuts, b: Cuts) -> Cuts:
    """
    `floor(quotient)` to nearest, for the typed operands a and b (finite). an end of the quotient is exact if two exact
    ends have that very quotient (the probe rounded outward can miss it beside a float one an ulp away, IV-83); a 0 can
    be the limit at an infinite divisor instead, no quotient of two ends, so there the probe decides, which cannot miss
    it: no quotient is rounded across 0

    an integer past 2**53 may be no double, so there the floors at the operands' own ends count as ends too
    (`ops.outer_ends`): `x // y` of two closed ends lies in the result. below that a float is the same number,
    and the types stay as D-134 has them
    """
    corners: List[ops.Corner] = [(Fraction(x) / y, x_closed and y_closed, x_float or y_float, 0)
                                 for (x, x_closed, x_float, _), (y, y_closed, y_float, _)
                                 in product(ops.finite_ends(a), ops.finite_ends(b)) if y != 0]
    quotients = {v for v, _, from_float, _ in corners if not from_float and v != 0}
    zeros: ops.ExactEnd = ops.exact_ends(kernel.EMPTY)
    if any(cut.value == 0 for cut in quotient):
        with silenced(Warning):  # the exact call has warned already
            zeros = ops.exact_ends(ops.div(a, b, outward=True))
    floored, exact = _typed_floor(
        quotient, lambda v, start, closed: v in quotients or (v == 0 and zeros(v, start, closed)))
    if all(-2 ** 53 <= v <= 2 ** 53 for v, _, _, _ in corners):
        return ops.round_ends(floored, lambda v, start, closed: exact(v), outward=False)
    floors: List[ops.Corner] = [(math.floor(v), True, from_float, 0) for v, closed, from_float, _ in corners if closed]
    floors += [(cut.value, True, not exact(cut.value), 0) for cut in floored if not is_infinite(cut.value)]
    return ops.outer_ends(floored, ops.by_double(floored, floors))


def _typed_floor(quotient: Cuts, keep: ops.ExactEnd) -> Tuple[Cuts, Callable[[Any], bool]]:
    """
    `floor(quotient)`, and which of its integers stay exact: those an exact end of the quotient gives (IV-62). the
    first integer of a piece is its start's, the last its end's, and one between them is exact only when
    both ends are (D31: a value inside a piece takes the piece's type); the hull past the enumeration
    cap takes its ends the same way. `keep` says which quotient ends are exact
    """
    spans = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(quotient):
        first = lo if is_infinite(lo) else RULES['floor'][0](Fraction(lo), lo_closed)
        last = hi if is_infinite(hi) else RULES['floor'][1](Fraction(hi), hi_closed)
        spans.append((first, last, is_infinite(lo) or keep(lo, True, lo_closed),
                      is_infinite(hi) or keep(hi, False, hi_closed)))

    def exact(n: Any) -> bool:
        return is_infinite(n) or any(
            first <= n <= last and ((n == first and lo_exact) or (n == last and hi_exact) or (lo_exact and hi_exact))
            for first, last, lo_exact, hi_exact in spans)
    return floor(quotient), exact


def _floordiv_by_infinity(finite_dividend: Cuts, y: Any) -> Cuts:
    """the limit of floor(x / t) as t -> y = ±inf: 0 where x has y's sign or is 0, -1 where it has the other"""
    same = kernel.piece(0, INF, True, False) if y > 0 else kernel.piece(-INF, 0, False, True)
    other = kernel.piece(-INF, 0, False, False) if y > 0 else kernel.piece(0, INF, False, False)
    return kernel.normalize(kernel.piece(n, n) for side, n in ((same, 0), (other, -1))
                            if kernel.intersection(finite_dividend, side))


def _isolated_infinities(cuts: Cuts) -> bool:
    return any(lo == hi and is_infinite(lo) for lo, _, hi, _ in kernel.pieces(cuts))


@named_by('divmod')
def divmod_(a: Cuts, b: Cuts, outward: bool = False) -> Tuple[Cuts, Cuts]:
    """`(floordiv(a, b), mod(a, b))`, with one EmptySetPropagationWarning for an empty operand"""
    if not a or not b:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='divmod')
        return kernel.EMPTY, kernel.EMPTY
    return floordiv(a, b, outward), mod(a, b, outward)
