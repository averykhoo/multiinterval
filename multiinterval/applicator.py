"""
the generic arithmetic applicator: shape first, then attainment

an op is an `OpDescriptor`; `apply_unary` and `apply_binary` take and return cut tuples:

1. split every operand piece at the descriptor's split points (zero for mul, div, reciprocal, abs).
   a piece with 0 strictly inside becomes `[lo, 0]` and `[0, hi]`, both holding the 0; a piece
   that only touches 0, and a degenerate `[0]`, stay whole
2. for each box (one piece per operand), locate the result with every endpoint treated closed: the
   min and max of the op over the box's corners. a corner where the op has no value (`0 * inf`,
   `inf - inf`, `inf / inf`, `0 / 0`) contributes the limit along each non-degenerate edge leaving
   it, and nothing if the box *is* that point (then the call warns once)
3. close each result endpoint iff the box attains it: at a corner inside the box, or along a flat
   edge (`inf + y`, `0 * y`, `x / inf`, `x / 0`) whose fixed coordinate is inside the box. for a
   finite endpoint of an injective op only the corner can do it, which is the corner-flag rule;
   infinite endpoints and flat spots need the edges
4. union the boxes and normalize. a rounded box end can miss its neighbour, so to nearest, with a float
   among the operands, the descriptor's `settle` fills the gaps the exact union does not have (IV-72)

attainment is decided per box, exactly, which gives the same union as deciding it against the full
operands. the face rule assumes what holds for `+ - * /` once split at zero: along an edge the op is
either constant or injective, every point without a value is a corner of the box, and an edge
leaving such a corner is constant. an op for which that fails supplies its own `attained`.

infinities are exact points: descriptors evaluate them symbolically, they never go through the
rounding hook, and a pole's sign comes from the side of zero its piece lies on (`dirs` below),
never from a sign bit.
"""
import functools
import math
import os
import sys
import warnings
from contextlib import contextmanager
from contextvars import ContextVar
from itertools import product
from types import FrameType
from typing import Any
from typing import Callable
from typing import Iterable
from typing import Iterator
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple
from typing import Type
from typing import TypeVar

from multiinterval import fmt
from multiinterval import kernel
from multiinterval.cuts import Value
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.errors import IntervalWarning
from multiinterval.errors import PrecisionLimitWarning
from multiinterval.kernel import Cuts
from multiinterval.rounding import closing

Piece = Tuple[Value, bool, Value, bool]
Box = Tuple[Piece, ...]
_Fn = TypeVar('_Fn', bound=Callable[..., Any])


class OpDescriptor(NamedTuple):
    """
    how the applicator evaluates one op

    * `fn(*args)`: the op at one point of the extended reals; `None` where it has no value
    * `monotone`: a direction per argument (+1 / -1) if the op is monotone on every split box; the
      result is then located from two corners instead of all of them
    * `split_points`: values every operand piece is split at
    * `attained(v, box) -> bool`: replaces the face rule (see the module docstring) if given
    * `rounded`: `(fn_down, fn_up)`, used for a corner whose operands are all finite and at least one
      is a float, and for a corner whose `fn` value is an `Unbuilt` (pown's power of exact operands
      too long to build); `None` is the identity. other exact corners and infinite operands never go
      through it
    * `pole(args, dirs)`: the value where `fn` has none but a limit from the piece's side does
      (`x / 0`); `dirs[i]` is +1 / -1 if piece i extends above / below `args[i]`, 0 if degenerate
    * `settle(desc, operands, split, empty_boxes, boxes, union)`: called when more than one box has a value,
      with the operands' split pieces, the boxes without a value, the others' cut pairs (in the order of the
      product of `split`) and their union; it returns the op's result
    * `compare(args, d, want)`: given by a descriptor whose `rounded` or `fn` rounds to nearest: whether the exact
      value at `args` is below the double d (`want` < 0) or above it (`want` > 0), so that an open end whose double
      is inside the exact image is closed (D-175)
    * `written`: the op as the caller writes it, for its warnings, where that is not `name`
    * `given`: fixed operands that are not cuts (pown's exponent), for its warnings
    """
    name: str
    fn: Callable[..., Optional[Value]]
    monotone: Optional[Tuple[int, ...]] = None
    split_points: Tuple[Value, ...] = ()
    attained: Optional[Callable[[Value, Box], bool]] = None
    rounded: Optional[Tuple[Callable[..., Value], Callable[..., Value]]] = None
    pole: Optional[Callable[[tuple, tuple], Optional[Value]]] = None
    settle: Optional[Callable[..., Cuts]] = None
    written: str = ''
    given: Tuple[int, ...] = ()
    compare: Optional[Callable[[tuple, float, int], bool]] = None


