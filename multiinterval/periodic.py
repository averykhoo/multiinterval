"""
the sorted early exit shared by the periodic maps (IV-47): sin, cos, tan, cot (`functions`) and `x % m` for a scalar
m (`modulo`)

a periodic map sends a piece to a part of a fixed range R (`[-1, 1]` for sin and cos, the line for tan and cot,
`[0, m)` or `(m, 0]` for the remainder). over a set of several pieces `sorted_early_exit`

1. answers `[R]` at once for a piece wider than the period, a strict exact bound `wide_over` (no end is reduced)
2. else maps the pieces cheapest first (`cost_key`: the ends' bit lengths, read without arithmetic; the wider piece
   first among equals) and stops as soon as the output so far is all of R, the pieces left mapping into it

the result is the reference's (every piece mapped, in order; `EARLY_EXIT = False`): the same set, the same flags and
doubles, the same end types (`reaches`: where R's end is an exact value only an exact end counts as reaching it),
and the same warnings but a `PrecisionLimitWarning` (below)

PrecisionLimitWarning. a piece that is not evaluated (skipped) raises none. a piece that is, has its warnings held
(`sorted_early_exit` returns them) and `emit_held` raises them after the union, except one whose end the other
processed pieces cover on both sides (`end_is_covered`): the warning says that end may be one ulp wider than the
tightest, and the union with the other pieces is the same set with or without that ulp. skipped pieces' warnings are
dropped too: the result is the exact range R, which no piece inside it can change.

a warnings filter of "error" for PrecisionLimitWarning therefore no longer raises where the end is covered (owner: skip
the warning when the end is inside the result): the pieces are mapped inside `applicator.recorded` (no filter is involved), their warnings collected, and only
the kept warnings are re-raised, so an error filter raises for those alone. a cover never rests on another piece whose
own end was warned: two warned ends an ulp apart could otherwise vouch for each other
"""
import math
from fractions import Fraction
from typing import AbstractSet
from typing import Any
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type

from multiinterval import kernel
from multiinterval.applicator import is_infinite
from multiinterval.applicator import recorded
from multiinterval.applicator import warn
from multiinterval.cuts import Value
from multiinterval.errors import PrecisionLimitWarning

Piece = Tuple[Value, bool, Value, bool]
Held = Tuple[Type[Warning], str, int]  # a held warning: category, message, the index of its piece in `per_piece`

# `EARLY_EXIT = False` is the reference path: every piece mapped, in order. tests pin that both give the same result
EARLY_EXIT = True


def _exact(x: Any) -> Any:
    return Fraction(x) if isinstance(x, float) else x


def is_wide(lo: Any, hi: Any, wide_over: Any) -> bool:
    """whether hi - lo > wide_over, exactly (one subtraction of exact values, no pi); an infinite end is wide"""
    if is_infinite(lo) or is_infinite(hi):
        return True
    return _exact(hi) - _exact(lo) > wide_over


def bits(x: Any) -> int:
    """the length of an end, read without arithmetic: an int's bits, a Fraction's numerator and denominator, a float's exponent and mantissa"""
    if isinstance(x, float):
        return 53 + max(math.frexp(x)[1], 0) if x == x and not is_infinite(x) else 0  # noqa: PLR0124  a deliberate nan test
    if isinstance(x, int):
        return x.bit_length()
    return x.numerator.bit_length() + x.denominator.bit_length()


def cost_key(p: Piece) -> Tuple[int, float]:
    """ascending cost (the ends' bit lengths), the wider piece first among equals: only an order, it never changes a result"""
    lo, _, hi, _ = p
    try:
        width = float(hi) - float(lo)
    except OverflowError:
        width = math.inf
    return bits(lo) + bits(hi), -width


def reaches(end: Any, target: Any, exact_only: bool) -> bool:
    """
    whether a result end is the range's end `target`. for sin and cos only an EXACT ±1 counts (an int: the extremum is
    attained, D32), not a float 1.0 that a rounding gave: `normalize` keeps the exact value where two pieces meet at
    the same point, so a skipped piece holding the exact extremum would change the end's type
    """
    return end == target and not (exact_only and isinstance(end, float))


def _outer(end: Optional[Tuple[Any, bool]], other: Tuple[Any, bool], side: int) -> Tuple[Any, bool]:
    """of two `(end, closed)`, the lower (side -1) or the higher (side 1) one, a closed one of two equal ones"""
    if end is None or (other[0] > end[0] if side > 0 else other[0] < end[0]):
        return other
    return other if other[1] and other[0] == end[0] else end


