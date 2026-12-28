"""
interval newton over multi-intervals (H3, the solver stack's first part): `newton(f, x)` encloses
every zero of `f` in `x`, and proves which enclosures hold exactly one

a branch and prune over the pieces of `x`, each a connected set, kept on a stack:

* **prune by range**: `f` is evaluated on the piece as a set; if 0 is not in it, the piece has no zero
* **newton step**, where `f` is C¹ on the piece (below) and the piece is bounded: for a zero `z` and a
  point `m` of the piece, the mean value theorem gives `f(m) + f'(ξ) (z - m) = 0` for a `ξ` between
  them, so in the piece. so `z - m` is in `mul_rev(F', -f(m))`, the `t` with `t * y = -f(m)` for a
  `y` in `F'`, the derivative's set over the piece (`multiinterval.autodiff`). the piece becomes
  `piece ∩ (m + mul_rev(F', -f(m)))`. where `0 ∈ F'` that set has two pieces and so has the result:
  the step splits the piece at the gap in one go, which is what a multi-interval is for (1788's
  `mulRevToPair` gives the same two intervals as a pair; a connected interval type needs both, or
  their hull, the entire line). and `0 / 0` is not empty here, as the division's `[0] / [0]` is
  (D7): `mul_rev([0], [0])` is every `t`, since `t * 0 = 0`, which the theorem needs
* **uniqueness**: if `0 ∉ F'` and the newton set `m + mul_rev(F', -f(m))` is non-empty and inside the
  piece's interior, the piece holds exactly one zero (the interval newton theorem; with `0 ∉ F'` no
  two zeros fit, by rolle). it is kept by every later step, since a step keeps every zero
* **bisection** at the midpoint, where the step removed less than half the piece or could not run;
  a piece spanning more than a factor of 16 in magnitude, above 1 or below it, is split by its
  exponents first (`_magnitude_split`), with no newton step unless it is already within `tol`

a piece is output as a `Root` once its width is at most `tol` (newton may go on past it for a few
steps while it halves the piece, to prove a zero unique), or its zero is proved unique and a step no
longer narrows it, or it cannot be split (no float strictly inside), or after `max_steps` pieces
(then every piece left is output as it is, with a `StepLimitWarning` at the default limit or more).
before a piece is output unproved, a closed end where `f` is exactly 0 is output alone, as a unique
zero: a zero on a split point is a closed end of its piece, and no newton set fits inside the
interior there. a piece over which `f` is the whole line, and also at its split point and both ends
(an overflow: `inf - inf`), is split all the same, for f may say something between the samples; after
`_BLIND` such splits in a row it is output as it is.

**the results are tidied** (`_tidy`, D-181) before they are returned, one run of abutting roots at a
time, with a few more calls of `f`. every zero stays in a root, and a root is `unique` (exactly one distinct
zero, of any multiplicity) only by a proof:

* a run with a proved zero, over which `f` is C¹ and `0 ∉ F'` (strictly monotone, so one zero at
  most), is that proved root alone;
* else a run, or a piece of it, is tried by the proofs of `_leftover`, on its closed hull where that is in
  `x`. with `f` C^k there and `f^(k)` of one strict sign, `k <= 3`: an exact zero of `f, .., f^(k-1)` at a
  rational is the only zero (`_exact_zero`); the signs of `f, .., f^(k)` at both ends count the zeros, to
  none or one (`_by_signs`, budan-fourier), and where `f''` has one sign and the count is two, none or two
  (`_dip`). where `f` has a kink at an exact zero and is strictly monotone on each side, that is the only
  zero (`_kink`);
* what is left is united into one unproved root per run, beside its proved roots. proved single points in
  a continuum of zeros go into it (`_is_flat`);
* the same proofs are then tried on each whole piece of `x` that still has an unproved root, whose ends are
  farther from the zeros, so their signs are clearer (`_whole_pieces`).

a piece over which `F' == {0}` (`f` constant) is not split: it is a continuum of zeros where `f` is exactly 0
at a point of it, and holds none where `f` is not 0 there.

**exact ends are kept short.** on a piece with int or Fraction ends and no float inside, a step is
exact arithmetic, and its ends are several times longer than the last step's: without a limit an
irrational or a multiple zero is never done. so a step's end longer than 256 bits is rounded
outward, within the piece, to 128 significant bits, or to `tol / 2 ** 20` where that is finer
(`_shorten`). what a step gives may always be widened within the piece: no zero is lost, and a
proof was made before the rounding. the ends then lie on a grid, so the narrowing ends
(with `tol=0` it may end early: at a zero some 2 ** 128 times farther from 0 than the piece is wide, the
piece stays as it is)

**C¹, proved by decorations.** the mean value theorem needs `f` differentiable, which an enclosure of
`f'` does not say (`abs` at 0 has one). so `f` is evaluated on a `Dual` of two `DecoratedInterval`s,
and the step runs only where both the value and the derivative are decorated dac or com: every op,
and every op of the chain rule, defined and continuous on the piece (see `multiinterval.autodiff`). where
`f` is not C¹, as `sqrt` at 0, or has a pole or a jump, the pieces are only pruned and bisected

**enclosures.** the pieces are `OutwardMultiInterval`s, so every value encloses; int and Fraction
stay exact. `f` takes one argument and uses the library's ops on it (`+ - * / **`, `abs`, the
elementary functions as methods), with numbers as its constants: it is called with a decorated
`Dual`, and with a single point as an `OutwardMultiInterval`. the library's warnings inside `f` are
not the caller's (a piece the solver made up can be an indeterminate point), so they are silenced

>>> from multiinterval import MultiInterval as M
>>> for root in newton(lambda x: x ** 2 - 2, M(-10, 10)):
...     print(root.unique, root.interval)
True (-1.4142135623730951, -1.414213562373095)
True (1.414213562373095, 1.4142135623730951)
>>> for root in newton(lambda x: x ** 2 - 2, M(-10, 10), max_steps=1):   # the first step, and one proof
...     print(root.unique, root.interval)
True [-10, -0.09999999999999999)
False (0.09999999999999999, 10]
>>> roots = newton(lambda x: x ** 2 - 2 * x + 1, M(-10, 10))   # a double zero, proved after tidying
>>> roots.proved
(Root(interval=OutwardMultiInterval.parse('[1]'), unique=True),)
>>> print(roots.enclosure, roots.unproved, roots.stopped_early)
[1] () False
"""
import itertools
import math
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from numbers import Real
from typing import Any
from typing import Callable
from typing import Iterable
from typing import Iterator
from typing import Optional
from typing import Self
from typing import Tuple

from multiinterval import kernel
from multiinterval.applicator import silenced
from multiinterval.applicator import warn
from multiinterval.autodiff import Dual
from multiinterval.autodiff import _at_points
from multiinterval.autodiff import _closed
from multiinterval.autodiff import _is_defined
from multiinterval.autodiff import _left_over
from multiinterval.autodiff import _parts
from multiinterval.autodiff import _plain_pass
from multiinterval.autodiff import _rows
from multiinterval.autodiff import _values_by_duals
from multiinterval.autodiff import derivative
from multiinterval.cuts import is_numpy_time
from multiinterval.cuts import shown
from multiinterval.decorated import DecoratedInterval
from multiinterval.decorated import Decoration
from multiinterval.errors import IntervalWarning
from multiinterval.errors import StepLimitWarning
from multiinterval.multi_interval import MultiInterval
from multiinterval.multi_interval import OutwardMultiInterval
from multiinterval.reverse import mul_rev


_MAX = 1.7976931348623157e308  # the largest float
_MAX_STEPS = 10_000  # the default `max_steps`; running out of it, or of more, warns (`_warn_step_limit`)
_SPAN = 16  # a piece wider than this factor in magnitude is split in the middle of its exponents
_PAST_TOL = 8  # newton steps on a piece already narrower than tol, to prove its zero unique
_LONG = 256  # an exact end with more bits (numerator and denominator) is rounded outward by `_shorten`
_SHORT = 128  # to so many significant bits, or more where tol asks for them
_ROW_SWEEPS = 4  # sweeps of `_by_rows` over every row and coordinate, while one narrows
_TIDY_ON_STOP = 100  # after max_steps ran out, so many runs of roots at most are tried for a proof by `_tidy`
_BLIND = 6  # splits in a row of a piece over which f says nothing (`_is_blind`), before it is output as it is
_ORDER = 3  # the highest derivative `_leftover` takes
_DIP_STEPS = 8  # newton steps on f' that `_dip` takes to place its point