class Unbuilt:
    """
    a corner value too long to build exactly (`ops._NotADouble` is the one kind): it stands for a
    finite value that equals no double and no other corner, so its corner always goes through the
    descriptor's rounding hooks, exact operands included, and attains nothing
    """
    __slots__ = ()


# SCALAR HELPERS (shared with ops.py)

def is_infinite(x: Any) -> bool:
    return x == math.inf or x == -math.inf


def sign(x: Any) -> int:
    return (x > 0) - (x < 0)


def int_text(n: int) -> str:
    """
    `str(n)`, or the sign and bit length of an n past 18 digits: python refuses to write an int of more than
    4300 digits as a string

    >>> int_text(-3), int_text(-(2 ** 20000))
    ('-3', '-<a 20001-bit int>')
    """
    if abs(n) < 10 ** 18:
        return str(n)
    return f"{'-' if n < 0 else ''}<a {abs(n).bit_length()}-bit int>"


def signed_inf(s: int) -> float:
    return math.inf if s > 0 else -math.inf


# ENTRY POINTS

def apply_unary(desc: OpDescriptor, a: Cuts) -> Cuts:
    """
    >>> from multiinterval.ops import RECIPROCAL
    >>> fmt.format_cuts(apply_unary(RECIPROCAL, fmt.parse('[-1, 1]')))
    '{ [-inf, -1] , [1, inf] }'
    """
    return _apply(desc, (a,))


def apply_binary(desc: OpDescriptor, a: Cuts, b: Cuts) -> Cuts:
    """
    >>> from multiinterval.ops import MUL
    >>> fmt.format_cuts(apply_binary(MUL, fmt.parse('[0, 1]'), fmt.parse('(2, 3)')))
    '[0, 3)'
    """
    return _apply(desc, (a, b))


# set while `derivative`, `gradient` or `jacobian` runs (IV-92, IV-98): an object whose `overflowed` `note_overflow`
# sets. it changes no result
WATCH: ContextVar = ContextVar('multiinterval_overflow_watch', default=None)


def note_overflow(poles: bool, operands: Tuple[Cuts, ...], result: Cuts) -> None:
    """flags `WATCH` if `result` reaches ±inf from finite operands, and, for an op with `poles`, from operands none of
    which holds 0, where its pole is. it misses an overflow before it takes a pole for one"""
    watch = WATCH.get()
    if watch is None or not result or (result[0].value != -math.inf and result[-1].value != math.inf):
        return
    for cuts in operands:
        if is_infinite(cuts[0].value) or is_infinite(cuts[-1].value):
            return
        if poles and any(lo <= 0 <= hi for lo, _, hi, _ in kernel.pieces(cuts)):
            return
    watch.overflowed = True


def _apply(desc: OpDescriptor, operands: Tuple[Cuts, ...]) -> Cuts:
    if not all(operands):
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op=desc.written or desc.name)
        return kernel.EMPTY
    split = [split_pieces(kernel.pieces(cuts), desc.split_points) for cuts in operands]
    out = []
    empty_boxes = []
    for box in product(*split):
        result = evaluate_box(desc, box)
        if result is None:
            empty_boxes.append(box)
        else:
            lo, lo_closed, hi, hi_closed = result
            out.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    if empty_boxes:
        shown = [fmt.format_piece(*kernel.piece(lo, hi, lo_c, hi_c)) for lo, lo_c, hi, hi_c in empty_boxes[0]]
        warn(IndeterminateResultWarning,
             'a part of the operands has no value at any point (an indeterminate form, or a pole with no side), so '
             'that part contributes nothing', op=desc.written or desc.name,
             operands=shown + [int_text(n) for n in desc.given])
    union = kernel.normalize(out)
    note_overflow(desc.pole is not None, operands, union)
    if desc.settle is not None and len(out) > 1:
        return desc.settle(desc, operands, split, empty_boxes, out, union)
    return union


# SPLITTING

def split_pieces(pieces: Any, points: Any) -> List[Piece]:
    """
    split each piece at every point strictly inside it; the point goes into both halves

    >>> split_pieces([(-1, False, 2, True), (0, True, 0, True)], (0,))
    [(-1, False, 0, True), (0, True, 2, True), (0, True, 0, True)]
    """
    out = []
    for p in pieces:
        parts = [p]
        for s in points:
            parts = [half for lo, lo_c, hi, hi_c in parts
                     for half in (((lo, lo_c, s, True), (s, True, hi, hi_c)) if lo < s < hi
                                  else ((lo, lo_c, hi, hi_c),))]
        out.extend(parts)
    return out


# ONE BOX

