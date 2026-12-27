"""
arithmetic over cut tuples: the pointwise ops as descriptors, and one function per op

the result of an op is the set of values its *defined* pairs attain, with ±inf as ordinary points;
every endpoint, finite or infinite, is closed iff attained. pointwise:

* `x + y`, `x - y`: `inf - inf` (and `inf + -inf`) has no value; `inf + y` is `inf` otherwise
* `x * y`: `0 * ±inf` has no value; `±inf * y` is the signed infinity for `y != 0`
* `x / y`: `finite / ±inf` is 0, `±inf / ±inf` has no value, `±inf / finite` is signed infinity.
  `x / 0` for `x != 0` is `±inf` with the sign of x times the side of zero the divisor's piece lies
  on (both, if it crosses zero; nothing for a degenerate `[0]`), and `0 / 0` has no value
* `reciprocal(A)` is `div([1], A)`; `neg`, `pos`, `abs` are pointwise
* `power(A, n)` for an int n: `x ** n` for `n >= 1`, `[1]` for `n == 0` and `reciprocal(power(A, -n))`
  below that (evaluated as `1 / x ** -n` in one step, which is the same set on exact operands)
* `minimum(A, B)`, `maximum(A, B)`: the pointwise min and max, as set operations on the operands (never rounded)
* `fma(A, B, C)`: `x * y + z`, computed exactly and rounded once at each end a float operand produced

a box of the operands with no defined point at all (`[0] * [inf]`, `[inf] - [inf]`, `[0] / [0]`,
`1 / [0]`) contributes nothing and the call emits one `IndeterminateResultWarning`; an empty operand
gives `∅` and an `EmptySetPropagationWarning`.

int and Fraction are exact: `int / int` is a Fraction (an integral one becomes int in `Cut`), and
python's float leaks at infinity (`0 * inf`, `inf - inf`, `Fraction(1) / inf`) are evaluated
symbolically here, so an infinite operand never makes a result float. a float corner is rounded to
nearest, or with `outward=True` computed exactly and rounded down for a low end and up for a high
one (the `OUTWARD` descriptors), which gives the tightest float enclosure of the exact result.
to nearest, with a float among the operands, `+ - * /` and an even power have a gap only where the exact result has one:
each box is rounded before the union, and then the pieces that one piece of the exact result gave are joined
(`_settle_nearest`, IV-72). with floats and exact numbers mixed, `+`, `-` and `fma` take at each end the outermost of
their corners, each rounded by its own type (`outer_ends`, IV-83, IV-84; `hypot`, `%` and `//` use it too).

>>> from multiinterval.fmt import format_cuts, parse
>>> format_cuts(reciprocal(parse('[-1, 0]')))
'[-inf, -1]'
>>> format_cuts(reciprocal(parse('(-1, 0)')))
'(-inf, -1)'
>>> format_cuts(mul(parse('[-inf, -1]'), parse('[0, 1]')))
'[-inf, 0]'
>>> format_cuts(sub(parse('[inf]'), parse('[1, inf]')))
'[inf]'
>>> format_cuts(mul(parse('[-1, 1]'), parse('[inf]')))
'{ [-inf] , [inf] }'
>>> format_cuts(div(parse('[1]'), parse('[3]')))
'[1/3]'
"""
import math
import operator
from bisect import bisect_right
from fractions import Fraction
from functools import lru_cache
from functools import partial
from itertools import product
from numbers import Integral
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from multiinterval import kernel
from multiinterval.applicator import Box
from multiinterval.applicator import OpDescriptor
from multiinterval.applicator import Piece
from multiinterval.applicator import Unbuilt
from multiinterval.applicator import apply_binary
from multiinterval.applicator import apply_unary
from multiinterval.applicator import certain
from multiinterval.applicator import evaluate_box
from multiinterval.applicator import int_text
from multiinterval.applicator import is_infinite
from multiinterval.applicator import issue
from multiinterval.applicator import named_by
from multiinterval.applicator import recorded
from multiinterval.applicator import sign
from multiinterval.applicator import signed_inf
from multiinterval.applicator import silenced
from multiinterval.applicator import warn
from multiinterval.cuts import Cut
from multiinterval.cuts import Side
from multiinterval.cuts import Value
from multiinterval.cuts import above
from multiinterval.cuts import below
from multiinterval.cuts import is_numpy_time
from multiinterval.cuts import mirror
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import PowerLimitWarning
from multiinterval.kernel import Cuts
from multiinterval.kernel import Pair
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import close_ends
from multiinterval.rounding import closing
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import float_cuts
from multiinterval.rounding import has_finite_float
from multiinterval.rounding import is_float
from multiinterval.rounding import round_rational
from multiinterval import backend
from multiinterval import elementary


# POINTWISE (None where the op has no value)

def _add(x: Value, y: Value) -> Optional[Value]:
    if is_infinite(x):
        return None if is_infinite(y) and y != x else x
    if is_infinite(y):
        return y
    return _finite(operator.add, x, y)


def _sub(x: Value, y: Value) -> Optional[Value]:
    return _add(x, -y)


def _mul(x: Value, y: Value) -> Optional[Value]:
    if is_infinite(x) or is_infinite(y):
        s = sign(x) * sign(y)
        return signed_inf(s) if s else None
    return _finite(operator.mul, x, y)


def _div(x: Value, y: Value) -> Optional[Value]:
    if y == 0:
        return None
    if is_infinite(y):
        if is_infinite(x):
            return None
        return 0.0 if isinstance(x, float) else 0
    if is_infinite(x):
        return signed_inf(sign(x) * sign(y))
    if isinstance(x, float) or isinstance(y, float):
        return _finite(operator.truediv, x, y)
    return Fraction(x) / y


def _finite(op: Callable[[Any, Any], Any], x: Value, y: Value) -> Value:
    """
    `op(x, y)` for finite x and y. python turns the exact one of a mixed pair into a float first,
    which overflows (`10**400 + 0.5`), makes a nonzero divisor 0.0 (`1.0 / Fraction(1, 10**400)`)
    or silently flushes it to zero (`Fraction(1, 10**400) * 1e300` would be 0.0), so a mixed pair
    is computed exactly and rounded once, to the signed infinity if it overflows
    """
    if isinstance(x, float) == isinstance(y, float):
        return op(x, y)
    exact = op(Fraction(x), Fraction(y))
    try:
        return float(exact)
    except OverflowError:
        return signed_inf(sign(exact))


def _div_pole(args: Tuple[Value, ...], dirs: Tuple[int, ...]) -> Optional[Value]:
    x, y = args
    if y == 0 and x != 0 and dirs[1]:
        return signed_inf(sign(x) * dirs[1])
    return None


def _reciprocal(x: Value) -> Optional[Value]:
    return _div(1, x)


def _reciprocal_pole(args: Tuple[Value, ...], dirs: Tuple[int, ...]) -> Optional[Value]:
    return _div_pole((1, *args), (0, *dirs))


def _neg(x: Value) -> Value:
    return -x


def _pos(x: Value) -> Value:
    return x


def _abs(x: Value) -> Value:
    return abs(x)  # type: ignore[return-value]  # abs() of int | Fraction | float joins to object in the stubs


def _holds(p: Piece, v: Value) -> bool:
    lo, lo_closed, hi, hi_closed = p
    return lo < v < hi or (v == lo and lo_closed) or (v == hi and hi_closed)


def _reaches(p: Piece, v: Value, upward: bool) -> bool:
    """does piece p hold a point >= v (upward) or <= v?"""
    lo, lo_closed, hi, hi_closed = p
    if upward:
        return hi > v or (hi == v and hi_closed)
    return lo < v or (lo == v and lo_closed)


def _min_attained(v: Value, box: Box) -> bool:
    """min(x, y) == v: one of them is v and the other is at least v"""
    a, b = box
    return (_holds(a, v) and _reaches(b, v, True)) or (_holds(b, v) and _reaches(a, v, True))


def _max_attained(v: Value, box: Box) -> bool:
    a, b = box
    return (_holds(a, v) and _reaches(b, v, False)) or (_holds(b, v) and _reaches(a, v, False))