@dataclass(frozen=True)
class Root:
    """a connected piece of `x` holding every zero of `f` in it that `newton` did not put in another
    piece; `unique`: it holds exactly one distinct zero, proved (False says nothing: none, one or several)"""
    interval: MultiInterval
    unique: bool

    def __iter__(self) -> Iterator[Any]:  # `interval, unique = root`, pinned to these two fields
        return iter((self.interval, self.unique))


class _Stopped:
    """the part of `Roots` and `RootBoxes` that is not about their items"""
    _stopped_early: bool

    @property
    def stopped_early(self) -> bool:
        """whether `max_steps` ran out with work left, whatever the limit (a smaller one than the default does
        not warn): every zero is still in a root, but roots may be wider than `tol` or unproved"""
        return self._stopped_early


class Roots(_Stopped, Tuple[Root, ...]):
    """
    `newton`'s `Root`s in increasing order: a tuple, equal to the plain tuple of them, with what the tuple cannot
    say (D-181). a slice or a sum is a plain tuple; a pickle and a copy keep the class and `stopped_early`
    """

    def __new__(cls, roots: Iterable[Root] = (), stopped_early: bool = False) -> Self:
        self = super().__new__(cls, roots)
        self._stopped_early = stopped_early
        return self

    @property
    def proved(self) -> Tuple[Root, ...]:
        """the roots that hold exactly one distinct zero each (`unique`)"""
        return tuple(root for root in self if root.unique)

    @property
    def unproved(self) -> Tuple[Root, ...]:
        """the other roots: each may hold no zero, one or several"""
        return tuple(root for root in self if not root.unique)

    @property
    def enclosure(self) -> OutwardMultiInterval:
        """the union of the intervals: every zero of `f` in `x` is in it; empty proves there is none"""
        return OutwardMultiInterval().union(*(root.interval for root in self))


def _check_limits(tol: Any, max_steps: Any) -> None:
    """each a real number or a `Decimal`, not nan and not below 0; bool is no number, as elsewhere"""
    for name, limit in ('tol', tol), ('max_steps', max_steps):
        if isinstance(limit, bool) or not isinstance(limit, (Real, Decimal)) or is_numpy_time(limit):
            raise TypeError(f'{name} must be a real number, got {type(limit).__name__}')
        if limit.is_nan() if isinstance(limit, Decimal) else not limit <= math.inf:  # a nan compares false
            raise ValueError(f'{name} must be a number >= 0, got nan')
        if limit < 0:
            raise ValueError(f'{name} must be a number >= 0, got {shown(limit)}')


def _warn_step_limit(max_steps: Any) -> None:
    """
    the warning of a solver that stopped at `max_steps` with work left, at the caller's line. a limit below the
    default is a budget the caller chose, so it says nothing (IV-100). the text is constant
    """
    if max_steps >= _MAX_STEPS:
        warn(StepLimitWarning, 'the solver reached max_steps and stopped early: every zero is still in a returned '
                               'root, but a root may be wider than tol, unproved, or hold no zero. raise max_steps '
                               'or narrow x; where the function is zero on a whole interval, raise tol')


def newton(f: Callable[..., Any], x: Any, *, tol: float = 1e-10, max_steps: float = _MAX_STEPS) -> Roots:
    """
    the zeros of `f` in `x` (a set or a number), as disjoint `Root`s in increasing order, in a `Roots`
    (a tuple, with `proved`, `unproved`, `enclosure` and `stopped_early`): every zero
    of `f` in `x` is in one of them (see the module docstring for the method and what `f` may use). `f`
    may take derivatives, of functions that use its own argument too (`x * derivative(lambda y: x * y, 1)`, or
    `derivative(g, x)` for the critical points of g); one that uses `x.value` there is not seen, its derivative is wrong
    (see `multiinterval.autodiff`), and zeros can be lost. inside a derivative that is still running, an `f` that uses its
    `Dual` raises `NestedDerivativeError`

    `tol` is an **absolute** width, in the units of `x`: a piece no wider is output, after the few
    newton steps past it that may prove its zero (abutting unproved pieces are then united, so a root may
    be wider than `tol`). so a zero at a scale below `tol` can come out
    unproved, in a piece far wider than the zero; lower `tol` to prove it (a proved zero and a piece
    with no float inside stop by themselves, but most continua of zeros are bisected down to `tol`, see below).
    `max_steps` counts **pieces** taken off the stack, not calls of `f`: a piece costs a call on a
    decorated `Dual` over it and, for a newton step, one at a point; one more where `F'` is `{0}`, three more
    where `f` is the whole line over it, and up to two more where it is output unproved (at its closed ends).
    a zero at a point can be one call more, to confirm that `f` is defined there. tidying costs up to some tens
    of calls for each run of roots left unproved and each piece of `x` holding one; after `max_steps` ran out,
    for 100 of them at most.
    a `tol` or `max_steps` that is nan or negative is a ValueError and one that is no real number (a bool, a str) a
    TypeError, before `f` is called. `tol=0`, `tol=math.inf` and `max_steps=math.inf` (no limit) are allowed

    **running out of `max_steps`** outputs the pieces left as they are: every zero is still in a `Root`, but
    some may be wider than `tol`, unproved, or hold no zero. a `max_steps` of the default (10000) or more
    then gives one `StepLimitWarning`; a smaller one is a budget the caller chose, and gives none.
    **a continuum of zeros** comes out as one unproved `Root`, at times with a proved point left beside it. where
    `f` is exactly 0 and `F'` exactly `{0}` over a piece (`abs(x) - x` on `[0, 1]`, or `f` = 0) it is not split
    further. else (`x.sin() - x.sin()`) it is bisected down to `tol`, and a continuum much wider than `tol` runs
    out of `max_steps`: raise `tol`, or keep it out of `x`

    >>> from multiinterval import MultiInterval as M
    >>> [str(r.interval) for r in newton(lambda x: x.sin(), M(-4, 4))]  # -pi, 0, pi
    ['(-3.1415926535897936, -3.141592653589793)', '[0.0]', '(3.141592653589793, 3.1415926535897936)']
    >>> newton(lambda x: x ** 2 + 1, M(-10, 10))   # no zero: pruned by range and by newton
    ()
    >>> newton(lambda x: abs(x), M(-1, 1))   # not C¹ at 0: bisected, onto 0, where f is exactly 0
    (Root(interval=OutwardMultiInterval.parse('[0.0]'), unique=True),)
    """
    _check_limits(tol, max_steps)
    if isinstance(x, Real) and not isinstance(x, bool):
        x = MultiInterval(x)
    if not isinstance(x, MultiInterval):
        raise TypeError(f'expected a MultiInterval or a number, got {type(x).__name__}')
    x = OutwardMultiInterval.from_cuts(x.cuts)
    # the stack: (piece, unique, newton steps taken on it past tol, then the blind splits that made it, if any)
    work: list[Tuple[Any, ...]] = [(piece, False, 0) for piece in reversed(x.pieces)]
    roots = []
    steps = 0
    stopped = False
    with silenced(IntervalWarning):
        while work:
            piece, unique, past, *blind = work.pop()
            steps += 1
            if steps > max_steps:
                roots.append(Root(piece, unique))
                roots.extend(Root(p, u) for p, u, *_ in work)
                stopped = True
                break
            value, slope, smooth = _evaluate(f, piece)
            if 0 not in value:
                continue
            if piece.is_degenerate:
                # a point: its zero is certain when the value is exactly [0]
                roots.append(Root(piece, value == type(value)(0) and _is_zero_at(f, piece.inf)))
                continue
            if _is_all(value) and _is_blind(f, piece):
                # nothing to prune by: split on, but not without end, for f may speak between the samples
                splits = blind[0] if blind else 0
                halves = _bisect(piece, below_one=True) if splits < _BLIND and piece.wid() > tol else None
                if halves is None or unique:
                    roots.append(Root(piece, unique))
                else:
                    work.extend((half, False, 0, splits + 1) for half in reversed(halves))
                continue
            if smooth and slope == type(slope)(0) and (inner := _point_in(piece)) is not None:
                # f is constant on the piece: all zeros, or none, and no smaller piece says more
                at_inner = _value_at(f, inner)
                if at_inner == type(at_inner)(0):
                    roots.append(Root(piece, unique))
                    continue
                if 0 not in at_inner and piece.is_finite:  # an end at infinity is not told of by the point
                    continue
            # a piece wide in magnitude is split by its exponents, not stepped; but one already within
            # tol (below 1 in magnitude) is output next, and a step may still prove its zero first
            wide = _magnitude_split(piece, below_one=True) is not None and piece.wid() > tol
            if smooth and piece.is_finite and not wide:
                point = _point_in(piece)
                if point is not None:
                    narrowed, proved = _newton_step(piece, slope, point, _value_at(f, point), tol)
                    unique = unique or proved
                    if not narrowed:
                        continue
                    if len(narrowed) > 1:
                        work.extend((p, False, past) for p in reversed(narrowed.pieces))
                        continue
                    if unique:
                        # a proved zero is narrowed while newton narrows it (quadratically), past tol
                        if narrowed != piece:
                            work.append((narrowed, True, past))
                        else:
                            roots.append(Root(narrowed, True))
                        continue
                    # newton goes on while it halves the piece, and past tol for _PAST_TOL steps: at
                    # a simple zero it converges quadratically, and a step or two more proves the
                    # zero unique; at a multiple zero only linearly (x ** 2 at 0 by 3/8 a step)
                    width = narrowed.wid()
                    # 2 * width, not wid() / 2: an exact piece wider than the doubles would overflow. a width of
                    # inf (float ends too far apart) says nothing about halving: the piece is bisected
                    if width < math.inf and 2 * width <= piece.wid() and (width > tol or past < _PAST_TOL):
                        work.append((narrowed, False, past + (width <= tol)))
                        continue
                    piece = narrowed
            if piece.wid() <= tol or (halves := _bisect(piece, below_one=True)) is None:
                _finish(f, piece, unique, roots, work)
                continue
            work.extend((half, False, 0) for half in reversed(halves))
        roots.sort(key=lambda root: root.interval.sort_key)
        roots = _tidy(f, roots, x, min(max_steps, _TIDY_ON_STOP) if stopped else math.inf)
    if stopped:
        _warn_step_limit(max_steps)
    return Roots(roots, stopped)