def covers(low: Tuple[Any, bool], high: Tuple[Any, bool]) -> bool:
    """
    whether the pieces seen so far already make all of R, given the lowest `(low end, closed)` of those that reach its
    top and the highest `(high end, closed)` of those that reach its bottom: the two meet (overlap, or touch at a point
    one of them holds). if any two such pieces do, these do, so there is one comparison per piece (IV-97)
    """
    return low[0] < high[0] or (low[0] == high[0] and (low[1] or high[1]))


def sorted_early_exit(pieces: Sequence[Piece], map_piece: Callable[[Piece], List[Piece]], full: Piece, wide_over: Any,
                      exact_only: bool = False, prescan: Optional[Callable[[Sequence[Piece]], None]] = None
                      ) -> Tuple[List[Piece], List[Held], List[List[Piece]]]:
    """
    `(out, held, per_piece)`: `out` the mapped pieces (to be normalized), `held` the `PrecisionLimitWarning`s of the
    pieces mapped, `(category, message, index into per_piece)`, for `emit_held`. `full` is R as a piece (its ends'
    flags say which ends R holds); `prescan(pieces)` runs first, over every piece, for what a skipped piece must
    still set (the pole 0 of cot). a PrecisionLimitWarning covered by the other pieces is never raised, so under a
    filter of "error" it does not raise either (the pieces run inside `applicator.recorded`; see the module docstring)
    """
    if prescan is not None:
        prescan(pieces)
    for p in pieces:
        lo, _, hi, _ = p
        if lo != hi and is_wide(lo, hi, wide_over):
            return [full], [], []
    out: List[Piece] = []
    per_piece: List[List[Piece]] = []
    held: List[Held] = []
    low: Optional[Tuple[Any, bool]] = None  # the lowest (low end, closed) of the pieces whose high end is R's top, flag included
    high: Optional[Tuple[Any, bool]] = None  # the highest (high end, closed) of those whose low end is R's bottom
    bottom, bottom_closed, top, top_closed = full
    with recorded() as caught:  # thread-safe (a ContextVar, IV-19): no process-wide warnings filter is touched
        for p in sorted(pieces, key=cost_key):
            seen = len(caught)
            mapped = map_piece(p)
            per_piece.append(mapped)
            out.extend(mapped)
            held.extend((category, message, len(per_piece) - 1) for category, message in caught[seen:])
            for q in mapped:
                if q[3] == top_closed and reaches(q[2], top, exact_only):
                    low = _outer(low, (q[0], q[1]), -1)
                if q[1] == bottom_closed and reaches(q[0], bottom, exact_only):
                    high = _outer(high, (q[2], q[3]), 1)
            if low is not None and high is not None and covers(low, high):
                break
    return out, held, per_piece


def emit_held(held: Iterable[Held], per_piece: Sequence[Sequence[Piece]]) -> None:
    """raise the held warnings, except a `PrecisionLimitWarning` whose end the other pieces cover (`end_is_covered`); the others unchanged (same text and category, attributed as `warn` does)"""
    warned = {index for category, _, index in held if category is PrecisionLimitWarning}
    for category, message, index in held:
        if category is PrecisionLimitWarning and end_is_covered(per_piece, index, warned):
            continue
        warn(category, message)


def end_is_covered(per_piece: Sequence[Sequence[Piece]], index: int, warned: AbstractSet[int] = frozenset()) -> bool:
    """
    whether the warning of piece `index` (a double d, one end of its output) can be dropped: the other processed pieces'
    output holds the real interval [prev(d), next(d)], so the one-ulp error is inside what the others cover and the
    union is the same set with or without it. (a stricter test than "d is strictly inside the result", which the
    piece itself could satisfy alone.) an end that is not a finite float is never covered; ±1 and ±inf are exact.
    the pieces in `warned` (those with a held warning of their own) are left out of the cover: their ends are an ulp
    uncertain too, and two of them could vouch for each other
    """
    ends = [e for q in per_piece[index] for e in (q[0], q[2])]
    ends = [e for e in ends if not (isinstance(e, int) and e in (-1, 1)) and not is_infinite(e)]
    if not ends or not all(isinstance(e, float) for e in ends):
        return False
    others = kernel.normalize(kernel.piece(q[0], q[2], q[1], q[3]) for i, qs in enumerate(per_piece) if i != index and i not in warned for q in qs)
    return all(kernel.is_subset(kernel.normalize([kernel.piece(math.nextafter(e, -math.inf), math.nextafter(e, math.inf))]), others)
               for e in ends)