def _settle_nearest(desc: OpDescriptor, operands: Tuple[Cuts, ...], split: List[List[Piece]], empty_boxes: List[Box],
                    boxes: List[Pair], result: Cuts) -> Cuts:
    """
    the nearest result of `+ - * /` with a float among the operands (`+` and `-` of floats and exact numbers mixed:
    `mixed_sum`): `result`, the union of the rounded boxes, with its false gaps filled (IV-72). a gap is false where one
    piece of the exact result has boxes on both sides of it: `(1.0, 2.0) * {1, 2 - 10**-20}` is `(1, 2)` and
    `(2 - 10**-20, 4 - 2 * 10**-20)`, whose start rounds onto 2.0, open on both sides. all-exact results are never
    rounded. with all operands floats a false gap is one double, and it is a number of the exact result: both its ends
    are open at that double, and the two boxes overlap around it

    the repair is local. the result pieces beside a false gap become one, from the first one's start to the last one's
    end, both as they were, and with them any piece between the two; every other piece stays. no rounded exact end lies
    further out than those by more than its own rounding: a box's end is its exact end rounded, that end itself, or an
    exact corner past the rounded one (one box can end at an exact corner a hair inside its exact end, where a float
    corner rounded back past it). so nothing the boxes gave is lost, but for one case: where
    the piece of the exact result is a point, which one box gives exactly and another as its double, it stays the one
    exact point (D-31), as in `%`, and the double goes

    only the boxes that end beside a gap are evaluated again, exactly. rounding is monotone, so where two boxes with a
    false gap between them touch, both facing ends round to one double, exact ends included: a gap whose ends round
    to two doubles is a real one, and no box without an end that rounds to that double has a part in it
    """
    # one piece, or all exact: a float end of the result saves most calls the search (inf is one too; then the exact
    # images are those of the boxes and every gap stays)
    if len(result) == 2 or not (type(result[1][0]) is float or any(has_finite_float(cuts) for cuts in operands)):
        return result
    gaps = touching(result)
    if not gaps:
        return result
    doubles = {_double(result[2 * i + 1][0]) for i in gaps}
    beside = {j for i in gaps for j in (i, i + 1)}
    starts = result[::2]
    places = []  # the result piece each box evaluated again lies in
    exact = []
    values = iter(boxes)
    empties = iter(empty_boxes)
    empty = next(empties, None)  # the next box without a value: both lists are in the order of the product
    for box in product(*split):
        if box == empty:
            empty = next(empties, None)
            continue
        start, end = next(values)
        if _double(start[0]) not in doubles and _double(end[0]) not in doubles:
            continue
        place = bisect_right(starts, start) - 1
        if place in beside:
            image = evaluate_box(desc, tuple((_exactly_valued(lo), lo_closed, _exactly_valued(hi), hi_closed)
                                             for lo, lo_closed, hi, hi_closed in box))
            assert image is not None  # whether a box has a value turns on its zeros and infinities alone
            lo, lo_closed, hi, hi_closed = image
            places.append(place)
            exact.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    return fill_false_gaps(result, places, exact)


def fill_false_gaps(result: Cuts, places: List[int], exact: List[Pair]) -> Cuts:
    """
    `result`, with the pieces that one piece of the exact result has boxes in made one (`_settle_nearest`): box i lies
    in piece `places[i]` of the result and has the exact image `exact[i]`, or any image that keeps the order of the
    values (`atan2`'s): only which of them overlap is read, and which piece is a point
    """
    union = kernel.normalize(exact)
    union_starts = union[::2]
    members: List[Set[int]] = [set() for _ in union_starts]  # the result pieces each exact piece has boxes in
    for place, (start, _) in zip(places, exact):
        members[bisect_right(union_starts, start) - 1].add(place)
    filled: Set[int] = set()  # i: the gap after result piece i
    twice: Set[int] = set()  # result pieces with the double or the exact number of a point given as both
    others: Set[int] = set()  # result pieces with a box of any other exact piece
    for (start, end), at in zip(kernel.pairs(union), members):
        if len(at) == 1:
            others |= at
        elif start[0] == end[0]:
            twice |= at
        else:
            filled.update(range(min(at), max(at)))
            others |= at
    out: List[Cut] = []
    for i, (start, end) in enumerate(kernel.pairs(result)):
        if i - 1 in filled:
            out[-1] = end
        elif i in filled or i in others or i not in twice or type(start[0]) is not float or start[0] != end[0]:
            out += (start, end)
    return tuple(out)