def _is_all(value: MultiInterval) -> bool:
    """whether the set is the whole line, so says nothing"""
    return bool(value) and value.inf == -math.inf and value.sup == math.inf


def _is_blind(f: Callable[..., Any], piece: MultiInterval) -> bool:
    """whether f is the whole line also at the point `_bisect` would split at and at both ends (an infinite one
    taken as the largest float): then smaller pieces seldom say more: `_BLIND` splits in a row at most (D-181)"""
    point = _magnitude_split(piece, below_one=True)
    if point is None or point not in piece:
        point = _point_in(piece)
    if point is None:
        return False
    try:
        return all(_is_all(_value_at(f, min(max(v, -_MAX), _MAX))) for v in (point, piece.inf, piece.sup))
    except Exception:  # an f that raises at an end: go on splitting
        return False


def _tidy(f: Callable[..., Any], roots: list, x: MultiInterval, limit: Any) -> list:
    """
    the roots (sorted, disjoint) with each run of abutting ones reduced, as the module docstring says. every zero
    stays in a root, and a root is unique only by a proof. at most `limit` runs are tried for a proof, the rest
    are only united
    """
    runs: list = []
    for root in roots:
        if runs and _abut(runs[-1][-1].interval, root.interval):
            runs[-1].append(root)
        else:
            runs.append([root])
    tidy = []
    tried = 0
    for run in runs:
        if len(run) == 1 and run[0].unique:
            tidy.extend(run)
            continue
        whole = run[0].interval.union(*(root.interval for root in run[1:]))
        proved = [root for root in run if root.unique]
        attempt = tried < limit
        tried += 1
        if attempt:
            if proved and _monotone(f, whole):
                tidy.append(min(proved, key=lambda root: root.interval.wid()))
                continue
            found = _leftover(f, whole, x)
            if found is not None:
                if proved and len(found) == 1 and found[0].unique:  # the same zero: keep the narrowest
                    found = [min(found + proved, key=lambda root: root.interval.wid())]
                tidy.extend(found)
                continue
        points = [root for root in proved if root.interval.is_degenerate]
        if points and _is_flat(f, run, len(points)):
            proved = [root for root in proved if not root.interval.is_degenerate]
        rest = whole.difference(*(root.interval for root in proved)) if proved else whole
        for piece in rest.pieces:
            found = _leftover(f, piece, x) if attempt and proved else None  # else `piece` is `whole`, tried
            proved.extend([Root(piece, False)] if found is None else found)
        tidy.extend(sorted(proved, key=lambda root: root.interval.sort_key))
    return _whole_pieces(f, tidy, x, limit - tried)


def _whole_pieces(f: Callable[..., Any], roots: list, x: MultiInterval, limit: Any) -> list:
    """
    the proofs tried once more on each piece of `x` that still has an unproved root: its ends are far from the
    zeros, where f's sign is clear and may not be next to them. a proof there replaces the piece's roots, each new
    one cut back to what the old ones enclose. at most `limit` pieces
    """
    out: list = []
    start = tried = 0
    for part in x.pieces:
        stop = start
        while stop < len(roots) and roots[stop].interval.issubset(part):
            stop += 1
        mine, start = roots[start:stop], stop
        if tried < limit and any(not root.unique for root in mine) and [root.interval for root in mine] != [part]:
            tried += 1
            found = _leftover(f, part, x)
            if found is not None:
                enclosed = mine[0].interval.union(*(root.interval for root in mine[1:]))
                mine = [_cut_back(root, mine, enclosed) for root in found]
        out.extend(mine)
    return out


def _cut_back(root: Root, old: list, enclosed: MultiInterval) -> Root:
    """the proved root, narrowed to a proved one of `old` inside it, else to the hull of what `old` encloses of
    it: its zero is in both"""
    for known in old:
        if known.unique and known.interval.issubset(root.interval):
            return known
    meet = root.interval & enclosed
    return Root(meet.hull, True) if meet else root


def _abut(left: MultiInterval, right: MultiInterval) -> bool:
    """whether two disjoint connected sets, `left` first, have no gap between them"""
    return left.sup == right.inf and (left.sup_closed or right.inf_closed)


def _is_flat(f: Callable[..., Any], run: list, points: int) -> bool:
    """
    whether the proved points of a run are taken for a continuum of zeros and given up: f exactly 0 also at the
    middle of an unproved root of it, and, where only one point is proved, `F' == {0}` over that root
    """
    try:
        for root in run:
            if not root.unique and (inner := _point_in(root.interval)) is not None and _is_zero_at(f, inner):
                if points > 1:
                    return True
                _value, slope, smooth = _evaluate(f, root.interval)
                if smooth and slope == type(slope)(0):
                    return True
    except Exception:  # an f that raises there: the proofs are kept
        return False
    return False


def _leftover(f: Callable[..., Any], piece: MultiInterval, x: MultiInterval) -> Optional[list]:
    """
    the proofs tried on a connected set of `x` left unproved, each of them here: the roots that replace it
    (none: it holds no zero), or None where nothing is proved. an f that raises in one leaves it unproved
    (an exception that is no `Exception`, as a KeyboardInterrupt, goes through)
    """
    if piece.is_degenerate or not piece.is_finite:
        return None
    try:
        # the closed hull, so that the ends can be read; the piece alone where its hull leaves x
        over = piece.closed_hull
        if not over.issubset(x):
            over = piece
        value, slope, smooth = _evaluate(f, over)
        if 0 not in value:
            return []
        found = _by_derivatives(f, piece, over, slope) if smooth else None
        return _kink(f, piece, over) if found is None else found
    except Exception:  # e.g. NestedDerivativeError, or an f that cannot be run on the derivative's Duals
        return None


def _derived(g: Callable[..., Any]) -> Callable[..., Any]:
    return lambda t: derivative(g, t)


def _by_derivatives(f: Callable[..., Any], piece: MultiInterval, over: MultiInterval,
                    slope: MultiInterval) -> Optional[list]:
    """
    `_leftover` by the lowest derivative `f^(k)` proved of one strict sign over `over`, f being C^k there by
    decorations (`slope` is `F'`, f C¹); None where there is none up to `_ORDER`, or it settles nothing
    """
    if slope == type(slope)(0):  # constant: no derivative says more
        return None
    derivs = [f]  # f, f', .., f^(k-1)
    top = slope
    for k in range(1, _ORDER + 1):
        if k > 1:
            derivs.append(_derived(derivs[-1]))
            _below, top, smooth = _evaluate(derivs[-1], over)
            if not smooth:
                return None
        if 0 in top or not (top.inf >= 0 or top.sup <= 0):
            continue
        found = _exact_zero(derivs, piece, over)
        if found is None and over.inf_closed and over.sup_closed:
            found = _by_signs(derivs, piece, over, 1 if top.inf >= 0 else -1)
        return found
    return None


def _monotone(f: Callable[..., Any], s: MultiInterval) -> bool:
    """whether f is proved strictly monotone on the finite connected set s, so has one zero there at most: C¹ by
    decorations, and `0 ∉ F'`. False where it cannot be shown, or f raises"""
    if s.is_degenerate or not s.is_finite:  # an isolated point is dac for every f, which proves nothing
        return False
    try:
        _value, slope, smooth = _evaluate(f, s)
    except Exception:  # as in `_leftover`
        return False
    return smooth and 0 not in slope