def evaluate_box(desc: OpDescriptor, box: Box) -> Optional[Piece]:
    """
    the image of one box as `(lo, lo_closed, hi, hi_closed)`, or None if no point of it has a value

    >>> from multiinterval.ops import ADD
    >>> evaluate_box(ADD, ((math.inf, True, math.inf, True), (1, False, 2, False)))
    (inf, True, inf, True)
    """
    ends = [_ends(p) for p in box]
    corners: Iterable[Any]
    if desc.monotone is None:
        corners = product(*ends)
    else:
        corners = (tuple(e[0] if d > 0 else e[-1] for e, d in zip(ends, desc.monotone)),
                   tuple(e[-1] if d > 0 else e[0] for e, d in zip(ends, desc.monotone)))
    lows: List[Any] = []
    highs: List[Any] = []
    moved: List[Tuple[tuple, Any, Any]] = []  # the corners a float operand rounded: (args, low, high)
    for corner in corners:
        args = tuple(value for value, _, _ in corner)
        dirs = tuple(d for _, _, d in corner)
        value = desc.fn(*args)
        if value is not None:
            if desc.rounded is not None and (_rounds(args) or isinstance(value, Unbuilt)):
                lows.append(desc.rounded[0](*args))
                highs.append(desc.rounded[1](*args))
            else:
                lows.append(value)
                highs.append(value)
            if desc.compare is not None and _rounds(args):
                moved.append((args, lows[-1], highs[-1]))
            continue
        # a pole is an exact infinity: it never goes through the rounding hook
        value = _value(desc, args, dirs)
        if value is not None:
            lows.append(value)
            highs.append(value)
            continue
        # no value here: the limit along each non-degenerate edge leaving the corner
        for i, d in enumerate(dirs):
            if d:
                beside = _put(args, i, _stand_ins(box[i])[0])
                limit = _value(desc, beside, _put(dirs, i, 0))
                if limit is not None:
                    if limit == 0 and _rounds(beside):
                        limit = 0.0  # a float's 0 is a float outward too, as at a corner: `(-inf, -2.0) * 0.0` (IV-115)
                    lows.append(limit)
                    highs.append(limit)
    if not lows:
        return None
    lo = min(lows, key=lambda v: (v, _is_float(v)))
    hi = max(highs, key=lambda v: (v, not _is_float(v)))
    lo_closed, hi_closed = _attained(desc, box, ends, lo), _attained(desc, box, ends, hi)
    if lo == hi and not (lo_closed and hi_closed):
        # a box with a value is never empty. exactly, a single-valued box attains that value; this
        # is a float piece that rounding (underflow, overflow, absorption) squeezed to one point,
        # and the piece keeps that point (D-26)
        lo_closed = hi_closed = True
    elif desc.compare is not None and lo < hi and closing():
        # D-175: a rounding that moved an end into the box's image leaves a double of the image there. the corners
        # that gave the end say so; the other side of d is in the image, as d is short of the other rounded end
        if not lo_closed and _is_float(lo):
            lo_closed = any(low == lo and desc.compare(args, lo, -1) for args, low, _ in moved)
        if not hi_closed and _is_float(hi):
            hi_closed = any(high == hi and desc.compare(args, hi, 1) for args, _, high in moved)
    return lo, lo_closed, hi, hi_closed


def _attained(desc: OpDescriptor, box: Box, ends: Any, v: Any) -> bool:
    if desc.attained is not None:
        return desc.attained(v, box)
    for corner in product(*ends):
        if all(closed for _, closed, _ in corner):
            if _value(desc, tuple(c[0] for c in corner), tuple(c[2] for c in corner)) == v:
                return True
    # an edge: one coordinate free over its open piece, the others fixed at a closed end. the op is
    # constant along it or injective, so equal values at two stand-ins mean it is flat
    for i, free in enumerate(box):
        if free[0] == free[2]:
            continue
        for fixed in product(*(e for j, e in enumerate(ends) if j != i)):
            if not fixed or not all(closed for _, closed, _ in fixed):
                continue
            args = tuple(c[0] for c in fixed)
            dirs = tuple(c[2] for c in fixed)
            if all(_value(desc, args[:i] + (t,) + args[i:], dirs[:i] + (0,) + dirs[i:]) == v
                   for t in _stand_ins(free)):
                return True
    return False


def _ends(p: Piece) -> Tuple[Tuple[Value, bool, int], ...]:
    """the distinct ends of a piece as `(value, closed, direction into the piece)`"""
    lo, lo_closed, hi, hi_closed = p
    if lo == hi:
        return (lo, True, 0),
    return (lo, lo_closed, 1), (hi, hi_closed, -1)


def _stand_ins(p: Piece) -> Tuple[int, ...]:
    """
    two finite points with the sign of the open piece (it lies on one side of zero once split,
    or crosses it for add/sub). along an edge from a special value only that sign matters
    """
    lo, _, hi, _ = p
    return (1, 2) if lo >= 0 else (-1, -2) if hi <= 0 else (-1, 1)