def fill_expanded(result: Cuts, boxes: List[Pair], a: Cuts, distance: float) -> Cuts:
    """`result`, the union of `boxes`: all-float a's pieces widened by `distance` and rounded; its false gaps filled"""
    d = Fraction(distance)
    starts = result[::2]
    exact = [kernel.piece(lo if is_infinite(lo) else Fraction(lo) - d, hi if is_infinite(hi) else Fraction(hi) + d,
                          lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in kernel.pieces(a)]
    return fill_false_gaps(result, [bisect_right(starts, start) - 1 for start, _ in boxes], exact)


def settle_even(desc: OpDescriptor, operands: Tuple[Cuts, ...], split: List[List[Piece]], empty_boxes: List[Box],
                boxes: List[Pair], result: Cuts) -> Cuts:
    """
    `_settle_nearest` for `x ** n`, n even, and for the even functions of `functions.apply` (IV-75). it reads the
    exact images only to see which boxes share a piece and which piece is a point, and such an f is one-to-one in
    |x|, so the images under abs answer both: no power is built, whatever n is. an odd power is one-to-one in x, so its
    pieces are as many as the exact result's already
    """
    return _settle_nearest(ABS, operands, split, empty_boxes, boxes, result)


def touching(cuts: Cuts) -> List[int]:
    """
    the gaps (i: the one after piece i) whose two ends round to one double, but for those that both end at 0: each is a
    real one, of every op that asks. a box of `*`, `/`, `%` or atan2 has values of one sign beside an attained 0, which
    stays attained, and a sum of doubles rounds to 0 only if it is 0. a quotient by a set around 0 or out to infinity
    has that gap on every call
    """
    out = []
    for i in range(1, len(cuts) - 1, 2):
        a, b = cuts[i][0], cuts[i + 1][0]
        if a == b:
            if a != 0:
                out.append(i // 2)
        elif not (type(a) is float is type(b)) and _double(a) == _double(b):
            out.append(i // 2)
    return out


def _double(v: Value) -> float:
    return v if isinstance(v, float) else round_rational(v, NEAREST)


def _exactly_valued(v: Value) -> Value:
    return Fraction(v) if is_float(v) else v


def _compare_exact(fn: Callable[..., Any], ratio: Callable[..., Tuple[int, int]]) -> Callable[[tuple, Any, int], bool]:
    """
    `OpDescriptor.compare` for an op that is exact on exact numbers. `ratio` is the op on finite operands' integer
    ratios `(numerator, denominator)`, the denominator > 0: compared cross-multiplied, so no Fraction is built
    """
    def compare(args: tuple, d: Any, want: int) -> bool:
        try:
            ratios = [a.as_integer_ratio() for a in args]
        except OverflowError:  # an operand is ±inf
            v = fn(*(_exactly_valued(a) for a in args))
            if isinstance(v, float):  # ±inf
                return v < d if want < 0 else v > d
            p, q = v.as_integer_ratio()
        else:
            p, q = ratio(*ratios)
        r, s = d.as_integer_ratio()
        return p * s < r * q if want < 0 else p * s > r * q
    return compare


def _ratio_add(a: Tuple[int, int], b: Tuple[int, int]) -> Tuple[int, int]:
    return a[0] * b[1] + b[0] * a[1], a[1] * b[1]


def _ratio_sub(a: Tuple[int, int], b: Tuple[int, int]) -> Tuple[int, int]:
    return a[0] * b[1] - b[0] * a[1], a[1] * b[1]


def _ratio_mul(a: Tuple[int, int], b: Tuple[int, int]) -> Tuple[int, int]:
    return a[0] * b[0], a[1] * b[1]


def _ratio_div(a: Tuple[int, int], b: Tuple[int, int]) -> Tuple[int, int]:
    p, q = a[0] * b[1], a[1] * b[0]  # b != 0: a corner with a value
    return (p, q) if q > 0 else (-p, -q)


def _ratio_reciprocal(a: Tuple[int, int]) -> Tuple[int, int]:
    return _ratio_div((1, 1), a)


_ADD_PAST = _compare_exact(_add, _ratio_add)  # finite ends only in `_sum_box`, whose D-175 question it is
ADD = OpDescriptor('add', _add, monotone=(1, 1), settle=_settle_nearest, written='+',  # mixed to nearest: `mixed_sum`
                   compare=_ADD_PAST)
SUB = OpDescriptor('sub', _sub, monotone=(1, -1), settle=_settle_nearest, written='-', compare=_compare_exact(_sub, _ratio_sub))
MUL = OpDescriptor('mul', _mul, split_points=(0,), settle=_settle_nearest, written='*', compare=_compare_exact(_mul, _ratio_mul))
DIV = OpDescriptor('div', _div, split_points=(0,), pole=_div_pole, settle=_settle_nearest, written='/',
                   compare=_compare_exact(_div, _ratio_div))
RECIPROCAL = OpDescriptor('reciprocal', _reciprocal, split_points=(0,), pole=_reciprocal_pole,
                          compare=_compare_exact(_reciprocal, _ratio_reciprocal))
NEG = OpDescriptor('neg', _neg, written='-')
POS = OpDescriptor('pos', _pos, written='+')
ABS = OpDescriptor('abs', _abs, split_points=(0,))
# min and max are flat where the other operand is out of reach (`min(1, y)` is 1 for every y >= 1), so they decide
# attainment themselves. of a tie python's min and max take the first argument, so these give the right set but the type
# of an end by the operands' order: `minimum` and `maximum` below use them only for the warning of an empty operand
MIN = OpDescriptor('min', min, monotone=(1, 1), attained=_min_attained, written='minimum')
MAX = OpDescriptor('max', max, monotone=(1, 1), attained=_max_attained, written='maximum')


_FAST_OPS = ((ADD, 'add'), (SUB, 'sub'), (MUL, 'mul'), (DIV, 'div'), (RECIPROCAL, 'reciprocal'))


def outward(desc: OpDescriptor) -> OpDescriptor:
    """
    the descriptor with a directed rounding hook: a float corner is evaluated exactly (each float as
    the Fraction it denotes) and rounded down for a result's low end, up for its high end. `fn` is
    exact too, so attainment is decided on exact values: an end that rounding moved is open (pown's
    outward descriptor is built by `_power_descriptor` instead: its `fn` is exact while the power is
    short enough to build, and past that a marker equal to nothing, `_NOT_A_DOUBLE`). the five
    arithmetic descriptors (keyed on the object, not its name) ask the backend for the double first
    (`multiinterval._gmpy2.outward`), read at each call; any other, and a None, keeps the pure rounding
    """
    fast_op = next((op for d, op in _FAST_OPS if d is desc), None)

    def exact(*args: Value) -> Any:
        # an infinite corner is exact already (the pointwise functions treat ±inf symbolically), and
        # evaluating it on the floats keeps a float operand's result float (`2.5 / inf` is 0.0)
        if any(is_infinite(x) for x in args):
            return desc.fn(*args)
        return desc.fn(*(Fraction(x) if is_float(x) else x for x in args))

    def rounding(direction: int) -> Callable[..., Any]:
        def rounded(*args: Value) -> Any:
            fast = backend.fast
            if fast is not None and fast_op is not None and (
                    answer := fast.outward(fast_op, args, direction)) is not None:
                return answer
            return round_rational(exact(*args), direction)
        return rounded
    return desc._replace(fn=exact, rounded=(rounding(DOWN), rounding(UP)), settle=None, compare=None)


# the descriptors that round (neg, pos, abs, min and max are exact on floats)
OUTWARD = {desc.name: outward(desc) for desc in (ADD, SUB, MUL, DIV, RECIPROCAL)}


def _pick(desc: OpDescriptor, outward_rounding: bool) -> OpDescriptor:
    return OUTWARD[desc.name] if outward_rounding else desc


class _NotADouble(Unbuilt):
    """
    the exact value of `x ** n` at a finite corner whose power is too long to build: a float x past
    `elementary.EXACT_POWER_LIMIT` (`elementary.exact_pow` declined), or an int or Fraction x past
    `elementary.EXACT_RESULT_LIMIT`. it equals nothing, which is the truth: such a power is neither a
    double nor a rounding breakpoint (the midpoint of two doubles, 2**-1075, 2**1024 - 2**970), so no
    rounded end (and no ±inf) is attained by it, and no other corner of the box has the same value

    the proof, for any rational corner: |x| = num/den in lowest terms, x not 0 or ±1 (their powers are
    always built), `B = |n| max(bitlen(num), bitlen(den)) > L`, the limit, and `v = |x| ** n`, in lowest
    terms too. every nonzero breakpoint is `M 2**e` with M odd below 2**54, in `[2**-1075, 2**1024)`.
    if v is not dyadic it is none of them. if v is a power of two, |x| = 2**e with e != 0, whose max
    bitlen `|e| + 1 <= 2 |e|` gives `|e n| > L / 2 > 1075`: v lies outside that range. otherwise v's odd
    part is `m ** |n|`, m >= 3 the odd part of one side of x, the other side a power of two; were v a
    breakpoint, `m ** |n| < 2**54` gives `|n| < 54` and `|n| bitlen(m) < 108`, and v inside the range
    bounds the power of two's share of B by about 1130, so `B < 1200 < L`, a contradiction (derived for
    general fractions 2026-10-03, the pown build; the float form of the argument, a float's max bitlen at
    most 1075 so `|n| > 93` and an odd part `>= 3 ** 94 > 2 ** 54`, is where the import floor comes from).
    so the rounding hooks' ziv loop meets no breakpoint at the value and ends (`elementary.rounded_pow`).
    on one side of zero, or for an odd n > 0, `x ** n` is injective on a box, so no other corner equals
    it. the proof's premises on both limits are checked at import (`_check_marker_premises`)
    """
    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        return False

    def __ne__(self, other: object) -> bool:
        return True

    __hash__ = object.__hash__

    def __repr__(self) -> str:
        return '<a power too long to build>'


_NOT_A_DOUBLE = _NotADouble()


def _check_marker_premises(limit: int, name: str = 'EXACT_POWER_LIMIT') -> None:
    """
    `_NotADouble`'s proof needs two things of a limit: a power of two past it lies outside the double
    range (`limit >= 2 * 1075`), and an odd part `m >= 3` of at most 1075 bits raised past it is over
    2**54 (`3 ** (limit // 1075 + 1) > 2 ** 54`, so `limit >= 36550`; for a general fraction 1200
    suffices, but the floor is kept). under a smaller limit a marker could stand for a double or a
    midpoint, and the rounding hooks' ziv loop would double its precision up to its cap instead of
    ending (a stall, not a red), so a smaller limit stops the import instead
    """
    if limit < 2 * 1075 or 3 ** (limit // 1075 + 1) <= 2 ** 54:
        raise RuntimeError(
            f"elementary.{name} = {limit} is below the floor of ops._NotADouble's proof "
            '(36550 bits): pown past it would not be sound')


_check_marker_premises(elementary.EXACT_POWER_LIMIT)
_check_marker_premises(elementary.EXACT_RESULT_LIMIT, 'EXACT_RESULT_LIMIT')


def _power_sign(x: Value, n: int) -> int:
    """the sign of `x ** n` for x != 0: the int n's own parity, never a float's"""
    return -1 if x < 0 and n % 2 else 1


def _too_long(x: Value, n: int) -> bool:
    """is the power of a finite exact corner (int or Fraction) past `elementary.EXACT_RESULT_LIMIT`?"""
    return elementary.exact_power_bits(x, n) > elementary.EXACT_RESULT_LIMIT


def _exact_power_descriptor(n: int) -> OpDescriptor:
    """
    `x ** n` for `n != 0`: monotone on each side of zero, so split there for even n and for n < 0.
    n < 0 is `1 / x ** -n` in one step: the same set as `reciprocal(power(A, -n))` (a piece of A
    at 0 and its image at 0 lie on the same side), but a float `x ** -n` that underflows to 0 keeps
    the sign of its pole instead of rounding to a zero with no side. exact on int and Fraction however
    long the power, python's `float ** int` on a float: libm's `pow`, to nearest but not promised
    correctly rounded, and past `|n| = 2 ** 53` python rounds n itself to a double. `_power_descriptor`
    sends it only ±inf and the exact corners short enough to build: it rounds every float corner itself
    """
    k = abs(n)
    name = f'pow{int_text(n)}'

    def fn(x: Value) -> Any:
        if is_infinite(x):
            return math.inf if k % 2 == 0 else x
        try:
            return x ** k
        except OverflowError:  # float ** int raises where float * float gives inf
            return signed_inf(1 if x > 0 or k % 2 == 0 else -1)

    if n > 0:
        return OpDescriptor(name, fn, split_points=(0,) if n % 2 == 0 else (), written='**', given=(n,))

    def fn_negative(x: Value) -> Any:
        if x == 0:
            return None
        if is_float(x) and not is_infinite(x):
            # python's `float ** int` in one rounding: `1 / x ** k` rounded twice and missed the nearest
            # double (`5.155830884225402 ** -3`, M14-breadth). a result past MAX raises: the signed infinity
            try:
                return x ** n + 0.0
            except OverflowError:
                return signed_inf(sign(x) ** k)
        p = fn(x)
        if is_infinite(p):
            return 0.0 if isinstance(x, float) and not is_infinite(x) else 0
        if p == 0:  # a float underflow: the true value is a signed infinity after overflow
            return signed_inf(sign(x) ** k)
        return _div(1, p)

    def pole(args: Tuple[Value, ...], dirs: Tuple[int, ...]) -> Optional[Value]:
        return signed_inf(dirs[0] ** k) if args[0] == 0 and dirs[0] else None

    return OpDescriptor(name, fn_negative, split_points=(0,), pole=pole, written='**', given=(n,))


@lru_cache(maxsize=64)
def _power_descriptor(n: int, rounds_outward: bool = False) -> OpDescriptor:
    """
    `x ** n` for `n != 0`, to nearest or outward, one rule (owner, 2026-10-03, Q17 and Q18): a corner's
    power is built exactly while it is short, else rounded by `elementary.rounded_pow`; outward in two
    directions with `_NOT_A_DOUBLE` for attainment, to nearest once

    * a float corner: its exact power is built by `elementary.exact_pow` while it is at most
      `elementary.EXACT_POWER_LIMIT` bits (once a box: a box asks for a corner's value up to four
      times), and rounded from there by `round_rational`; past that each end is `elementary.rounded_pow`
      (the range shortcuts or ziv over `exp(n ln |x|)`, 1788's pow route), the same double. so to
      nearest it is correctly rounded for every n, and no libm (python's `float ** int` was libm's
      `pow`, an ulp off on about 1 in 2600 random inputs and 23% of CORE-MATH's integral-exponent hard
      cases, 2026-10-03). `O(0.5) ** (2 ** 31 - 1)` and a base just above 1, which never saturates
      (`O(1.0000000000000002) ** 10 ** 9`), used to build the power and never finish (pown-huge)
    * an int or Fraction corner: exact while `elementary.exact_power_bits` is at most
      `elementary.EXACT_RESULT_LIMIT` (2**22), the limit pow and exp2/exp10 share; past it a float, as a
      float corner past its own limit: the tightest float enclosure, open, in both classes, as an
      irrational value of an exact operand is (the `fn` value is the marker, which sends an exact
      corner through the hooks; Q17 (c): an exact operand never loses its true value).
      `M(2) ** 2 ** 60` used to build the power and never finish (Q17). `power` warns
      (`PowerLimitWarning`, ignored by default)
    * a ±inf corner, and the pole at 0 for n < 0: the exact descriptor's
    """
    base = _exact_power_descriptor(n)

    # a value's numerator and denominator are each at most EXACT_POWER_LIMIT bits (about 25 KB together:
    # exact_pow bounds the longer of the two), and a box has at most two corners. the cache is this
    # descriptor's, keyed on x: the value depends on n too
    @lru_cache(maxsize=4)
    def float_exact(x: float) -> Any:
        if x == 0:
            return base.fn(Fraction(0))
        v = elementary.exact_pow(abs(Fraction(x)), n)
        return _NOT_A_DOUBLE if v is None else _power_sign(x, n) * v

    def exact(x: Value) -> Any:
        """the exact value at a corner, the marker where it is too long to build, None at the pole"""
        if is_float(x):
            return float_exact(x)
        if not is_infinite(x) and _too_long(x, n):
            return _NOT_A_DOUBLE
        return base.fn(x)

    def rounded(x: Value, v: Any, direction: int) -> float:
        """the double of a finite corner x with a value, v its `exact(x)`"""
        if v is not _NOT_A_DOUBLE:
            return round_rational(v, direction)
        s = _power_sign(x, n)  # round(s v, d) is s round(v, s d): negating swaps DOWN and UP
        return s * elementary.rounded_pow(abs(Fraction(x)), n, direction * s, '**') + 0.0

    if not rounds_outward:
        def nearest(x: Value) -> Any:
            v = exact(x)
            if v is None or not is_float(x):
                return v  # the pole, ±inf, an exact corner's built power or the marker past the limit
            return rounded(x, v, NEAREST)

        def nearest_hook(direction: int) -> Callable[..., Any]:
            def rounding(x: Value) -> Any:  # a float corner to nearest; an exact one past the limit encloses (Q17 (c))
                return rounded(x, exact(x), NEAREST if is_float(x) else direction)
            return rounding
        def compare(args: tuple, d: float, want: int) -> bool:
            v = exact(args[0])
            if v is _NOT_A_DOUBLE:  # no double, so v is below d iff v rounded down is
                v = certain(rounded, args[0], v, want)
                if v is None:
                    return False
            return v < d if want < 0 else v > d
        return base._replace(fn=nearest, rounded=(nearest_hook(DOWN), nearest_hook(UP)),
                             settle=settle_even if n % 2 == 0 else None, compare=compare)

    def hook(direction: int) -> Callable[..., Any]:
        def rounding(x: Value) -> Any:  # a finite corner with a value: a float, or an exact one past the limit
            return rounded(x, exact(x), direction)
        return rounding
    return base._replace(fn=exact, rounded=(hook(DOWN), hook(UP)))


# OPS OVER CUT TUPLES

def neg(a: Cuts) -> Cuts:
    """
    each cut mirrored, keeping its number's type (a double's negation is a double), as the applicator
    does for a piece with two ends; the applicator reads a point by its low cut alone, so a point whose
    cuts hold one value in two types (an exact 1/2 and a float 0.5, as an intersection can make) would
    come back in one type, and a reverse op, which reads each end by its own type, would not be odd:
    `pown_rev(-c, -7) != -pown_rev(c, -7)` (fuzz-symmetry, 2026-09-29)
    """
    return _exactly(NEG, a, lambda cuts: tuple(mirror(cut) for cut in reversed(cuts)))


def pos(a: Cuts) -> Cuts:
    """the operand as it is (see `neg`)"""
    return _exactly(POS, a, lambda cuts: cuts)


def _exactly(desc: OpDescriptor, a: Cuts, fn: Callable[[Cuts], Cuts]) -> Cuts:
    if not a:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op=desc.written or desc.name)
        return kernel.EMPTY
    return fn(a)


def absolute(a: Cuts) -> Cuts:
    """
    abs is `(X | -X) & [0, inf]` (D32, the owner's definition; pinned, types included, by
    `tests/test_ops_properties.py::test_abs_is_the_union_with_the_negation_on_the_half_line`). the applicator
    gives that set; the intersection, which changes no point of it, gives its attained 0 the type of the exact
    constant `[0, inf]`, as the kernel's tie rule does: `abs(M(0.0, 1))` is `[0, 1]`, `abs` of `(-inf, 0.0)`
    `(0.0, inf)` (an open 0 is not reached, so it stays the operand's)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(absolute(parse('[-2.0, 0.0]'))), format_cuts(absolute(parse('(-1.0, 0.0)')))
    ('[0, 2.0]', '(0.0, 1.0)')
    """
    return kernel.intersection(apply_unary(ABS, a), _HALF_LINE)


_HALF_LINE = kernel.normalize([kernel.piece(0, math.inf)])


def reciprocal(a: Cuts, outward: bool = False) -> Cuts:
    return apply_unary(_pick(RECIPROCAL, outward), a)


def add(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    if not outward and a and b and mixed(a, b):
        return mixed_sum(ADD, a, b)
    return apply_binary(_pick(ADD, outward), a, b)


def sub(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    if not outward and a and b and mixed(a, b):
        return mixed_sum(SUB, a, b)
    return apply_binary(_pick(SUB, outward), a, b)


def mixed_sum(desc: OpDescriptor, a: Cuts, b: Cuts) -> Cuts:
    """
    `a + b` (`ADD`) or `a - b` (`SUB`) of mixed operands, to nearest: each end is the outermost of the corners, each
    rounded by its own type (`outer_ends`, IV-84), so that the sum of two closed ends lies in the result. the corners
    are the two monotone ones of each box and every closed one. an open one inside its box does not count: its two ends
    are not both members, so it is no sum the result owes, and it would move an exact end (`(0, 5e-138) - [-inf, 1/5]`
    starts at -1/5, and 5e-138 - 1/5 rounds to -0.2, below that)

    most calls need none of that: where no corner but a box's own two can round onto an end (`_ends_apart`, for the
    corners inside one box, `_boxes_apart`, for those of another one) it is the union of the rounded boxes

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(add(parse('[2, 8.3]'), parse('[1.2, 6/5]')))  # 1.2 is a hair below 6/5, but 2 + 1.2 rounds to 3.2
    '[16/5, 9.5]'
    >>> format_cuts(sub(parse('[7, 7.8]'), parse('[1.4, 7/5]')))
    '[5.6, 6.4]'
    """
    xs, ys = list(kernel.pieces(a)), list(kernel.pieces(b))
    if desc is SUB:  # a - b is a + -b
        ys = [(-hi, hi_closed, -lo, lo_closed) for lo, lo_closed, hi, hi_closed in ys]
    if _ends_apart(xs + ys):
        boxes = _sum_boxes(xs, ys)
        if boxes is not None and len(boxes) == 1:
            return boxes[0]
        if boxes is not None and _boxes_apart(boxes):
            return kernel.normalize(boxes)
    boxes = _sum_boxes([_exact_piece(x) for x in xs], [_exact_piece(y) for y in ys])
    # a box without a value (inf - inf) needs its warning
    exact = apply_binary(desc, exact_cuts(a), exact_cuts(b)) if boxes is None else kernel.normalize(boxes)
    ends = _corners(ys)
    corners = [(x + y, xc and yc, xf or yf, x_side + y_side) for x, xc, xf, x_side in _corners(xs)
               for y, yc, yf, y_side in ends if (xc and yc) or x_side * y_side >= 0]
    return outer_ends(exact, by_double(exact, corners))


def _exact_piece(p: Piece) -> Piece:
    lo, lo_closed, hi, hi_closed = p
    return _exactly_valued(lo), lo_closed, _exactly_valued(hi), hi_closed


def _sum_boxes(xs: List[Piece], ys: List[Piece]) -> Optional[List[Pair]]:
    """the sum of each piece of one operand and each of the other (`_sum_box`), None if one of them has no value"""
    out = []
    for x in xs:
        for y in ys:
            box = _sum_box(x, y)
            if box is None:
                return None
            out.append(box)
    return out


def _sum_box(x: Piece, y: Piece) -> Optional[Pair]:
    """
    the sum of two pieces from its own two corners, None without a value. the sum attains a finite end only at its
    corner, so that alone closes it (`evaluate_box` also finds an end closed where `-1e23 + y` rounds to -1e23 for every
    y it tries); an infinite end is asked of `evaluate_box`. not for ends a rounding could squeeze to a point
    """
    lo, lo_closed, hi, hi_closed = x
    other_lo, other_lo_closed, other_hi, other_hi_closed = y
    low_closed, high_closed = lo_closed and other_lo_closed, hi_closed and other_hi_closed
    if is_infinite(lo) or is_infinite(hi) or is_infinite(other_lo) or is_infinite(other_hi):
        image = evaluate_box(ADD, (x, y))
        if image is None:
            return None
        low, image_low_closed, high, image_high_closed = image
        if is_infinite(low):
            low_closed = image_low_closed
        if is_infinite(high):
            high_closed = image_high_closed
    else:
        low, high = _finite(operator.add, lo, other_lo), _finite(operator.add, hi, other_hi)
    # D-175: a float end rounded into the sum (never on the exact path, whose ends are Fractions)
    if not low_closed and is_float(low) and low < high and closing():
        low_closed = _ADD_PAST((lo, other_lo), low, DOWN)
    if not high_closed and is_float(high) and low < high and closing():
        high_closed = _ADD_PAST((hi, other_hi), high, UP)
    return kernel.piece(low, high, low_closed, high_closed)


def _ends_apart(pieces: List[Piece]) -> bool:
    """
    is no piece of the two operands so narrow that two corners of a box can round to one double? a quick test in
    doubles, True only if that is proved

    say every finite end is at most T in size, and a piece that is no point is wider than W. every other corner of a box
    differs from the box's start, and from its end, by the width of one of its pieces or of both, so by more than W.
    corners are at most 2T in size, where neighbouring doubles are at most `2T * 2**-52` apart, or 2**-1074 if that is
    more, and two numbers that round to one double are no further apart than that. so `W > T * 2**-51 + 2**-1074` is
    enough. what is tested is the width of the ends' doubles: rounding two ends and their difference moves it by at most
    `T * 2**-51 + 2**-1074`. so `width > T * 2**-49` is enough, with T at least 1e-290, where `T * 2**-51` is far above
    2**-1074 (subnormal ends alone never pass), and below 2**1021, where no sum overflows
    """
    top, narrowest = 1e-290, math.inf
    try:
        for lo, _, hi, _ in pieces:
            low, high = float(lo), float(hi)
            if low != high:
                narrowest = min(narrowest, high - low)
            elif lo != hi:
                return False
            for size in (abs(low), abs(high)):
                if top < size < math.inf:
                    top = size
    except OverflowError:  # an exact end past the doubles
        return False
    return top < 2.0 ** 1021 and narrowest > top * 2.0 ** -49


def _boxes_apart(boxes: List[Pair]) -> bool:
    """
    is the union of the rounded boxes the exact union with each end rounded by its own type? each box is a point or
    wider than a rounding (`_ends_apart`). rounding keeps the order of numbers with different doubles, so only ends
    with one double matter. so does no corner inside a box: it has another double than that box's own two ends, which
    it lies between, so where it could round onto an end of another box, this box reaches past that end and covers it.
    exact ends alone are not rounded. float ones alone are all that double, and no gap closes or opens there unless a
    box starts and another ends at it. any other mix of ends is worked out exactly
    """
    # a double -> the ends there, of these bits: 1 exact, 2 a float start, 4 a float end, 8 a float point
    seen: Dict[float, int] = {}
    for start, end in boxes:
        low, high = float(start[0]), float(end[0])
        if not is_infinite(low):
            bit = 1 if type(start[0]) is not float else 8 if low == high else 2
            seen[low] = seen.get(low, 0) | bit
        if not is_infinite(high):
            bit = 1 if type(end[0]) is not float else 8 if low == high else 4
            seen[high] = seen.get(high, 0) | bit
    return not any(bits & 6 == 6 or bits & 1 and bits != 1 for bits in seen.values())


def mul(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    return apply_binary(_pick(MUL, outward), a, b)


def div(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    return apply_binary(_pick(DIV, outward), a, b)


def minimum(a: Cuts, b: Cuts) -> Cuts:
    """
    `{min(x, y) : x in a, y in b}`: the points of a that b has a point at or above, and those of b that a has one at
    or above. an exact identity of sets, as `absolute`'s: set operations select cuts and never round, and the kernel's
    tie rule makes an end that an exact and a float number reach exact (D31, D32), whichever operand comes first (IV-79)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(minimum(parse('[3]'), parse('(1, 5)')))  # 3 = min(3, 4)
    '(1, 3]'
    >>> format_cuts(minimum(parse('[0, 1.0]'), parse('[1]'))), format_cuts(minimum(parse('[0, 1.0]'), parse('(1, 2]')))
    ('[0, 1]', '[0, 1.0]')
    """
    if not a or not b:
        return apply_binary(MIN, a, b)
    least = kernel.REALS[0]
    return kernel.union(kernel.intersection(a, (least, b[-1])), kernel.intersection(b, (least, a[-1])))


def maximum(a: Cuts, b: Cuts) -> Cuts:
    """
    `{max(x, y) : x in a, y in b}`, the mirror of `minimum`

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(maximum(parse('[1.0]'), parse('[1, 2)')))
    '[1, 2)'
    """
    if not a or not b:
        return apply_binary(MAX, a, b)
    greatest = kernel.REALS[1]
    return kernel.union(kernel.intersection(a, (b[0], greatest)), kernel.intersection(b, (a[0], greatest)))


@named_by('fma')
def fma(a: Cuts, b: Cuts, c: Cuts, outward: bool = False) -> Cuts:
    """
    `{x * y + z}`: `add(mul(a, b), c)` computed exactly, then each end a float operand produced rounded
    once. an end only exact operand ends produce stays exact (IV-62): every
    end exact is exact, every end a float is the exact result rounded once (`float_cuts`), and a mix
    rounds only the ends a float reached: outward `round_ends`, typed by the same op on the typed operands,
    to nearest `outer_ends`, so that `x * y + z` of the operands' closed ends lies in the result (IV-83), but for an
    isolated point that exact ends give: it is that exact number alone, not also its double (D-150)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(fma(parse('[0.1]'), parse('[10]'), parse('[-1]')))  # 0.1 is a hair above 1/10
    '[5.551115123125783e-17]'
    >>> format_cuts(fma(parse('[1.5, 2]'), parse('[1]'), parse('[1/3]')))  # 7/3 is 2 * 1 + 1/3, no float in it
    '[1.8333333333333333, 7/3]'
    """
    if not a or not b or not c:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='fma')
        return kernel.EMPTY
    with recorded() as given:  # by the product and by the sum: one warning, fma's
        product = mul(exact_cuts(a), exact_cuts(b))
        result = add(product, exact_cuts(c)) if product else kernel.EMPTY
    if given:
        issue(given[0])
    if not result:
        return kernel.EMPTY
    if not any(has_finite_float(x) for x in (a, b, c)):
        return result
    if not mixed(a, b, c):
        return float_cuts(result, outward)
    with silenced(Warning):  # the exact call above has warned already
        if outward:
            return round_ends(result, exact_ends(add(mul(a, b, outward=True), c, outward=True)), outward)
        products = _product_corners(a, b)
        if product[0].value == product[-1].value == 0:  # a or b is {0}, and the other can hold an exact 0 inside
            products += finite_ends(mul(a, b))
    addends = finite_ends(c)
    corners = ((p + z, pc and zc, pf or zf, p_side + z_side)
               for p, pc, pf, p_side in products for z, zc, zf, z_side in addends)
    return outer_ends(result, by_double(result, corners))


# ONE END AT A TIME (IV-62): an op whose exact result is computed once and rounded after

def mixed(*operands: Cuts) -> bool:
    """
    do the operands' finite ends hold a float and an exact number both? only then can a result end be
    exact while another is rounded: every finite end a float makes every finite result end a float, as
    before (the 1788 layer's operands are all doubles), and no float leaves the exact result as it is
    """
    types = {type(cut[0]) for cuts in operands for cut in cuts}  # an infinity is a float too
    if len(types) == 1 or float not in types:
        return False
    kinds = {is_float(cut.value) for cuts in operands for cut in cuts if not is_infinite(cut.value)}
    return kinds == {True, False}


# to nearest: each corner rounded by its own type, and the outermost taken (IV-83)

# the op's exact value at one end of each operand, closed (attained), a float among those ends, and which end of its box
# it is: below 0 a start, above 0 an end, 0 the one point, or a value the result holds. inside the box the side says
# nothing and does no harm: only an open end of a piece asks for it (`outer_ends`)
Corner = Tuple[Value, bool, bool, int]
# an end of the exact result -> the corners that can round onto or past that end
Near = Callable[[Value], List[Corner]]
# (*corner, is a start) -> its rounded value, closed
CornerEnd = Callable[[Value, bool, bool, bool], Tuple[Value, bool]]


def finite_ends(cuts: Cuts) -> List[Corner]:
    """the finite ends of the pieces, each at its exact value, a point's once"""
    return _corners(kernel.pieces(cuts))


def _corners(pieces: Iterable[Piece]) -> List[Corner]:
    out = []
    for lo, lo_closed, hi, hi_closed in pieces:
        point = lo == hi
        if not is_infinite(lo):
            out.append((_exactly_valued(lo), lo_closed, is_float(lo), 0 if point else -1))
        if not (point or is_infinite(hi)):
            out.append((_exactly_valued(hi), hi_closed, is_float(hi), 1))
    return out


def _product_corners(a: Cuts, b: Cuts) -> List[Corner]:
    """the finite products of an end of a and one of b, an infinite end times 0 (the limit, typed by the 0) too.
    a piece that is an infinity alone has none: its products are infinite however near 0 the other factor is"""
    out: List[Corner] = []
    xs, ys = [[_exact_ends(p) for p in kernel.pieces(s) if not (p[0] == p[2] and is_infinite(p[0]))] for s in (a, b)]
    for x_ends in xs:
        for y_ends in ys:
            box = []
            for x, xc, xf in x_ends:
                for y, yc, yf in y_ends:
                    closed = (xc and yc) or (xc and x == 0) or (yc and y == 0)
                    v = _mul(x, y)
                    box.append((0 if v is None else v, closed, xf or yf))
            low, high = min(v for v, _, _ in box), max(v for v, _, _ in box)
            out += [(v, closed, from_float, (v == high) - (v == low)) for v, closed, from_float in box
                    if not is_infinite(v)]
    return out


def _exact_ends(p: Piece) -> List[Tuple[Value, bool, bool]]:
    lo, lo_closed, hi, hi_closed = p
    ends = ((lo, lo_closed),) if lo == hi else ((lo, lo_closed), (hi, hi_closed))
    return [(v, closed, False) if is_infinite(v) else (_exactly_valued(v), closed, is_float(v)) for v, closed in ends]


def by_double(exact: Cuts, corners: Iterable[Corner]) -> Near:
    """
    the corners that count at an end v of the exact result, for a corner that is kept, if exact, or rounded to nearest:
    those with v's own double, and no others. say v is a start, so a corner w of its piece has w >= v. w counts
    if its end e(w), w or rd(w), is at or before v's, e(v). rd is monotone and rd(rd(x)) = rd(x), so
    rd(w) = rd(e(w)) <= rd(e(v)) = rd(v) <= rd(w): one double. there is no tolerance in it, so it holds as it is for
    subnormals, where a rounding moves a value by a large part of itself, and past the largest double (rd is inf)
    """
    groups: Dict[float, List[Corner]] = {_double(cut.value): [] for cut in exact}
    for corner in corners:
        group = groups.get(_double(corner[0]))
        if group is not None:
            group.append(corner)
    return lambda v: groups[_double(v)]


def _rounded_corner(v: Value, closed: bool, from_float: bool, start: bool) -> Tuple[Value, bool]:
    return (_double(v) if from_float else v), closed


def outer_ends(exact: Cuts, near: Near, end: CornerEnd = _rounded_corner,
               holds: Optional[Callable[[float], bool]] = None) -> Cuts:
    """
    the exact result of an op of mixed operands, to nearest: each end is the outermost of the corners, each rounded by
    its own type (`outer_end`). rounding only the exact result's own end is not enough: an exact corner a hair
    inside a float one is lost where the float one rounds inward past it (`-3.1 * -4.5 + 1/10` is a hair above 14.05,
    beside an exact one). a point an exact corner gives as an exact number is that number alone (D-31, D-150)

    every finite end of `exact` is a corner's value, and all corners near an end are asked, but for one no box of the
    piece gives: where two pieces leave out one number between them (`..., 8/5) | (8/5, ...`), one's end is the other's
    start, and a corner there belongs to the piece on its own box's side

    an open end whose double is in the exact result is closed (D-175). `holds(d)` says so where `exact` is not the
    result itself (hypot's squares)
    """
    out = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(exact):
        starts = [corner for corner in near(lo) if _in_piece(corner, lo, hi)]
        if lo == hi and any(not from_float for _, _, from_float, _ in starts):
            value, _ = end(lo, True, False, True)
            if not isinstance(value, float):
                out.append(kernel.piece(value, value))
                continue
        ends = [corner for corner in near(hi) if _in_piece(corner, lo, hi)]
        low, low_closed = outer_end(lo, lo_closed, True, starts, end)
        high, high_closed = outer_end(hi, hi_closed, False, ends, end)
        if low == high:  # rounding squeezed the piece to one point: it keeps it (`round_piece`)
            low_closed = high_closed = True
        out.append(kernel.piece(low, high, low_closed, high_closed))
    return close_ends(kernel.normalize(out), holds or partial(kernel.contains_point, exact))


def _in_piece(corner: Corner, lo: Value, hi: Value) -> bool:
    v, _, _, side = corner
    return (lo < v or lo == v and side <= 0) and (v < hi or v == hi and side >= 0)


def outer_end(v: Value, closed: bool, start: bool, corners: Iterable[Corner], end: CornerEnd = _rounded_corner,
              found: Optional[Tuple[Value, bool]] = None) -> Tuple[Value, bool]:
    """
    the outermost end the corners give at the end v of an exact piece, all of them in that piece; `found`, an end
    already known, counts with them, and an infinite v is itself one. of equal ends closed wins, and the type is exact
    only if the end is v, the same number, not where another number rounds onto an exact one (D-31)
    """
    if found is None and is_infinite(v):
        found = v, closed
    best, best_closed = found or (v, False)
    rank = 0 if found else 3  # of equal ends: 0 the number v itself, 1 a float, 2 another exact number, 3 none yet
    for value, corner_closed, from_float, _ in corners:
        at_end = not from_float and value == v
        # v is one number whichever corner attains it
        got, got_closed = end(value, closed if at_end else corner_closed, from_float, start)
        got_rank = 1 if isinstance(got, float) else 0 if at_end else 2
        if rank == 3 or (got < best if start else got > best):
            best, best_closed, rank = got, got_closed, got_rank
        elif got == best:
            best_closed = best_closed or got_closed
            if got_rank < rank:
                best, rank = got, got_rank
    return best, best_closed


# outward, and where an end has one corner

ExactEnd = Callable[[Value, bool, bool], bool]  # (value, is a start, closed) -> keep it exact?


def exact_ends(probe: Cuts) -> ExactEnd:
    """
    the ends an op's probe (the op on the TYPED operands, outward) gives as exact numbers: there an
    all-exact corner gave the end (an exact corner beats a float one of the same value, D31). an end of
    the exact result that the probe has too, at the same value and side, is that corner's, so it stays
    exact; any other end was reached only through a float, so it is rounded
    """
    kept = {(cut.value, cut.side) for cut in probe if not is_infinite(cut.value) and not is_float(cut.value)}

    def keep(value: Value, start: bool, closed: bool) -> bool:
        side = (Side.BELOW if closed else Side.ABOVE) if start else (Side.ABOVE if closed else Side.BELOW)
        return (value, side) in kept
    return keep


def round_ends(exact: Cuts, keep: ExactEnd, outward: bool) -> Cuts:
    """
    `float_cuts(exact, outward)`, except that a finite end `keep` accepts stays as it is, exact. every
    end is the exact result's own end or that end rounded as `float_cuts` rounds it, so the result is
    never wider than `float_cuts` gives and (outward) always holds the exact result. to nearest, an open end whose
    double is in `exact` is closed (D-175)
    """
    out = []
    for exact_lo, lo_closed, exact_hi, hi_closed in kernel.pieces(exact):
        lo, lo_closed = _round_end(exact_lo, lo_closed, True, keep, outward)
        hi, hi_closed = _round_end(exact_hi, hi_closed, False, keep, outward)
        if exact_lo == exact_hi and not is_infinite(exact_lo) and (lo is exact_lo or hi is exact_hi):
            lo = hi = exact_lo  # a point one end of which an exact corner gives (kept, not rounded) is that exact point (D31)
        if lo == hi:  # rounding squeezed the piece to one point: it keeps it (`round_piece`)
            lo_closed = hi_closed = True
        elif lo > hi:  # to nearest, a rounded end beside an exact one can cross it (`functions._settled`)
            lo, lo_closed, hi, hi_closed = hi, hi_closed, lo, lo_closed
        out.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    result = kernel.normalize(out)
    return result if outward else close_ends(result, partial(kernel.contains_point, exact))


def _round_end(v: Value, closed: bool, start: bool, keep: ExactEnd, outward: bool) -> Tuple[Value, bool]:
    if is_infinite(v) or is_float(v) or keep(v, start, closed):
        return v, closed
    if not outward:
        return round_rational(v, NEAREST), closed  # to nearest a flag stays; `round_ends` closes an end after (D-175)
    rounded = round_rational(v, DOWN if start else UP)
    return rounded, closed and rounded == v


def power(a: Cuts, n: int, outward: bool = False) -> Cuts:
    """
    `a ** n` for an int n (bool is refused)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(power(parse('[-2, 1)'), 2))
    '[0, 4]'
    >>> format_cuts(power(parse('[-2, 1)'), -1))
    '{ [-inf, -1/2] , (1, inf] }'
    """
    if isinstance(n, bool) or not isinstance(n, Integral) or is_numpy_time(n):  # a timedelta64 is numpy's Integral
        raise TypeError(f'the exponent must be an int, got {type(n).__name__}')
    n = int(n)
    if not a:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='**')
        return kernel.EMPTY
    if n == 0:
        return below(1), above(1)
    if any(not is_float(c.value) and not is_infinite(c.value) and _too_long(c.value, n) for c in a):
        warn(PowerLimitWarning, f'the power of an exact operand is longer than '
                                f'{elementary.EXACT_RESULT_LIMIT} bits, so its tightest float enclosure '
                                f'was returned', op='**', operands=[int_text(n)])
    result = apply_unary(_power_descriptor(n, outward), a)
    if n > 0 and n % 2 == 0 and kernel.contains_point(a, 0):
        result = _exact_minimum(result)  # D35 (c): the 0 the operand reaches is the function's, an exact 0
    return result


def _exact_minimum(result: Cuts) -> Cuts:
    """
    the result of an even power of an operand that holds 0: its lowest piece starts at 0, closed, and that
    0 is the function's minimum, reached, so the exact 0 (D35 (c)), not the 0.0 of a float operand's end
    (`M(0.0, 1.0) ** 2` is `[0, 1.0]`, as `abs(M(0.0, 1.0)) ** 2` is). a point `[0.0]` is the exact point
    """
    return tuple(Cut(0, cut.side) if i < 2 and cut.value == 0 else cut for i, cut in enumerate(result))


# CANCELLATION (ieee 1788's cancelMinus and cancelPlus, D13)

_REAL_LINE: Cuts = (above(-math.inf), below(math.inf))  # (-inf, inf): the finite points
_MINUS_INF: Cuts = (below(-math.inf), above(-math.inf))  # [-inf]
_PLUS_INF: Cuts = (below(math.inf), above(math.inf))  # [inf]


def cancel_minus(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    """
    the Minkowski difference: the largest `X` with `b + X ⊆ a`, where `+` is `add` above

    **the definition.** `add` is the set of values of the defined pairs, so `b + X` is the union of
    the `{x} + b` over `x ∈ X`, and the largest `X` is exactly the set of the `x` that fit,
    `X = {x : {x} + b ⊆ a}`, which is `∩_{y ∈ b} (a - y)` over the defined pairs. an `X` like that
    exists for any two multi-intervals, so there is no "no answer" case: nothing fits gives `∅`, and
    an empty `b` (every `x` fits, `∅ ⊆ a`) gives the whole line `[-inf, inf]`. for connected,
    bounded, closed operands with `wid a ≥ wid b` it is ieee 1788's `[a1 - b1, a2 - b2]`; where
    1788 answers entire as "no answer" (`a` narrower than `b`, an unbounded operand), ours is a real
    set, often `∅`, and 1788's `cancelMinus [empty] [empty] = [empty]` is ours `[-inf, inf]`

    **the derivation**, finite `x` and the two infinite points apart, since `x + inf` is `inf` for
    every finite `x`, and `inf + -inf` has no value (so that pair drops out of `{x} + b`):

    * finite `x`: `{x} + b` is the real part of `b` shifted by `x`, plus `b`'s infinite points
      unchanged. so a finite `x` fits iff `inf ∈ b ⇒ inf ∈ a`, `-inf ∈ b ⇒ -inf ∈ a`, and
      `x + b_R ⊆ a_R`, the real parts `b_R = b ∩ (-inf, inf)`, `a_R` likewise
    * `x + b_R ⊆ a_R` holds iff it holds for every piece `q` of `b_R`, so the finite `x` are the
      intersection over the pieces `q`. `x + q` is connected, and the pieces `p` of the normalized
      `a_R` are its connected components (two pieces always have a missing point between them), so
      `x + q ⊆ a_R` iff `x + q ⊆ p` for one `p`: a union over the pieces `p`
    * one piece in one piece, `x + q ⊆ p`, as cuts: `start(p) <= start(q) + x` and
      `end(q) + x <= end(p)`, a cut shifted by `x` keeping its side. so `x >= p1 - q1`, where
      `x = p1 - q1` itself fits unless `p` is open there and `q` closed (a closed start of `q` would
      land on the missing point `p1`); likewise `x <= p2 - q2`, closed unless `p` is open there and
      `q` closed. an unbounded side of `q` needs the same side of `p` unbounded and then bounds
      nothing, as does an unbounded side of `p` against a bounded `q`. `p1 - q1 > p2 - q2`
      (`q` wider than `p`) or equal with an open side gives no `x`
    * `x = inf`: `{inf} + b` is `{inf}` unless `b` is `[-inf]` (nothing defined, so it fits), so
      `inf` fits iff `inf ∈ a` or `b = [-inf]`. `x = -inf` mirrors it

    **rounding.** the difference is computed exactly (each float as the Fraction it denotes) and, if
    an operand has a finite float end, rounded once: to nearest, or with `outward=True`
    down at a low end and up at a high one, an end that moved open. an end `p1 - q1` (or `p2 - q2`) of
    two exact ends is not rounded, a float operand elsewhere or not (IV-62). outward is the tightest float
    enclosure of the exact `X`, which is ieee 1788's answer (`cancelMinus` of `[0x1.FFFFFFFFFFFFP+0]`
    and the double 0.1 is the two doubles around the difference, and of `[max]` and `[-max]` is
    `[max, inf]`) and the promise of `OutwardMultiInterval`: every `x` that fits is in it. it is not
    a certificate that `b + X ⊆ a`, which an outward end can break by an ulp; the exact classes are:
    int and Fraction operands (a float as `Fraction(f)`) give `X` exactly

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(cancel_minus(parse('[0, 10]'), parse('[1, 3]')))
    '[-1, 7]'
    >>> format_cuts(cancel_minus(parse('[0, 10)'), parse('[1, 3]')))  # 10 is missing: x + 3 < 10
    '[-1, 7)'
    >>> format_cuts(cancel_minus(parse('[0, 1]'), parse('[0, 2]')))  # nothing fits
    '{}'
    >>> format_cuts(cancel_minus(parse('[0, 1] | [10, 11]'), parse('[0] | [10]')))
    '[0, 1]'
    >>> format_cuts(cancel_minus(parse('(-inf, -1]'), parse('[-1, 5]')))
    '(-inf, -6]'
    >>> format_cuts(cancel_minus(parse('[3]'), parse('{}')))  # every x fits
    '[-inf, inf]'
    """
    x = _fitting(exact_cuts(a), exact_cuts(b))
    if not (has_finite_float(a) or has_finite_float(b)):
        return x
    if not mixed(a, b):
        return float_cuts(x, outward)
    # an end `p1 - q1` of two exact ends stays exact (IV-62)
    if outward:  # the probe runs on the typed operands, each difference with a float rounded outward
        return round_ends(x, exact_ends(_fitting(a, b, probe=True)), outward)
    # no probe to nearest: a float end rounded outward can run into the piece beside it, whose exact end then reads as
    # none (IV-83). `x + q` starts where p does for one pair of pieces alone, so an equal difference is that pair's
    starts, ends = _exact_differences(a[::2], b[::2]), _exact_differences(a[1::2], b[1::2])
    return round_ends(x, lambda v, start, closed: v in (starts if start else ends), outward)


def _exact_differences(a: Cuts, b: Cuts) -> Set[Value]:
    xs, ys = ([cut.value for cut in cuts if not is_float(cut.value) and not is_infinite(cut.value)] for cuts in (a, b))
    return {x - y for x in xs for y in ys}


def cancel_plus(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    """
    `cancel_minus(a, neg(b))`: the largest `X` with `X - b ⊆ a`, ieee 1788's `cancelPlus`

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(cancel_plus(parse('[0, 10]'), parse('[1, 3]')))
    '[3, 11]'
    """
    return cancel_minus(a, neg(b) if b else b, outward)  # neg would warn of an empty operand


def _fitting(a: Cuts, b: Cuts, probe: bool = False) -> Cuts:
    """
    `{x : {x} + b ⊆ a}` for exact operands (see `cancel_minus` for the derivation). `probe` takes typed
    operands and rounds each difference with a float in it outward, a superset whose exact ends are the
    differences of two exact ends (`exact_ends`)
    """
    if not b:
        return kernel.REALS
    has = kernel.contains_point
    parts = []
    if (has(a, math.inf) or not has(b, math.inf)) and (has(a, -math.inf) or not has(b, -math.inf)):
        finite = _REAL_LINE
        a_real = kernel.intersection(a, _REAL_LINE)
        for q in kernel.pairs(kernel.intersection(b, _REAL_LINE)):
            finite = kernel.intersection(finite, kernel.normalize(
                fits for fits in (_piece_fits(p, q, probe) for p in kernel.pairs(a_real)) if fits))
            if not finite:
                break
        parts.append(finite)
    if has(a, math.inf) or b == _MINUS_INF:
        parts.append(_PLUS_INF)
    if has(a, -math.inf) or b == _PLUS_INF:
        parts.append(_MINUS_INF)
    return kernel.union(*parts)


def _piece_fits(p: Pair, q: Pair, probe: bool = False) -> Optional[Pair]:
    """
    the cut pair of the finite `x` with `x + q ⊆ p`, for pieces `p`, `q` of the finite points, or
    None when an unbounded side of `q` meets a bounded one of `p`. the pair may come out empty or
    reversed (`q` wider than `p`), which `kernel.normalize` drops
    """
    (p_start, p_end), (q_start, q_end) = p, q
    if q_start.value == -math.inf:  # q unbounded below: so must p be, and then nothing is bounded
        if p_start.value != -math.inf:
            return None
        start = p_start
    elif p_start.value == -math.inf:
        start = p_start
    else:  # x = p1 - q1 fits unless p is open there and q closed
        missed = p_start.side is Side.ABOVE and q_start.side is Side.BELOW
        value, moved = _difference(p_start.value, q_start.value, DOWN, probe)
        start = Cut(value, Side.ABOVE if missed and not moved else Side.BELOW)
    if q_end.value == math.inf:
        if p_end.value != math.inf:
            return None
        end = p_end
    elif p_end.value == math.inf:
        end = p_end
    else:  # x = p2 - q2 fits unless p is open there and q closed
        missed = p_end.side is Side.BELOW and q_end.side is Side.ABOVE
        value, moved = _difference(p_end.value, q_end.value, UP, probe)
        end = Cut(value, Side.BELOW if missed and not moved else Side.ABOVE)
    return start, end


def _difference(x: Value, y: Value, direction: int, probe: bool) -> Tuple[Value, bool]:
    """`x - y` and whether it was rounded: exactly, or (a probe, a float in it) rounded in `direction`"""
    if not (probe and (is_float(x) or is_float(y))):
        return x - y, False
    exact = Fraction(x) - Fraction(y)
    rounded = round_rational(exact, direction)
    return rounded, rounded != exact