def _simplest_in(s: MultiInterval) -> Optional[MultiInterval]:
    """the simplest rational of the finite connected set's closed hull, as a point, if it is in the set"""
    q = _simplest_between(Fraction(s.inf), Fraction(s.sup))
    point = OutwardMultiInterval(int(q) if q.denominator == 1 else q)
    return point if point.issubset(s) else None


def _exact_zero(derivs: list, piece: MultiInterval, over: MultiInterval) -> Optional[list]:
    """
    `f^(k)` not 0 over `over`, so f has k zeros there at most, counted with multiplicity (rolle). where
    `f, .., f^(k-1)` are exactly 0 at one rational q, they are all at q: the one zero, and none of the piece if q
    is not in it
    """
    q = _simplest_in(over)
    if q is None or any(_value_at(g, q.inf) != type(q)(0) for g in derivs):
        return None
    return [Root(q, True)] if q.issubset(piece) else []


def _sign(f: Callable[..., Any], v: Any) -> Optional[int]:
    """f's sign at a point where it is known to be defined, asked in exact arithmetic where the float point does
    not tell: 1 or -1, 0 where f is exactly 0, else None"""
    for point in (v, Fraction(v)) if isinstance(v, float) else (v,):
        value = _value_at(f, point)
        if value and 0 not in value:
            if value.inf >= 0:
                return 1
            if value.sup <= 0:
                return -1
        elif value == type(value)(0):
            return 0
    return None


def _changes(signs: list) -> int:
    """the sign changes along the signs, zeros left out"""
    kept = [sign for sign in signs if sign]
    return sum(left != right for left, right in zip(kept, kept[1:]))


def _by_signs(derivs: list, piece: MultiInterval, over: MultiInterval, top: int) -> Optional[list]:
    """
    budan-fourier on the closed `over = [a, b]`, f being C^k there and `f^(k)` of the sign `top`: with V the sign
    changes along `f, .., f^(k)`, the zeros in `(a, b]`, counted with multiplicity, are `V(a) - V(b)` less an even
    number. so 0 is none and 1 is one; a is a zero of its own where f(a) is exactly 0
    """
    a, b = over.inf, over.sup
    rows = []
    for end in (a, b):
        row = []
        for g in derivs:
            sign = _sign(g, end)
            if sign is None:
                return None
            row.append(sign)
        rows.append(row)
    count = _changes(rows[0] + [top]) - _changes(rows[1] + [top])
    at_a, at_b = rows[0][0], rows[1][0]
    if count == 1 and at_b == 0 and b not in piece:  # the one zero of (a, b] is b, which is left out
        count = 0
    cls = type(piece)
    alone = [Root(cls(a), True)] if at_a == 0 and a in piece else []
    if count == 0:
        return alone
    if count == 1:
        if at_b == 0:
            return alone + [Root(cls(b), True)]
        return alone + [Root(piece.difference(cls(a)) if alone else piece, True)]
    if count == 2 and len(derivs) == 2 and at_a == top == at_b:
        return _dip(derivs, piece, over, top)
    return None


def _dip(derivs: list, piece: MultiInterval, over: MultiInterval, bend: int) -> Optional[list]:
    """
    `f''` of the sign `bend` over `over`, so f has two zeros there at most, and f of that sign too at both ends.
    a point p where f has the other strict sign proves two, one each side; a tangent of f that has the sign
    `bend` all over proves none (f is beyond it). points are tried by newton steps on f' toward its zero
    """
    f, slope = derivs
    second = _derived(slope)
    low, high = Fraction(over.inf), Fraction(over.sup)
    start = _simplest_in(over)
    m = (low + high) / 2 if start is None or not low < start.inf < high else Fraction(start.inf)
    cls = type(piece)
    for _ in range(_DIP_STEPS):
        p = int(m) if m.denominator == 1 else m
        if _sign(f, p) == -bend:
            return [Root(piece & cls(-math.inf, p), True),
                    Root(piece & cls(p, math.inf, start_closed=False), True)]
        tangent = _value_at(f, p) + _value_at(slope, p) * (over - p)
        if 0 not in tangent and (tangent.inf >= 0 if bend > 0 else tangent.sup <= 0):
            return []
        turn = _sign(slope, p)
        if not turn:
            return None
        if turn == bend:  # the zero of f' is below m
            high = m
        else:
            low = m
        curve = _value_at(second, p).mid()
        step = float(_value_at(slope, p).mid()) / float(curve)
        near = Fraction(float(m) - step)
        if float(near) == float(m):
            return None
        m = near if low < near < high else (low + high) / 2
    return None


def _kink(f: Callable[..., Any], piece: MultiInterval, over: MultiInterval) -> Optional[list]:
    """
    f exactly 0 at a rational q of `over`, continuous on `over` by decorations, and strictly monotone on each side
    of q: the one zero is q. so for a zero where f has no derivative, or one that is 0
    """
    q = _simplest_in(over)
    if q is None or _value_at(f, q.inf) != type(q)(0):
        return None
    y = _values_by_duals(f, (over,))
    if not isinstance(y, DecoratedInterval) or y.decoration < Decoration.DAC:
        return None
    cls = type(piece)
    sides = (over & cls(-math.inf, q.inf, end_closed=False), over & cls(q.inf, math.inf, start_closed=False))
    if not all(not side or _monotone(f, side) for side in sides):
        return None
    return [Root(q, True)] if q.issubset(piece) else []


def _newton_step(piece: MultiInterval, slope: MultiInterval, point: Any, value: MultiInterval,
                 tol: Any = 0) -> Tuple[MultiInterval, bool]:
    """
    the piece narrowed by one newton step from `point` (f's `value` there, `slope` f''s set over the
    piece), and whether the step proves the piece holds exactly one zero: the newton set is non-empty
    and inside the interior, and `0 ∉ slope`. the last is not implied by the others: a `slope` with
    0 as an isolated point (`{0} ∪ [1, 2]`) gives a bounded newton set, yet rolle's argument needs no
    0 at all. the narrowed piece's long ends are shortened (`_shorten`), the proof is on the set as it was
    """
    image = point + mul_rev(slope, -value)
    return _cut_to(piece, image, tol), bool(image) and 0 not in slope and image.issubset(piece.interior)


def _exponent(v: Any) -> int:
    """the `e` with `2 ** (e - 1) <= abs(v) < 2 ** e`, as `math.frexp` gives it, for an exact v of any size too;
    v is finite and not 0"""
    if isinstance(v, float):
        return math.frexp(v)[1]
    p, q = abs(v.numerator), v.denominator
    e = p.bit_length() - q.bit_length()  # 2 ** (e - 1) < p / q < 2 ** (e + 1)
    return e + (p >= q << e if e >= 0 else p << -e >= q)


def _power_of_two(e: int) -> Any:
    """`2 ** e`, a float where there is one, else exact"""
    if -1074 <= e < 1024:
        return 2.0 ** e
    return 1 << e if e >= 0 else Fraction(1, 1 << -e)


def _cut_to(piece: MultiInterval, image: MultiInterval, tol: Any) -> MultiInterval:
    """`piece ∩ image`, or a set between that and the piece whose exact ends are short (`_shorten`)"""
    cut = piece & image
    short = _shorten(cut, tol)
    return cut if short is cut else piece & short


def _shorten(s: MultiInterval, tol: Any) -> MultiInterval:
    """
    s, with every exact end of more than `_LONG` bits rounded outward to a multiple of a power of two, for
    `_SHORT` significant bits or, where that is finer, for a step of `tol / 2 ** 20`; a point stays. s itself
    where no end is long, so always where the ends are floats. an exact step's ends would grow without a limit
    (see the module docstring); these lie on a grid, which a set narrowed again and again runs out of
    """
    if not any(_is_long(cut.value) for cut in s.cuts):
        return s
    if not isinstance(tol, Fraction):
        try:
            tol = Fraction(float(tol)) if math.isfinite(tol) else 0  # by float: Fraction refuses numpy's float32
        except OverflowError:  # an int past the largest double
            tol = Fraction(tol)
    finest = _exponent(tol) - 20 if tol > 0 else None

    def rounded(v: Any, closed: bool, up: bool) -> Tuple[Any, bool]:
        if not _is_long(v):
            return v, closed
        e = _exponent(v) - _SHORT
        step = Fraction(2) ** (e if finest is None else min(e, finest))
        w = (math.ceil(v / step) if up else math.floor(v / step)) * step
        return (v, closed) if w == v else (int(w) if w.denominator == 1 else w, False)

    pieces = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(s.cuts):
        if lo != hi:
            lo, lo_closed = rounded(lo, lo_closed, up=False)
            hi, hi_closed = rounded(hi, hi_closed, up=True)
        pieces.append(kernel.piece(lo, hi, lo_closed, hi_closed))
    return type(s).from_cuts(kernel.normalize(pieces))


