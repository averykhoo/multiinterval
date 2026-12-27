"""
rounding an exact value to a double: to nearest, down or up

int and Fraction are exact and never rounded by the package on their own; a value is rounded when a
float is involved, or when the exact value is irrational (a function's value, see `multiinterval.elementary`).
the rounding direction is a property of the type that asks for it (`MultiInterval` rounds to nearest,
`OutwardMultiInterval` outward), never an ambient mode.
"""
import contextlib
import math
import sys
from contextvars import ContextVar
from fractions import Fraction
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Optional
from typing import Sequence
from typing import Tuple

from multiinterval import kernel
from multiinterval.kernel import Cuts

DOWN, NEAREST, UP = -1, 0, 1
Told = Tuple[float, Fraction, Fraction]  # a double to nearest and an enclosure of the value rounded to it

MAX = sys.float_info.max
INF = math.inf


def is_infinite(x: Any) -> bool:
    return x == INF or x == -INF


def is_float(x: Any) -> bool:
    """a finite float: the values that are rounded (±inf is exact whatever its python type)"""
    return isinstance(x, float) and not is_infinite(x)


def round_rational(v: Any, direction: int) -> float:
    """
    the double nearest to v (NEAREST, ties to even), the largest double <= v (DOWN) or the smallest
    double >= v (UP), for an exact finite v; ±inf past the float range where the direction allows it

    >>> round_rational(Fraction(1, 10), DOWN), round_rational(Fraction(1, 10), UP)
    (0.09999999999999999, 0.1)
    >>> round_rational(2 ** 1024, NEAREST), round_rational(2 ** 1024, DOWN)
    (inf, 1.7976931348623157e+308)
    """
    try:
        f = float(v)  # int / int and int -> float are correctly rounded in CPython
    except OverflowError:
        positive = v > 0
        if direction == NEAREST or (direction == UP) == positive:
            return INF if positive else -INF
        return MAX if positive else -MAX
    if direction == DOWN and Fraction(f) > v:
        f = math.nextafter(f, -INF)
    elif direction == UP and Fraction(f) < v:
        f = math.nextafter(f, INF)
    return f + 0.0  # no -0.0


def round_value(v: Any, direction: int) -> Any:
    """`round_rational` for a finite value; ±inf and a float as they are"""
    if is_infinite(v) or isinstance(v, float):
        return v
    return round_rational(v, direction)


_CLOSING: ContextVar[bool] = ContextVar('closing', default=True)


def closing() -> bool:
    """whether a rounding closes an open end whose double is in the exact set (D-175): it does but in `unclosed`"""
    return _CLOSING.get()


@contextlib.contextmanager
def unclosed() -> Iterator[None]:
    """
    a block in which no rounding closes an open end (D-175), for a caller that must see the ends as rounding left
    them and closes them itself after (`reverse._reverse`, for D-26)
    """
    token = _CLOSING.set(False)
    try:
        yield
    finally:
        _CLOSING.reset(token)


def close_ends(cuts: Cuts, holds: Callable[[Any], bool]) -> Cuts:
    """
    a nearest result with each open finite float end closed where `holds(d)`, i.e. its double is in the exact set
    (D-175). it changes flags only, and `holds` answers False where it does not know
    """
    if not closing():
        return cuts
    out, changed = [], False
    for lo, lo_closed, hi, hi_closed in kernel.pieces(cuts):
        if not lo_closed and is_float(lo) and holds(lo):
            lo_closed = changed = True
        if not hi_closed and is_float(hi) and holds(hi):
            hi_closed = changed = True
        out.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    return kernel.normalize(out) if changed else cuts


def told_past(told: Sequence[Told], d: float, want: int) -> Optional[bool]:
    """
    whether a value is below the double d (`want` DOWN) or above it (UP), from what its rounding to nearest told
    (`elementary._ziv_telling`): the double r and an enclosure of the value. rounding is monotone, so d = r alone needs
    the side, but an enclosure that holds r answers nothing (None), as does nothing told (IV-112)
    """
    if not told:
        return None
    r, lo, hi = told[0]
    if lo > r:
        return r < d if want == DOWN else r >= d
    if hi < r:
        return r <= d if want == DOWN else r > d
    return None


def close_inward(p: Any, below: Callable[[float], bool], above: Callable[[float], bool]) -> Tuple[Any, bool, Any, bool]:
    """
    `close_ends` for one piece of an exact image that is an interval: `below(d)` and `above(d)` say that the image
    has a value under and over d (D-175). `below` or `above` may give up (False), so the far side is taken without
    asking only where the other end is three doubles away, past what a give-up can be off by
    """
    lo, lo_closed, hi, hi_closed = p
    if closing() and lo < hi:
        if not lo_closed and is_float(lo) and below(lo) and (math.nextafter(lo, INF, steps=3) <= hi or above(lo)):
            lo_closed = True
        if not hi_closed and is_float(hi) and above(hi) and (math.nextafter(hi, -INF, steps=3) >= lo or below(hi)):
            hi_closed = True
    return lo, lo_closed, hi, hi_closed


def round_piece(p: Any, outward: bool) -> Tuple[Any, bool, Any, bool]:
    """
    a piece's finite ends made float. outward, the low end goes down and the high end up, and an end
    that moved is open (nothing attains it). to nearest, a closed end stays closed, and an open end is closed
    where its double is inside the exact piece p (D-175). a piece that rounding squeezes to one point keeps that
    point, closed
    """
    lo, lo_closed, hi, hi_closed = p
    if outward:
        lo_rounded, hi_rounded = round_value(lo, DOWN), round_value(hi, UP)
        lo_closed = lo_closed and lo_rounded == lo
        hi_closed = hi_closed and hi_rounded == hi
    else:
        lo_rounded, hi_rounded = round_value(lo, NEAREST), round_value(hi, NEAREST)
        if closing():
            lo_closed = lo_closed or lo < lo_rounded < hi
            hi_closed = hi_closed or lo < hi_rounded < hi
    if lo_rounded == hi_rounded:
        return lo_rounded, True, hi_rounded, True
    return lo_rounded, lo_closed, hi_rounded, hi_closed


def has_finite_float(cuts: Any) -> bool:
    return any(is_float(cut.value) for cut in cuts)


def exact_cuts(cuts: Cuts) -> Cuts:
    """the same set with every finite float end as the Fraction it denotes"""
    return kernel.normalize(kernel.piece(_exact(lo), _exact(hi), lo_closed, hi_closed)
                            for lo, lo_closed, hi, hi_closed in kernel.pieces(cuts))


def float_cuts(cuts: Cuts, outward: bool) -> Cuts:
    """every finite end rounded to a float (see `round_piece`)"""
    return kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed)
                            for lo, lo_closed, hi, hi_closed in (round_piece(p, outward) for p in kernel.pieces(cuts)))


def _exact(v: Any) -> Any:
    return Fraction(v) if is_float(v) else v