def _value(desc: OpDescriptor, args: Any, dirs: Any) -> Any:
    value = desc.fn(*args)
    if value is None and desc.pole is not None:
        value = desc.pole(args, dirs)
    return value


def _put(t: tuple, i: int, x: Any) -> tuple:
    return t[:i] + (x,) + t[i + 1:]


def _is_float(v: Any) -> bool:
    return isinstance(v, float) and not is_infinite(v)


def _rounds(args: Any) -> bool:
    return all(not is_infinite(x) for x in args) and any(isinstance(x, float) for x in args)


# WARNINGS

_PACKAGE_DIR = os.path.normcase(os.path.dirname(os.path.abspath(__file__))) + os.sep


# the categories silenced in this thread or task: a ContextVar, not warnings.catch_warnings, which mutates the
# process-wide filters (not thread-safe before python 3.14), so another thread's warnings were silenced too
_SILENCED: ContextVar = ContextVar('multiinterval_silenced_warnings', default=())


@contextmanager
def silenced(*categories: Type[Warning]) -> Iterator[None]:
    """the library's warnings of these categories (and their subclasses) are not issued, in this thread or task
    only, inside the block; blocks nest"""
    token = _SILENCED.set(_SILENCED.get() + tuple(categories))
    try:
        yield
    finally:
        _SILENCED.reset(token)


# the name the library's warnings are given in this thread or task, over their own ('': their own)
_NAMED: ContextVar = ContextVar('multiinterval_warning_name', default='')


@contextmanager
def naming(op: str) -> Iterator[None]:
    """
    the library's warnings inside the block are about `op`, what the caller wrote, not the internal op that found
    them (IV-102); blocks nest, the outermost naming
    """
    if _NAMED.get():
        yield
        return
    token = _NAMED.set(op)
    try:
        yield
    finally:
        _NAMED.reset(token)


def named_by(op: str) -> Callable[[_Fn], _Fn]:
    """
    the function run inside `naming(op)`. not `naming` as a decorator: contextlib's frame, outside the package,
    would take the warning's line from the caller
    """
    def decorate(fn: _Fn) -> _Fn:
        @functools.wraps(fn)
        def call(*args: Any, **kwargs: Any) -> Any:
            with naming(op):
                return fn(*args, **kwargs)
        return call  # type: ignore[return-value]  # the same signature as fn's
    return decorate


# the warnings `recorded` collects in this thread or task instead of issuing them (None: not recording)
_RECORDED: ContextVar = ContextVar('multiinterval_recorded_warnings', default=None)


@contextmanager
def recorded() -> Iterator[List[IntervalWarning]]:
    """
    yields a list that collects the library's warnings instead of issuing them, in this thread or task only, inside
    the block (no process-wide filter is touched, as with `silenced`); what `silenced` drops is not recorded; blocks
    nest, the innermost collecting. the caller re-issues what it keeps with `issue`
    """
    seen: List[IntervalWarning] = []
    token = _RECORDED.set(seen)
    try:
        yield seen
    finally:
        _RECORDED.reset(token)


def certain(fn: Callable[..., Any], *args: Any) -> Any:
    """`fn(*args)`, or None where it gave up on the value (`PrecisionLimitWarning`); its warnings are not issued"""
    with recorded() as given:
        value = fn(*args)
    return None if any(isinstance(w, PrecisionLimitWarning) for w in given) else value


def warn(category: Type[IntervalWarning], message: str, op: str = '', operands: Iterable[str] = ()) -> None:
    """
    issues `category` with the text `op: message` (`naming` overrides op; no op, no prefix). `message` holds no operand
    values, so one line's warnings have one text (IV-101): `operands` go on the warning, and in a note
    """
    silenced_here = _SILENCED.get()
    if silenced_here and issubclass(category, silenced_here):
        return
    op = _NAMED.get() or op
    warning = category(f'{op}: {message}' if op else message)
    warning.op = op
    if operands:
        warning.operands = tuple(operands)
        warning.add_note(f"operands: {', '.join(warning.operands)}")
    issue(warning)


def issue(warning: IntervalWarning) -> None:
    """
    warnings.warn, attributed to the first caller outside this package; not issued inside `silenced`, collected
    inside `recorded`
    """
    silenced_here = _SILENCED.get()
    if silenced_here and isinstance(warning, silenced_here):
        return
    collecting = _RECORDED.get()
    if collecting is not None:
        collecting.append(warning)
        return
    frame: Optional[FrameType] = sys._getframe(0)
    level = 1
    while frame is not None and os.path.normcase(frame.f_code.co_filename).startswith(_PACKAGE_DIR):
        frame, level = frame.f_back, level + 1
    warnings.warn(warning, stacklevel=level)