def _is_long(v: Any) -> bool:
    """an exact end of more than `_LONG` bits (±inf is a float)"""
    return not isinstance(v, float) and v.numerator.bit_length() + v.denominator.bit_length() > _LONG


def _finish(f: Callable[..., Any], piece: MultiInterval, unique: bool, roots: list, work: list) -> None:
    """output the piece, but a closed end where f is exactly 0 first, as a unique zero of its own: a
    zero on a split point is a closed end of its piece, where no newton set fits inside the interior.
    the rest of the piece goes back on the stack, to be pruned or output"""
    if not unique:
        cls = type(piece)
        ends = {end for end, closed in ((piece.inf, piece.inf_closed), (piece.sup, piece.sup_closed))
                if closed and _is_zero_at(f, end)}
        if ends:
            roots.extend(Root(cls(end), True) for end in ends)
            work.extend((p, False, _PAST_TOL) for p in piece.difference(*map(cls, ends)).pieces)
            return
    roots.append(Root(piece, unique))


def _evaluate(f: Callable[..., Any], piece: MultiInterval) -> Tuple[MultiInterval, MultiInterval, bool]:
    """f's set and f''s set over the piece, and whether f is C¹ there (both decorated dac or com)"""
    y, run = _plain_pass(f, (DecoratedInterval(piece),), 0, closed=True)
    if isinstance(y, Real) and not isinstance(y, bool):
        return type(piece)(y), type(piece)(0), True
    if not isinstance(y, Dual):
        raise TypeError(f'f returned {type(y).__name__} for a Dual, not a Dual or a number')
    value, (slope,) = _parts(y, run)
    smooth = value.decoration >= Decoration.DAC and slope.decoration >= Decoration.DAC
    return value.interval, slope.interval, smooth


def _value_at(f: Callable[..., Any], point: Any) -> MultiInterval:
    """f's set at a single point, in the outward class"""
    return _point_value(f, OutwardMultiInterval(point))[0]


def _is_zero_at(f: Callable[..., Any], point: Any) -> bool:
    """whether f is defined and exactly 0 at the point"""
    at = OutwardMultiInterval(point)
    value, derived = _point_value(f, at)
    return value == OutwardMultiInterval(0) and (not derived or _is_defined(f, (at,)))


def _point_value(f: Callable[..., Any], at: OutwardMultiInterval) -> Tuple[Any, bool]:
    """f's set there, and whether f took a derivative"""
    y, derived = _at_points(f, (at,))
    if isinstance(y, Real) and not isinstance(y, bool):
        return OutwardMultiInterval(y), derived
    if isinstance(y, Dual):
        raise _left_over() if y._is_left_over() else _closed()
    if not isinstance(y, MultiInterval):
        raise TypeError(f'f returned {type(y).__name__} for a MultiInterval, not a MultiInterval or a number')
    return y, derived


def _point_in(piece: MultiInterval) -> Any:
    """the piece's midpoint (of its hull, the piece being connected), as a float if one is in the
    piece, since exact midpoints make the fractions grow at every step; None if it is not in the
    piece (a half-bounded piece's midpoint is ±max float, or a piece with no float inside). an
    exact midpoint beyond the doubles (`[10 ** 400, 10 ** 401]`) is returned exact"""
    mid = piece.mid()
    if not isinstance(mid, float):
        try:
            rounded = float(mid)
        except OverflowError:
            rounded = math.inf
        if math.isfinite(rounded) and rounded in piece:
            return rounded
    return mid if mid in piece else None


def _magnitude_split(piece: MultiInterval, below_one: bool = False) -> Any:
    """
    on a piece spanning more than a factor of 16 in magnitude, a point in the middle of its
    exponents: 0 if the piece holds it, else ±1 if an end is 0 (and the other beyond ±1), else ±2 **
    the mean binary exponent. None on a narrower piece, and on one inside [-1, 1] unless `below_one`
    (then only on one from 0 to at most ±1, with no exponent to take the middle of). newton from far
    off a zero gains about a constant factor a step, so such a piece is bisected here first: `[0,
    1e300]` or `[-inf, inf]` reaches the scale of its zeros in about a dozen splits, not hundreds of
    steps. `newton` splits below 1 too: `[5e-41, 1]` (`x ** 2 - 1e-40` on `[-1, 1]`) took 132 calls
    of f, both zeros unproved, and takes 28, both proved (2026-10-04). `solve` does not: its boxes
    narrowed by gauss-seidel to `(-1, -1e-300)` would be split through every exponent, in each
    coordinate (the circle on `[-1e300, 1e300]²`: 3433 calls against 103, 2026-10-04)

    an exact end below the smallest double or past the largest counts with its own exponent, and the point is
    exact where no float is `2 ** e` there. the ends' exponents differ by 4 or more, so the point is strictly
    inside the piece, and neither side of a split at it is empty
    """
    lo = -_MAX if piece.inf == -math.inf else piece.inf
    hi = _MAX if piece.sup == math.inf else piece.sup
    if lo < 0 < hi:
        return 0 if max(-lo, hi) > _SPAN * min(-lo, hi) else None
    sign, lo, hi = (1, lo, hi) if lo >= 0 else (-1, -hi, -lo)
    if (hi <= 1 and (lo == 0 or not below_one)) or (lo > 0 and hi <= _SPAN * lo):
        return None
    if lo == 0:
        return sign
    return sign * _power_of_two((_exponent(lo) + _exponent(hi)) // 2)


def _bisect(piece: MultiInterval, below_one: bool = False) -> Optional[Tuple[MultiInterval, MultiInterval]]:
    """the piece split at `_magnitude_split`, else at `_point_in`, the point going left; None if one
    side would be empty"""
    point = _magnitude_split(piece, below_one)
    if point is None or point not in piece:
        point = _point_in(piece)
    if point is None:
        return None
    cls = type(piece)
    left = piece & cls(-math.inf, point)
    right = piece & cls(point, math.inf, start_closed=False)
    if not left or not right:
        return None
    return left, right


# SEVERAL VARIABLES (M16, H3's second part): a square system F(x) = 0 over a box

@dataclass(frozen=True)
class RootBox:
    """a box, one connected set per coordinate, holding every zero of `F` in it that `solve` did not
    put in another box; `unique`: it holds exactly one zero, proved (False says nothing)"""
    box: Tuple[MultiInterval, ...]
    unique: bool

    def __iter__(self) -> Iterator[Any]:  # `box, unique = root_box`, pinned to these two fields
        return iter((self.box, self.unique))


class RootBoxes(_Stopped, Tuple[RootBox, ...]):
    """`solve`'s `RootBox`es: a tuple like `Roots`, with `proved`, `unproved` and `stopped_early`"""

    def __new__(cls, boxes: Iterable[RootBox] = (), stopped_early: bool = False) -> Self:
        self = super().__new__(cls, boxes)
        self._stopped_early = stopped_early
        return self

    @property
    def proved(self) -> Tuple[RootBox, ...]:
        """the boxes that hold exactly one zero each (`unique`)"""
        return tuple(box for box in self if box.unique)

    @property
    def unproved(self) -> Tuple[RootBox, ...]:
        """the other boxes: each may hold no zero, one or several"""
        return tuple(box for box in self if not box.unique)


def solve(F: Callable[..., Any], xs: Any, *, tol: float = 1e-10, max_steps: float = _MAX_STEPS) -> RootBoxes:
    """
    the zeros of `F` in the box `xs` (a list or a tuple of n sets or numbers, not decorated), as
    `RootBox`es, pairwise disjoint (in some coordinate), each inside `xs`, sorted by their
    components' `sort_key`s, in a `RootBoxes` (a tuple, with `proved`, `unproved` and `stopped_early`):
    every zero of `F` in `xs` is in one of them. `F` takes n positional
    arguments and returns a list or a tuple of n `Dual`s, sets or numbers, using the library's ops
    as `newton`'s `f` does; it is called with decorated `Dual`s, with boxes of
    `OutwardMultiInterval`s and with points, and may use them in the function of a derivative
    inside, as `newton`'s may. n == 1 is `newton`, exactly; with more variables boxes are not united or tidied

    `tol` is an **absolute** width, of a box's widest component, as `newton`'s is: a zero at a scale
    below it can come out unproved. `max_steps` counts **boxes** taken off the stack, not calls of
    `F`: a box costs 3 calls (on the box, a decorated pass, at a point; n more where `F` looks at a
    `Dual`'s derivative), one if it is pruned, and one output unproved up to 3 more
    (its simplest point, the inflated krawczyk test). what `newton` refuses as `tol` or `max_steps`, so does `solve`,
    and running out of `max_steps` warns as `newton`'s does (`StepLimitWarning`, at the default limit or more)

    a branch and prune like `newton`'s, per box: **prune by range** (`F` on the box; a component of
    the value without 0 drops it); **a point** is unique iff `F` is exactly `[0]` there; **the step**,
    on a box with no wide component (unbounded, or spanning more than a factor of 16 in magnitude)
    where `F` is proved C¹ on the closed hull `H` by decorations (every value and partial of the
    decorated pass dac or better): the jacobian `J` over `H`, a point `m` of the box, `Y` the
    float inverse of `mid J` (the identity where it has none), `Mx = Y J`, `b = Y F(m)`, then

    * **krawczyk's test**: `K = m - b + (I - Mx)(H - m)`; every `K[i]` non-empty and inside
      `H[i]`'s interior proves exactly one zero in `H`, hence in the box (krawczyk 1969; rump,
      acta numerica 2010). `g(x) = x - Y F(x)` maps `H` into `K` by the mean value theorem row by
      row, so into `H`: brouwer gives a fixed point, a zero once `Y` is regular. uniqueness: take
      `K*`, the same form with the closed range of the true partials over the compact `H` in place
      of `J`; `K* ⊆ K ⊆ int H` and `K*` compact make `K*` strictly narrower than `H` in every
      coordinate, so `ρ(|I - Y A|) < 1` for every real `A` of the mean value theorem: `Y` is
      regular and `g` contracts
    * **the narrowing**, preconditioned interval gauss-seidel with `mul_rev` (hansen and sengupta):
      row by row `Z[i] = Z[i] ∩ (m[i] + mul_rev(Mx[i][i], -b[i] - Σ_{j≠i} Mx[i][j] (Z[j] - m[j])))`,
      each row using the rows before it. valid since a zero `z` gives a real `A` with rows in `J(H)`
      and `F(m) + A (z - m) = 0`. where `0 ∈ Mx[i][i]` the row is two pieces: the box splits there
    * where that did not halve the box, or split it, **the narrowing by F's own rows** (`_by_rows`): the
      same step without `Y`, for every row and coordinate that floats expect it to help

    then `newton`'s rules: a unique box is narrowed while the step narrows it; an unproved one goes
    on while the step halves it (and past `tol` for a few steps); else it is **bisected**, a wide
    component first (round robin), else the one that moves `F` most over the box by its jacobian
    (`_choose`), else the widest. before an unproved box is output, **its
    simplest point** (the simplest rational of each closed component, when inside it) is output
    alone as a unique zero if `F` is exactly `[0]` there, the rest of the box going back as up to
    2n boxes; else krawczyk's test runs once more on the box **inflated and clipped to its region**
    (the part of the input the box stands for, cut only where a box is split, on each side of the
    cut: every zero of the region is in the box): a zero proved in the inflated box is in the
    region, so in the box. one row that pins a coordinate (`y - 1/4`) makes
    the box degenerate there, where no `K` fits inside an interior; the inflation gives it one

    known limits: a zero on a split face that is not a simple rational in every coordinate, or a
    singular zero, is enclosed by unproved boxes of width `tol`, often with unproved slivers beside
    it (sound, not proved). a continuum of zeros is bisected to `tol` everywhere, each box of it
    giving its simplest point and up to 2n rest boxes, so the output has very many boxes and at the default
    `tol` runs out of `max_steps` first, leaving wide ones: raise `tol`, or keep the continuum out of `xs`. an
    exact end beyond the doubles makes the float preconditioner overflow `b`, so such a box is bisected, not stepped

    >>> from multiinterval import MultiInterval as M
    >>> for root in solve(lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [M(-10, 10), M(-10, 10)]):
    ...     print(root.unique, *root.box)
    True (-0.7071067811865476, -0.7071067811865475) (-0.7071067811865476, -0.7071067811865475)
    True (0.7071067811865475, 0.7071067811865476) (0.7071067811865475, 0.7071067811865476)
    >>> from fractions import Fraction
    >>> for root in solve(lambda x, y: (x ** 2 - 2, y - Fraction(1, 4)), [M(-10, 10), M(-10, 10)]):
    ...     print(root.unique, *root.box)          # y pinned at once: proved on the inflated box
    True (-1.4142135623730951, -1.414213562373095) [0.25]
    True (1.414213562373095, 1.4142135623730951) [0.25]
    >>> for root in solve(lambda x, y: (abs(x) + x / 2 - y, y - Fraction(1, 4)), [M(-1, 3), M(-1, 1)]):
    ...     print(root.unique, *root.box)          # not C¹ at x = 0; exact points
    True [-0.5] [0.25]
    True [1/6] [1/4]
    """
    _check_limits(tol, max_steps)
    box = _input_box(xs)
    n = len(box)
    if n == 1:
        found = newton(lambda t: _outputs(F(t), 1)[0], box[0], tol=tol, max_steps=max_steps)
        return RootBoxes((RootBox((r.interval,), r.unique) for r in found), found.stopped_early)
    # the stack: (box, unique, steps taken past tol, the coordinate to split next, the box's region)
    work = [(b, False, 0, 0, b) for b in reversed(list(itertools.product(*(c.pieces for c in box))))]
    roots = []
    steps = 0
    stopped = False
    with silenced(IntervalWarning):
        while work:
            box, unique, past, turn, region = work.pop()
            steps += 1
            if steps > max_steps:
                roots.append(RootBox(box, unique))
                roots.extend(RootBox(b, u) for b, u, *_ in work)
                stopped = True
                break
            values, derived = _box_values(F, box)
            if any(0 not in v for v in values):
                continue
            if all(c.is_degenerate for c in box):
                # a point: its zero is certain when every value is exactly [0]
                roots.append(RootBox(box, _is_zero(F, box, values, derived)))
                continue
            J = None
            if not any(_wide(c) for c in box):
                J, smooth = _jacobian(F, box)
                m = _points(box)
                if not smooth or m is None:
                    J = None
                else:
                    fm = _values(F, tuple(map(OutwardMultiInterval, m)))
                    Mx, b = _precondition(J, fm)
                    unique = unique or _krawczyk(box, Mx, b, m)
                    narrowed = _gauss_seidel(box, Mx, b, m, tol)
                    if not narrowed:
                        continue
                    if len(narrowed) > 1:
                        # the regions are cut between the pieces before the rows narrow each of them
                        pieces = [(_by_rows(p, J, fm, m, tol), r) for p, r in zip(narrowed, _regions(region, narrowed))]
                        work.extend((p, False, past, turn, r) for p, r in reversed(pieces) if p is not None)
                        continue
                    narrowed = narrowed[0]
                    if unique:
                        if narrowed != box:
                            work.append((narrowed, True, past, turn, region))
                        else:
                            roots.append(RootBox(narrowed, True))
                        continue
                    if 2 * _width(narrowed) > _width(box) > tol:
                        narrowed = _by_rows(narrowed, J, fm, m, tol)
                        if narrowed is None:
                            continue
                    width = _width(narrowed)
                    if width < math.inf and 2 * width <= _width(box) and (width > tol or past < _PAST_TOL):
                        work.append((narrowed, False, past + (width <= tol), turn, region))
                        continue
                    box = narrowed
            if _width(box) <= tol or (choice := _choose(box, turn, J)) is None:
                _finish_box(F, box, unique, region, roots, work, turn)
                continue
            k, halves = choice
            halves = [box[:k] + (half,) + box[k + 1:] for half in halves]
            work.extend((h, False, 0, k + 1, r) for h, r in reversed(list(zip(halves, _regions(region, halves)))))
    if stopped:
        _warn_step_limit(max_steps)
    return RootBoxes(sorted(roots, key=lambda root: tuple(c.sort_key for c in root.box)), stopped)


def _input_box(xs: Any) -> tuple:
    """xs as a tuple of `OutwardMultiInterval`s, a number as its point; a decorated set is refused,
    as `newton` refuses it"""
    if not isinstance(xs, (list, tuple)):
        raise TypeError(f'xs is a list or a tuple of sets or numbers, got {type(xs).__name__}')
    if not xs:
        raise ValueError('solve needs at least one variable')
    box = []
    for x in xs:
        if isinstance(x, Real) and not isinstance(x, bool):
            x = MultiInterval(x)
        if not isinstance(x, MultiInterval):
            raise TypeError(f'expected a MultiInterval or a number, got {type(x).__name__}')
        box.append(OutwardMultiInterval.from_cuts(x.cuts))
    return tuple(box)


def _outputs(ys: Any, n: int) -> Any:
    """F's outputs, a list or a tuple of n"""
    if not isinstance(ys, (list, tuple)) or len(ys) != n:
        what = f'{len(ys)} values' if isinstance(ys, (list, tuple)) else type(ys).__name__
        raise TypeError(f'F returned {what}, not a list or a tuple of {n}')
    return ys


def _values(F: Callable[..., Any], box: Any) -> tuple:
    """F's sets over the box (or at a point), a number as its point in the outward class"""
    return _box_values(F, box)[0]


def _is_zero_of(F: Callable[..., Any], point: Any) -> bool:
    """whether F is defined and exactly 0 at the point, a box of degenerate sets"""
    return _is_zero(F, point, *_box_values(F, point))


def _is_zero(F: Callable[..., Any], point: Any, values: tuple, derived: bool) -> bool:
    """`_is_zero_of`, for the `_box_values` of F at the point"""
    return all(v == type(v)(0) for v in values) and (not derived or _is_defined(F, point))


def _box_values(F: Callable[..., Any], box: Any) -> Tuple[tuple, bool]:
    """`_values`, and whether F took a derivative"""
    ys, derived = _at_points(F, box)
    values = []
    for y in _outputs(ys, len(box)):
        if isinstance(y, Real) and not isinstance(y, bool):
            y = OutwardMultiInterval(y)
        if isinstance(y, Dual):
            raise _left_over() if y._is_left_over() else _closed()
        if not isinstance(y, MultiInterval):
            raise TypeError(f'F returned {type(y).__name__} for a MultiInterval, not a MultiInterval or a number')
        values.append(y)
    return tuple(values), derived


def _jacobian(F: Callable[..., Any], box: Any) -> Tuple[Any, bool]:
    """the jacobian over the closed hull of the box, by one decorated pass, and whether F is C¹ there:
    every value and every partial dac or better. the closed hull, since krawczyk's theorem is for a
    compact box (a box open at a pole, `(0, 1]` for `1 / x`, is not stepped). n passes, one variable
    seeded in each, where `autodiff._rows` says so"""
    n = len(box)

    def outputs(ys: Any) -> Any:
        for y in _outputs(ys, n):
            if not isinstance(y, Dual) and (isinstance(y, bool) or not isinstance(y, Real)):
                raise TypeError(f'F returned {type(y).__name__} for a Dual, not a Dual or a number')
        return ys
    rows, values = _rows(F, [DecoratedInterval(c.closed_hull) for c in box], outputs, closed=True)
    smooth = all(v.decoration >= Decoration.DAC for v in values)
    smooth = smooth and all(d.decoration >= Decoration.DAC for row in rows for d in row)
    return tuple(tuple(d.interval for d in row) for row in rows), smooth


def _points(box: Any) -> Optional[tuple]:
    """a point of each component: `_point_in`'s float midpoint, else, on a bounded component with no
    float inside, the exact midpoint (so a component narrowed to two adjacent doubles can still be
    stepped); None if a component has neither"""
    m = []
    for c in box:
        p = _point_in(c)
        if p is None and c.is_finite:
            p = (Fraction(c.inf) + Fraction(c.sup)) / 2
        if p is None or p not in c:
            return None
        m.append(p)
    return tuple(m)


def _mid(s: Any) -> float:
    """s's midpoint as a float, nan where it has none (empty) or it is beyond the doubles"""
    try:
        return float(s.mid())
    except (OverflowError, ValueError):
        return math.nan


def _inverse(A: Any) -> Any:
    """the inverse of a float matrix, by gauss-jordan with partial pivoting; None if an entry or the
    result is not finite or a pivot is 0"""
    n = len(A)
    if not all(math.isfinite(a) for row in A for a in row):
        return None
    rows = [list(row) + [float(i == j) for j in range(n)] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(rows[r][c]))
        if rows[p][c] == 0:
            return None
        rows[c], rows[p] = rows[p], rows[c]
        rows[c] = [v / rows[c][c] for v in rows[c]]
        for r in range(n):
            if r != c and rows[r][c] != 0:
                f = rows[r][c]
                rows[r] = [a - f * b for a, b in zip(rows[r], rows[c])]
    Y = [row[n:] for row in rows]
    return Y if all(math.isfinite(a) for row in Y for a in row) else None


def _combine(row: Any, sets: Any) -> Any:
    """Σ_k row[k] * sets[k], a term with an exact 0 coefficient skipped: 0 times an entry `[±inf]`
    is empty (D2's corner), where the real product is 0 (`0 * (a, inf)` is already `[0]`)"""
    total = OutwardMultiInterval(0)
    for y, s in zip(row, sets):
        if y != 0:
            total = total + s * y
    return total


def _precondition(J: Any, fm: Any) -> Tuple[Any, Any]:
    """`Mx = Y J` and `b = Y F(m)`, `Y` the float inverse of `mid J`, or the identity where it has
    none (a midpoint not finite, beyond the doubles, or a singular matrix): any real `Y` keeps the
    step valid, so the fallback is only weaker"""
    n = len(J)
    Y = _inverse([[_mid(J[i][j]) for j in range(n)] for i in range(n)])
    if Y is None:
        Y = [[int(i == j) for j in range(n)] for i in range(n)]
    Mx = tuple(tuple(_combine(Y[i], [J[k][j] for k in range(n)]) for j in range(n)) for i in range(n))
    return Mx, tuple(_combine(Y[i], fm) for i in range(n))


def _krawczyk(box: Any, Mx: Any, b: Any, m: Any) -> bool:
    """krawczyk's test on the closed hull `H` of the box: every `K[i] = m[i] - b[i] + Σ_j (δ_ij -
    Mx[i][j]) (H[j] - m[j])` non-empty and inside `H[i]`'s interior (see `solve`). a degenerate
    component has an empty interior, so a box with one is never proved this way"""
    hull = [c.closed_hull for c in box]
    for i in range(len(box)):
        k = m[i] - b[i]
        for j, h in enumerate(hull):
            k = k + (int(i == j) - Mx[i][j]) * (h - m[j])
        if not k or not k.issubset(hull[i].interior):
            return False
    return True


def _gauss_seidel(box: Any, Mx: Any, b: Any, m: Any, tol: Any = 0) -> tuple:
    """the preconditioned gauss-seidel step with `mul_rev` (see `solve`): the boxes it leaves, none
    if a row is empty, two if a row is two pieces (the sweep stops there, the other components as
    narrowed so far), else the narrowed box. long exact ends are shortened as `newton`'s are"""
    Z = list(box)
    for i in range(len(box)):
        c = -b[i]
        for j in range(len(box)):
            if j != i:
                c = c - Mx[i][j] * (Z[j] - m[j])
        z = _cut_to(Z[i], m[i] + mul_rev(Mx[i][i], c), tol)
        if not z:
            return ()
        if len(z.pieces) > 1:
            return tuple(tuple(Z[:i]) + (p,) + tuple(Z[i + 1:]) for p in z.pieces)
        Z[i] = z
    return (tuple(Z),)


def _by_rows(box: Any, J: Any, fm: Any, m: Any, tol: Any = 0) -> Any:
    """
    the box narrowed by F's own rows (IV-15): for a row i and a coordinate j, `Z[j] = hull(Z[j] ∩ (m[j] +
    mul_rev(J[i][j], -F(m)[i] - Σ_{k≠j} J[i][k] (Z[k] - m[k]))))`; None if one is empty, so the box has no zero.
    valid for any box inside the one `J` is over, as `_gauss_seidel` is, with the identity as the preconditioner.
    where `mid J` is near singular (a box across the fold of `u ** 2 - q`), its inverse mixes the wide row into
    every other, and a row whose partials are narrow (a linear one) says more by itself

    `_foresee` tries each (i, j) in plain floats first, a hundred times cheaper than the sets, and only a step it
    expects to take a tenth of the coordinate or more is done. it only chooses: the sets alone narrow the box, and a
    step not taken loses nothing but width
    """
    n = len(box)
    Z = list(box)
    try:
        A = [[(float(s.inf), float(s.sup)) for s in row] for row in J]
        f = [(float(s.inf), float(s.sup)) for s in fm]
        d = [(float(z.inf - p), float(z.sup - p)) for z, p in zip(Z, m)]
    except (OverflowError, ValueError):   # beyond the doubles
        return box
    for _ in range(_ROW_SWEEPS):
        moved = False
        for i, j in itertools.product(range(n), repeat=2):
            if not _foresee(A[i], f[i], d, j):
                continue
            c = -fm[i]
            for k in range(n):
                if k != j:
                    c = c - J[i][k] * (Z[k] - m[k])
            z = _cut_to(Z[j], m[j] + mul_rev(J[i][j], c), tol)
            if not z:
                return None
            Z[j] = z.hull
            d[j] = (float(Z[j].inf - m[j]), float(Z[j].sup - m[j]))
            moved = True
        if not moved:
            break
    return tuple(Z)


def _foresee(row: Any, f: Any, d: Any, j: int) -> bool:
    """whether the row (of `J`, `f` its `F(m)`, `d` the box less m, each as float ends, nothing rounded outward) is
    expected to take a tenth or more off coordinate j; False where the floats cannot tell (an inf, a nan)"""
    a, b = row[j]
    p, q = -f[1], -f[0]
    for k, ((u, v), (s, t)) in enumerate(zip(row, d)):
        if k != j:
            corners = (u * s, u * t, v * s, v * t)
            p, q = p - max(corners), q - min(corners)
    lo, hi = d[j]
    if a <= 0 <= b:
        if not (p > 0 or q < 0):
            return False
        # c / y for y on each side of 0: up to `left`, and from `right`
        if p > 0:
            left, right = (p / a if a else -math.inf), (p / b if b else math.inf)
        else:
            left, right = (q / b if b else -math.inf), (q / a if a else math.inf)
        new_lo, new_hi = (lo if lo <= left else right), (hi if hi >= right else left)
    else:
        corners = (p / a, p / b, q / a, q / b)
        new_lo, new_hi = min(corners), max(corners)
    new_lo, new_hi = max(lo, new_lo), min(hi, new_hi)
    return new_lo > new_hi or new_hi - new_lo < 0.9 * (hi - lo)


def _width(box: Any) -> Any:
    return max(c.wid() for c in box)


def _wide(c: Any) -> bool:
    """a component the step does not run on: unbounded (`[-inf, inf]` included), or spanning more
    than a factor of 16 in magnitude"""
    return not c.is_finite or _magnitude_split(c) is not None


def _choose(box: Any, turn: int, J: Any = None) -> Any:
    """the coordinate to bisect and its halves: a wide component first, round robin from `turn` (x
    on `[-inf, inf]²` split to its scale while y stays the whole line prunes nothing), then the
    other components, by `_sway` where the step gave a jacobian `J`, but one narrower than 1/8 of the
    widest last, so that no component is starved; else widest first (ties to the lower index); None
    if no component can be split"""
    n = len(box)
    wide = [k % n for k in range(turn, turn + n) if _wide(box[k % n])]
    rest = [k for k in range(n) if k not in wide]
    sway = _sway(box, J) if J is not None else None
    if sway is None:
        rest.sort(key=lambda k: -box[k].wid())
    else:
        widest = _width(box)
        rest.sort(key=lambda k: (8 * box[k].wid() < widest, -sway[k], -box[k].wid()))
    for k in wide + rest:
        halves = _bisect(box[k])
        if halves is not None:
            return k, halves
    return None


def _sway(box: Any, J: Any) -> Optional[list]:
    """how much each coordinate moves F over the box: `Σ_i |J[i][j]| wid(box[j])`, each row scaled to a
    largest term of 1 (kearfott's smear, summed). None where a term is not finite. a choice of where to
    split only: floats, not enclosures"""
    n = len(box)
    sway = [0.0] * n
    try:
        widths = [float(c.wid()) for c in box]
        for row in J:
            terms = [max(abs(float(s.inf)), abs(float(s.sup))) * w for s, w in zip(row, widths)]
            top = max(terms)
            if not math.isfinite(sum(terms)):
                return None
            if top > 0:
                sway = [a + t / top for a, t in zip(sway, terms)]
    except (OverflowError, ValueError):
        return None
    return sway


def _simplest_between(lo: Fraction, hi: Fraction) -> Fraction:
    """the rational with the smallest denominator in `[lo, hi]` (`lo <= hi`), by continued fractions"""
    if lo <= 0 <= hi:
        return Fraction(0)
    if hi < 0:
        return -_simplest_between(-hi, -lo)
    whole = math.floor(lo)
    if whole == lo:
        return Fraction(whole)
    if whole + 1 <= hi:
        return Fraction(whole + 1)
    # lo and hi share their integer part: the simplest of the reciprocals of the fractional parts
    return whole + 1 / _simplest_between(1 / (hi - whole), 1 / (lo - whole))


def _simplest_point(box: Any) -> Optional[tuple]:
    """the simplest rational of each component's closed hull, if every one is inside its component;
    None if one is not, or a component is unbounded"""
    point = []
    for c in box:
        if not c.is_finite:
            return None
        q = _simplest_between(Fraction(c.inf), Fraction(c.sup))
        v = int(q) if q.denominator == 1 else q
        if v not in c:
            return None
        point.append(OutwardMultiInterval(v))
    return tuple(point)


def _finish_box(F: Callable[..., Any], box: Any, unique: bool, region: Any, roots: list, work: list, turn: int) -> None:
    """output the box; but, if it is unproved, first its simplest point, alone, as a unique zero if F
    is exactly [0] there (a zero at a simple rational sits on a split face or a degenerate component,
    where no krawczyk set fits inside the interior), the rest of the box back on the stack as up to
    2n boxes; else krawczyk's test on the box inflated within its region"""
    if not unique:
        point = _simplest_point(box)
        if point is not None and _is_zero_of(F, point):
            roots.append(RootBox(point, True))
            for k in range(len(box)):
                p = point[k].inf
                for piece in box[k].difference(point[k]).pieces:
                    side = (OutwardMultiInterval(-math.inf, p, end_closed=False) if piece.sup <= p
                            else OutwardMultiInterval(p, math.inf, start_closed=False))
                    rest = point[:k] + (piece,) + box[k + 1:]
                    work.append((rest, False, _PAST_TOL, turn, point[:k] + (region[k] & side,) + region[k + 1:]))
            return
        unique = _inflated_unique(F, box, region)
    roots.append(RootBox(box, unique))


def _regions(region: Any, boxes: Any) -> list:
    """the regions of boxes split from one box in one coordinate i, in increasing order there: the
    old region cut between the neighbouring boxes in coordinate i. a zero of a new region is a zero
    of the old one, so in one of the boxes, and on its own box's side of the cuts: in its own box.
    the other coordinates keep the old region's extent, which the inflation needs (a coordinate
    already pinned by a row stays wide in the region)"""
    if len(boxes) < 2:
        return [region] * len(boxes)
    i = next(k for k in range(len(region)) if boxes[0][k] != boxes[1][k])
    regions = []
    for n, _box in enumerate(boxes):
        r = region[i]
        if n > 0:
            below = boxes[n - 1][i]
            r = r & OutwardMultiInterval(below.sup, math.inf, start_closed=not below.sup_closed)
        if n + 1 < len(boxes):
            above = boxes[n + 1][i]
            r = r & OutwardMultiInterval(-math.inf, above.inf, end_closed=not above.inf_closed)
        regions.append(region[:i] + (r,) + region[i + 1:])
    return regions


def _inflate(box: Any, region: Any) -> Any:
    """the closed hull of (the box inflated) ∩ the region: each component widened on both sides by
    twice its width (at least 1e-12 relative, 1e-30 absolute), each end then clipped to the region's
    closed hull, an inflated end rounded toward the box. None if the box is unbounded or an end
    overflows"""
    hull = []
    for c, r in zip(box, region):
        if not c.is_finite:
            return None
        lo, hi = Fraction(c.inf), Fraction(c.sup)
        d = 2 * max(hi - lo, max(abs(lo), abs(hi)) / 10 ** 12, Fraction(1, 10 ** 30))
        try:
            lo_f, hi_f = _rounded(lo - d, up=True), _rounded(hi + d, up=False)
        except OverflowError:
            return None
        hull.append(OutwardMultiInterval(max(lo_f, r.inf), min(hi_f, r.sup)))
    return tuple(hull)


def _rounded(q: Fraction, up: bool) -> float:
    """q as a float, rounded up or down"""
    v = float(q)
    if up and v < q:
        return math.nextafter(v, math.inf)
    if not up and v > q:
        return math.nextafter(v, -math.inf)
    return v


def _inflated_unique(F: Callable[..., Any], box: Any, region: Any) -> bool:
    """krawczyk's test on `H = _inflate(box, region)`, with its own jacobian and C¹ gate over `H`.
    every zero of the region is in the box, and the box is inside `H`: exactly one zero in `H`, in
    `K ⊆ int H ⊆ region`, is in the box, and is the box's only one (critique B1)"""
    H = _inflate(box, region)
    if H is None:
        return False
    J, smooth = _jacobian(F, H)
    m = _points(H)
    if not smooth or m is None:
        return False
    Mx, b = _precondition(J, _values(F, tuple(map(OutwardMultiInterval, m))))
    return _krawczyk(H, Mx, b, m)
