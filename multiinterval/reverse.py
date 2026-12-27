"""
reverse ops (ieee 1788's reverse-mode elementary functions; M13e, D12): the preimage of a set

`sqr_rev(c, x)`, `abs_rev(c, x)`, `pown_rev(c, n, x)` and `cosh_rev(c, x)` (and `sin_rev`, `cos_rev`,
`tan_rev`, `mul_rev`, `pow_rev1`, `pow_rev2`, below) are each

    {t in x : f(t) has a value and f(t) in c}

for f the library's own function (`A ** 2`, `abs`, `A ** n`, `A.cosh()`) at a point, as an exact
multi-interval. `x` defaults to the whole of the affine extended reals, so ±inf are points like any
other, with f's value there: `inf ** 2` = inf, `inf ** -2` = 0 (so `pown_rev([0], -2)` is `[-inf] ∪
[inf]`), `cosh(-inf)` = inf. a point where f has no value (0 for a negative n, where `1/[0]` is
empty) is in no preimage. ieee 1788 answers the hull, `[-2, 2]` for `sqr_rev([1, 4])`; ours is the
union `[-2, -1] ∪ [1, 2]`, whose hull is 1788's answer (up to 1788 having no infinite points).

an end that is irrational (`sqrt 2`) is its tightest float enclosure, open, so an exact operand never loses a true
point; a float operand gives float ends, rounded to nearest in a `MultiInterval` (an open one closed where its
double is a solution in `x`, D-175) and outward in an `OutwardMultiInterval` (a moved end open), the rules of the
functions (`multiinterval.functions`). to nearest, a piece of `c` with one float and one exact end gives the
solutions at both its closed ends: where the float end's double passes the exact end's solution, the result reaches
on to that solution's enclosure (`branch_preimage`, IV-87; `pow_rev1` and `pow_rev2` round every end instead, D-62).
the result is an `OutwardMultiInterval` if either operand is one. a number is taken as the point it is; an empty
operand gives the empty set and an `EmptySetPropagationWarning`, as the functions do. an empty result from non-empty
operands is an ordinary answer (no solution there), with no warning

**design** (plan §2 M13e): the engine of the one-variable ops (these four and the periodic ones below;
`mul_rev`, `pow_rev1` and `pow_rev2` have two variables and take cases instead):

* a **branch** is a piece of f's domain on which f is continuous and strictly monotone, described
  from the value side as `Branch(image, exact, rounded, increasing)`: `image` is the set of values f
  takes there (each end closed iff attained), and `exact`/`rounded` evaluate the inverse g on it.
  g maps the image onto the branch's piece of the domain preserving order (reversing it for a
  decreasing f), so the preimage of `c` in the branch is g applied piece by piece to `c ∩ image`,
  each end closed iff it was: `branch_preimage`. that is the whole algorithm: no case analysis per
  op beyond naming its branches
* g at a piece's end is exact where rational (`exact` returns int, Fraction or ±inf) and otherwise
  rounded down for a low end and up for a high end, open (`_end`, the rule of
  `functions._Function.end`); `named(name, image, ...)` makes a branch whose inverse is one of
  `multiinterval.elementary`'s correctly rounded functions (`sqrt`, `rootn`, `acosh` here; `asin`,
  `acos`, `atan` shifted by k pi for the periodic ones are written the same way, with their own
  `exact` and `rounded`: `_trig_branch`)
* an op is the union of its branches' preimages, **then** the intersection with `x`: an end of `x`
  inside an enclosure's slack is kept as it is, so the result never leaves `x`. to nearest, with a float
  operand, the result is 1788's order, the rounding of the solutions that lie in `x` (D-26, D-176),
  and it is corrected at the ends of `x`:
  - a double at an end of `x` stays only if a solution in `x` rounds to it, and what lies between an end
    that is no double and the doubles beside it only with a solution there (`_reached_ends`, IV-109)
  - `_keep_squeezed`: where the result holds nothing of a part of the preimage inside `x`, because the part
    rounds onto a double that was cut off or left open, that double is added as a point; when it is one `x`
    does not hold, the result leaves `x` by that point. a double at a closed end of `x` that is itself a
    solution is held. where such a part ends at an int or Fraction that is no double, the
  op itself, exact on the exact part, says which doubles have a solution that rounds to them (`solves`: IV-74 for
  the periodic ops, IV-75 for the others). where it cannot tell within the work budget, that counts as no solution, or
  as one where sin, cos or tan of a part of `x` is asked (`_trig_solves`), with a `PrecisionLimitWarning` (IV-91).
  a double already in the result is kept where it cannot tell, with the same warning
* the four ops here are even or odd functions of one monotone branch on `[0, inf]`: an even one's
  preimage is `P ∪ -P` and an odd one's `P(c) ∪ -P(-c)`, P being the branch's (`_even`, `_odd`)
* D12's cap (1000 pieces, then the hull and a `HullWarning`) is for the periodic ones, which have
  infinitely many branches; none of the four here has more than two pieces per piece of `c`

**the periodic ops** (`sin_rev`, `cos_rev`, `tan_rev`, M13e part 3) are built so: one branch per k
(`_Periodic`), whose inverse `k pi ± asin/acos/atan` is rounded by `elementary.rounded_inverse_trig`;
the branches meeting each piece of `x` (one more on each side) are listed, and D12's cap applies per
piece of `x` as `steps.step` applies it per piece of its operand (`_periodic_preimage`). sin, cos and
tan have no value at ±inf, nor tan at its poles, so neither is in any preimage

**the power's reverse ops** (`pow_rev1`, `pow_rev2`, M13e part 4) are two-variable, like `mul_rev`: a
case per special point of the library's pow (a base 0, 1 or inf; an exponent 0 or ±inf), and for the
rest the set of `v ** (1/w)` (the bases) or of `log_t v` (the exponents) over boxes of `c` and the other
operand, each box monotone in both, so its ends are two corners (`_power_box`'s rule; `_log_box`)

**decorated** (M13's merge of M13e and M13g): given a `DecoratedInterval` operand, each op is 1788's
decorated reverse op: the same set, computed on the operands' intervals, decorated trv, as 1788
decorates every reverse op's result (the decoration says nothing about a preimage). every interval
operand is then a `DecoratedInterval` or a real number; a bare `MultiInterval` is a `TypeError`, as
for the wrapper's other ops. mulRevToPair is the one op 1788 decorates better (its first interval as
the decorated division `c / b` where `0 ∉ b`); ours is one set, `mul_rev`'s, trv

>>> from multiinterval import DecoratedInterval as D, MultiInterval as M
>>> print(sqr_rev(D(M(1, 4))), mul_rev(D(M(2, 4)), D(M(1, 8)), D(M(0, 1))))
{ [-2, -1] , [1, 2] }_trv [1/4, 1]_trv

>>> from multiinterval import MultiInterval as M
>>> sqr_rev(M(1, 4))
MultiInterval.parse('{ [-2, -1] , [1, 2] }')
>>> sqr_rev(M(1, 4), M(0, 10))
MultiInterval.parse('[1, 2]')
>>> print(sqr_rev(M(2)))
{ (-1.4142135623730951, -1.414213562373095) , (1.414213562373095, 1.4142135623730951) }
>>> pown_rev(M(0), -2)
MultiInterval.parse('{ [-inf] , [inf] }')
"""
import math
from bisect import bisect_left
from bisect import bisect_right
from fractions import Fraction
from functools import partial
from itertools import product
from itertools import starmap
from numbers import Integral
from numbers import Real
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union
from typing import overload

from multiinterval import elementary
from multiinterval import functions
from multiinterval import kernel
from multiinterval import ops
from multiinterval.applicator import issue
from multiinterval.applicator import naming
from multiinterval.applicator import recorded
from multiinterval.applicator import warn
from multiinterval.cuts import Value
from multiinterval.cuts import above
from multiinterval.cuts import below
from multiinterval.cuts import end_cut
from multiinterval.cuts import is_numpy_time
from multiinterval.cuts import mirror
from multiinterval.cuts import start_cut
from multiinterval.decorated import DecoratedInterval
from multiinterval.decorated import _quietly
from multiinterval.decorated import _trivial
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import HullWarning
from multiinterval.errors import PrecisionLimitWarning
from multiinterval.kernel import Cuts
from multiinterval.multi_interval import MultiInterval
from multiinterval.multi_interval import OutwardMultiInterval
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import close_ends
from multiinterval.rounding import unclosed
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import has_finite_float
from multiinterval.rounding import is_float
from multiinterval.rounding import is_infinite
from multiinterval.rounding import round_rational
from multiinterval.rounding import round_value
from multiinterval.steps import ENUMERATION_CAP

INF = math.inf

_REALS = MultiInterval(-INF, INF)  # the default x: the affine extended reals (multiinterval.REALS)


class Branch(NamedTuple):
    """
    a piece of f's domain where f is continuous and strictly monotone, from the value side: the values
    f takes there (`image`, each end closed iff attained), and its inverse g on them, as `exact(v)`
    (g(v) as an int, Fraction or ±inf where it is one, else None) and `rounded(v, direction)` (g(v)
    rounded DOWN, NEAREST or UP, for an exact v where `exact` gave None)
    """
    image: Cuts
    exact: Callable[[Value], Optional[Value]]
    rounded: Callable[[Value, int], float]
    increasing: bool


def named(name: str, image: Cuts, increasing: bool = True, base: Any = None) -> Branch:
    """the branch whose inverse is `multiinterval.elementary`'s `name` (`base`: rootn's degree)"""
    return Branch(image, lambda v: elementary.exact(name, v, base),
                  lambda v, direction: elementary.rounded(name, v, direction, base), increasing)


def _one(lo: Any, hi: Any, lo_closed: bool = True, hi_closed: bool = True) -> Cuts:
    return kernel.normalize([kernel.piece(lo, hi, lo_closed, hi_closed)])


_NON_NEGATIVE = _one(0, INF)
_IDENTITY = Branch(_NON_NEGATIVE, lambda v: v, round_rational, True)


# THE ENGINE

def _end(branch: Branch, v: Any, closed: bool, want: int, outward: bool) -> Tuple[Value, bool]:
    """
    g at one end v of a piece of values, as `(g(v), closed)`: `want` is DOWN for the preimage's low
    end and UP for its high end. an exact v gives g(v) exactly where rational, else its enclosure's
    end, open; a float v gives a float, to nearest (the flag as it was: `_close_solutions`
    follows) or, outward, in the `want` direction,
    open where rounding moved it (`functions._Function.end`)
    """
    as_float = is_float(v)
    direction = (want if outward else NEAREST) if as_float else want
    exact_v = Fraction(v) if as_float else v
    value = branch.exact(exact_v)
    if value is None:  # irrational
        return branch.rounded(exact_v, direction), closed and direction == NEAREST
    if is_infinite(value) or not as_float:
        return value, closed
    rounded = round_rational(value, direction)
    return rounded, closed and (direction == NEAREST or rounded == value)


def branch_preimage(c: Cuts, branch: Branch, outward: bool) -> Cuts:
    """
    `{t in the branch : f(t) in c}`: g applied to each piece of `c ∩ image`, whose ends map to the
    preimage's (swapped for a decreasing f), each closed iff it was and not moved by rounding

    to nearest, a piece of `c` with one float and one exact end is made to hold g at the exact one, where that is closed
    and g there irrational: the float end's double can lie past it (`functions.reaching`, which asks of g only what
    holds here too: it is monotone, taken in its own order, and rounded as `_end` does). a piece of floats that the
    image cuts at an exact end (sin's 1) stays a piece of floats, so the piece of `c` is asked, not that of `c ∩ image`.
    where the union of the branches is taken, the two that touch there hold that solution between them anyway; a hull
    (`_periodic_hull`) has its end from one of them alone

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(branch_preimage(parse('[-1, 9/4]'), named('sqrt', _NON_NEGATIVE), outward=False))
    '[0, 3/2]'
    """
    out, sources = [], iter(kernel.pairs(c))
    source: Any = None  # the piece of c that (lo, hi) comes from
    for lo, lo_closed, hi, hi_closed in kernel.pieces(kernel.intersection(c, branch.image)):
        while source is None or source[1].value < hi:
            source = next(sources)
        low_end, high_end = (lo, lo_closed), (hi, hi_closed)
        if not branch.increasing:
            low_end, high_end = high_end, low_end
        low, high = _end(branch, *low_end, DOWN, outward), _end(branch, *high_end, UP, outward)
        if is_float(lo) != is_float(hi) and not outward and ops.mixed(source):
            piece = functions.reaching(partial(_end, branch, outward=False), low_end, high_end, low, high)
        else:
            piece = functions._settled(*low, *high)
        out.append(kernel.piece(piece[0], piece[2], piece[1], piece[3]))
    return kernel.normalize(out)


def negate(cuts: Cuts) -> Cuts:
    """`{-t : t in cuts}`, exact (a double's negation is a double), with no warning"""
    return tuple(mirror(cut) for cut in reversed(cuts))


def _even(c: Cuts, branch: Branch, outward: bool) -> Cuts:
    """f(-t) = f(t), with `branch` on [0, inf]: the branch's preimage and its mirror"""
    p = branch_preimage(c, branch, outward)
    return kernel.union(p, negate(p))


def _odd(c: Cuts, branch: Branch, outward: bool) -> Cuts:
    """f(-t) = -f(t), with `branch` on [0, inf]: t <= 0 has f(t) in c iff -t has f(-t) in -c"""
    return kernel.union(branch_preimage(c, branch, outward), negate(branch_preimage(negate(c), branch, outward)))


# THE OPS

def _operands(name: str, *operands: Any) -> Tuple[Any, Any]:
    """the operands as MultiIntervals (a real number is a point), and the result's class"""
    out = []
    for a in operands:
        if isinstance(a, MultiInterval):
            out.append(a)
        elif isinstance(a, Real) and not isinstance(a, bool):
            out.append(MultiInterval(a))
        else:
            raise TypeError(f'{name}: expected a MultiInterval or a real number, got {type(a).__name__}')
    cls = OutwardMultiInterval if any(isinstance(a, OutwardMultiInterval) for a in out) else MultiInterval
    return out, cls


def _reverse(name: str, c: Any, x: Any, preimage: Callable[..., Cuts], solves: Callable[..., Optional[bool]],
             given: Sequence[Any] = (), periodic: bool = False,
             holds: Optional[Callable[..., Optional[bool]]] = None) -> Union[MultiInterval, DecoratedInterval]:
    """`preimage(*given, c, outward) ∩ x` on cut tuples; `given` holds a binary op's other operand (mul_rev's
    b), or `x` itself for the `periodic` ops, which list their branches from it. `solves(*given, c, s)` says
    whether the exact preimage has a point in s, a set of exact numbers (`_keep_squeezed`). `holds(*given, c, s)`
    says it for a point s, exactly, and closes the open ends at solutions (D-175); None where nothing is rounded"""
    with naming(name):
        if any(isinstance(a, DecoratedInterval) for a in (*given, c, x)):
            return _decorated(name, c, x, preimage, solves, given, periodic, holds)
        (*given, c, x), cls = _operands(name, *given, c, x)
        if not c or not x or not all(given):
            warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op=name)
            return cls()
        with recorded() as given_warnings:
            rounded_from = (c,) if periodic else (c, *given)  # the operands a solution is computed from
            rounds = not cls._outward and any(has_finite_float(a.cuts) for a in rounded_from)
            operands = (*(g.cuts for g in given), c.cuts)
            at = None if holds is None else partial(holds, *operands)
            trim: Callable[[Cuts], Cuts] = _as_it_is
            if rounds and x.cuts != kernel.REALS:
                trim = _reached_ends(name, x.cuts, partial(solves, *operands), at)
            with unclosed():  # D-26 is read off the ends as rounding left them; `_close_solutions` follows (D-175)
                result = _nearest_or_outward(name, c, x, preimage, solves, given, periodic, cls._outward, trim, at)
            if rounds and at is not None:
                result = _close_solutions(name, result, x.cuts, at)
        undecided = [w for w in given_warnings if str(w) == f'{name}: {_UNDECIDED}']
        for warning in given_warnings:
            if warning not in undecided[1:]:  # that one once, however many ends it is about
                issue(warning)
        return cls.from_cuts(result)


def _nearest_or_outward(name: str, c: Any, x: Any, preimage: Callable[..., Cuts], solves: Callable[..., Optional[bool]],
                        given: Sequence[Any], periodic: bool, outward: bool, trim: Callable[[Cuts], Cuts],
                        at: Optional[Callable[[Cuts], Optional[bool]]]) -> Cuts:
    """
    `_reverse`'s result, for operands of its class; `trim` is `_reached_ends`, or nothing, and `at(s)` says whether
    the point s is a solution (None where nothing is rounded)
    """
    # a periodic preimage takes `trim` too: a hull must be taken of what it leaves
    raw = preimage(*(g.cuts for g in given), c.cuts, outward, *((trim,) if periodic else ()))
    result = trim(kernel.intersection(raw, x.cuts))  # before `_keep_squeezed`, so it sees what is left
    if not outward and x.cuts != kernel.REALS:
        def rounded() -> Cuts:  # the rounded preimage, not cut to x, around every point of x
            if not periodic:
                return raw
            return preimage(*(g.cuts for g in given[:-1]), _around(x.cuts), c.cuts, False)
        result = _keep_squeezed(result, x.cuts, lambda: preimage(*(g.cuts for g in given), c.cuts, True), rounded,
                                lambda s: _decided(name, solves(*(g.cuts for g in given), c.cuts, exact_cuts(s))),
                                _nowhere if at is None else _solution_at(name, x.cuts, at))
        result = trim(result)
    return result


def _nowhere(d: float) -> bool:
    return False  # nothing is rounded, so no solution is missing


def _as_it_is(cuts: Cuts) -> Cuts:
    return cuts


def _cut_to(cuts: Cuts, part: Cuts) -> Cuts:
    """`cuts ∩ part` for one piece `part`, sweeping only the cuts inside it, found by bisection (IV-97)"""
    low, high = bisect_right(cuts, part[0]), bisect_right(cuts, part[1])
    return kernel.intersection(cuts[low - low % 2:high + high % 2], part)


def _reached_ends(name: str, x: Cuts, solves: Callable[[Cuts], Optional[bool]],
                  holds: Optional[Callable[[Cuts], Optional[bool]]]) -> Callable[[Cuts], Cuts]:
    """
    D-176: a function that takes out of a nearest result the double at an end of x, and the part of a piece of x beside
    an end that is no double, up to the doubles about it, where no solution in x is behind it. it adds nothing; where
    that is not known the result keeps what it had, with a warning. its work is by the ends within the cuts it is given
    """
    ends = sorted({round_value(cut.value, NEAREST) for cut in x})
    found = set()  # each piece of x has its own gaps: a solution in another piece of x is not one in this
    for part in kernel.pairs(x):
        for v in {cut.value for cut in part if not _is_double(cut.value)}:
            d = round_value(v, NEAREST)
            lo, hi = (math.nextafter(d, -INF), d) if d > v else (d, math.nextafter(d, INF))
            found.add(kernel.intersection(part, _one(lo, hi, False, False)))
    gaps = sorted(found)  # disjoint, so sorted by their starts and by their stops alike
    starts, stops = [gap[0].value for gap in gaps], [gap[-1].value for gap in gaps]
    answers: Dict[Cuts, bool] = {}

    def solved(s: Cuts) -> bool:
        if s not in answers:
            answer = solves(exact_cuts(s))
            if answer is None:
                warn(PrecisionLimitWarning, _UNDECIDED, op=name)
            answers[s] = answer is None or answer
        return answers[s]

    def plain(t: Value) -> bool:  # the cheap question, asked first: whether the one point t of x is a solution
        if holds is None or is_infinite(t):
            return solved(_one(t, t))
        with recorded() as given:  # holds' own warnings are not the caller's
            answer = holds(_one(Fraction(t), Fraction(t)))
        return bool(answer) and not any(isinstance(w, PrecisionLimitWarning) for w in given)

    def reached(d: float) -> bool:
        return plain(d) or solved(_cut_to(x, _rounding_to(d)))

    def in_gap(gap: Cuts) -> bool:
        lo, lo_closed, hi, hi_closed = next(kernel.pieces(gap))
        t = lo if lo_closed else hi if hi_closed else None  # an end of x, mostly
        if t is None and not is_infinite(lo) and not is_infinite(hi):
            t = (Fraction(lo) + Fraction(hi)) / 2
        return t is not None and plain(t) or solved(gap)

    def trim(cuts: Cuts) -> Cuts:
        if not cuts:
            return cuts
        low, high = cuts[0].value, cuts[-1].value
        lost = [_one(d, d) for d in ends[bisect_left(ends, low):bisect_right(ends, high)]
                if kernel.contains_point(cuts, d) and kernel.contains_point(x, d) and not reached(d)]
        lost += [gap for gap in gaps[bisect_left(stops, low):bisect_right(starts, high)]
                 if any(_cut_to(cuts, piece) for piece in kernel.pairs(gap)) and not in_gap(gap)]
        return kernel.difference(cuts, kernel.union(*lost)) if lost else cuts
    return trim


def _close_solutions(name: str, result: Cuts, x: Cuts, solves: Callable[[Cuts], Optional[bool]]) -> Cuts:
    """D-175: a nearest result with each open float end closed where its double is in x and is a solution"""
    return close_ends(result, _solution_at(name, x, solves))


def _solution_at(name: str, x: Cuts, solves: Callable[[Cuts], Optional[bool]]) -> Callable[[float], bool]:
    """
    whether a double is in x and is itself a solution, asked at that one point, exactly; where that is not known the
    answer is no, with a warning
    """
    def holds(d: float) -> bool:
        if not kernel.contains_point(x, d):
            return False
        with recorded() as given:  # solves' own domain warnings are not the caller's
            answer = solves(_one(Fraction(d), Fraction(d)))
        gave_up = any(isinstance(w, PrecisionLimitWarning) for w in given)
        return _decided(name, None if gave_up else answer)
    return holds


def _around(x: Cuts) -> Cuts:
    """x's closure, each finite end moved out past the next double: a neighbourhood of every point of x. an exact
    end past the doubles counts as the ±inf it rounds to (IV-74)"""
    def out(v: Any, toward: float) -> Any:
        if is_infinite(v):
            return v
        return math.nextafter(math.nextafter(round_rational(v, NEAREST), toward), toward)
    return kernel.normalize([kernel.piece(out(lo, -INF), out(hi, INF)) for lo, _, hi, _ in kernel.pieces(x)])


def _keep_squeezed(result: Cuts, x: Cuts, enclosure: Callable[[], Cuts], rounded: Callable[[], Cuts],
                   solves: Callable[[Cuts], bool], solution: Callable[[float], bool]) -> Cuts:
    """
    to nearest, `x` meets the exact preimage before it is rounded (D26, owner 2026-09-30, found as
    fuzz-rev-inf): a part of the preimage inside x that rounds wholly onto one double `d` is the point
    `[d]`, where intersecting after the rounding lost it. two ways: `d` is an end x does not hold, as
    `pown_rev(c, -1, (-inf, -2))` for `c = (-2.2e-309, 0)`, whose exact answer `(-inf, -4.49e308)` is
    wholly past -MAX and is now `[-inf]`, the one case where a result leaves x; or `d` is a point of x
    at an end the rounding kept open, as `mul_rev(10, (1, 2), [0.1])`, whose exact answer holds the
    double 0.1 (it is above 1/10) and is now `[0.1]`. `result` and `rounded` come with no end closed yet (D-175):
    an end closed first would hide that its neighbour's piece was missed

    found from the outward preimage in x, an enclosure whose ends are doubles or ends of x: a piece of
    it the rounded result does not meet holds a part of the exact preimage that rounds only onto that
    piece's ends (every double inside the piece is in x, where the result would hold it), and an end
    it rounds onto is in the closure of the rounded preimage (`rounded`, before x cuts it). when both ends
    are, one of them can be there for a neighbouring piece alone, so `solves` says which of them a point of this
    piece rounds to (both are kept where it finds neither: it gave up)

    a double at a closed end of x that is itself a solution is added where the result lacks it: rounding can leave a
    piece ending open there, which the cut to x then drops whole. such a double is in the enclosure, so only those
    are asked (`solution(d)`, D-176). the
    default x, `[-inf, inf]`, loses nothing to the rounding, so it costs nothing

    beside any other end of x (an int or Fraction that is no double, IV-74, IV-75) `solves(s)` decides, whether the
    exact preimage has a point in the set s: the enclosure cut by such an end may hold no point of the exact
    preimage, and the end is not a double to round onto. there the doubles are the ones the ends round to, and each
    is kept iff a point of the piece that rounds to it is a solution
    """
    inside = kernel.intersection(_quietly(enclosure), x)  # its warnings were given by the rounded pass
    missed = [p for p in kernel.pieces(inside) if not _meets_closed(result, p[0], p[2])]
    points, between_doubles = [], []
    for p in missed:
        if all(_is_double(d) for d in (p[0], p[2])):
            between_doubles.append(p)
            continue
        for d in {round_value(p[0], NEAREST), round_value(p[2], NEAREST)}:
            near = kernel.intersection(_one(p[0], p[2], p[1], p[3]), _rounding_to(d))
            if near and solves(near):  # empty at an open end that is a tie, and an op in `solves` would warn of it
                points.append(_one(d, d))
    if between_doubles:
        reach = kernel.normalize([kernel.piece(lo, hi) for lo, _, hi, _ in kernel.pieces(_quietly(rounded))])
        for lo, lo_closed, hi, hi_closed in between_doubles:
            kept = {d for d in (lo, hi) if kernel.contains_point(reach, d)}
            if len(kept) == 2:  # one of them can be there for another piece of the preimage only
                part = _one(lo, hi, lo_closed, hi_closed)
                kept = {d for d in kept if solves(kernel.intersection(part, _rounding_to(float(d))))} or kept
            points += [_one(d, d) for d in kept]
    for v in {cut.value for cut in x if not is_infinite(cut.value) and _is_double(cut.value)}:
        if kernel.contains_point(inside, v) and not kernel.contains_point(result, v):
            d = round_value(v, NEAREST)
            if solution(d):
                points.append(_one(d, d))
    return kernel.union(result, *points)


def _meets_closed(cuts: Cuts, lo: Value, hi: Value) -> bool:
    """whether a point of `[lo, hi]` is in the set, by one bisection (IV-97: a sweep for each piece was quadratic)"""
    i = bisect_right(cuts, below(lo))  # odd: the point lo is inside a piece; else cuts[i] is the next piece's start
    return i % 2 == 1 or (i < len(cuts) and cuts[i] < above(hi))


def _is_double(v: Any) -> bool:
    return is_infinite(v) or v == round_rational(v, NEAREST)


def _rounding_to(d: float) -> Cuts:
    """
    the reals that round to the double (or ±inf) `d` to nearest: up to halfway to each neighbour, where ±inf
    stands for ±2**1024, as IEEE 754 rounds past ±MAX. a tie rounds to the even one of the two, ±inf among them

    >>> _rounding_to(1.7976931348623157e308)[0].side.name, _rounding_to(INF)[0].side.name  # MAX is odd
    ('ABOVE', 'BELOW')
    """
    even = elementary._even_mantissa(d)

    def halfway(e: float) -> Any:
        if d == e:  # d is ±inf, and e the side with nothing beyond it
            return e
        a, b = (Fraction(v) if not is_infinite(v) else Fraction(2) ** 1024 * (1 if v > 0 else -1) for v in (d, e))
        return (a + b) / 2
    return _one(halfway(math.nextafter(d, -INF)), halfway(math.nextafter(d, INF)), even, even)


def _trig_solves(name: str, c: Cuts, s: Cuts) -> bool:
    """
    whether `f(t) in c` for some t of a set s of exact numbers, f being sin, cos or tan by `name`: whether f's outward
    image meets c (only its finite values: a pole is no solution). f is irrational but at 0 and at an extremum, which
    the image holds exactly, so its other ends are the open neighbouring doubles and it holds a double iff f takes it: the
    answer is exact for a c with double ends. for another exact end of c, f itself is ordered against it at the ends of
    s (`_ends_meet`)

    an image end given up on is one double too far out, so what meets c may be no value of f: that counts as a
    solution, with a warning if the answer turns on it
    """
    c, s = kernel.intersection(c, _REAL_LINE), kernel.intersection(s, _REAL_LINE)
    if not s:
        return False
    with recorded() as given:
        image = functions.apply(name, s, outward=True)
    meets = _meets(image, c)
    if meets and not all(_is_double(cut.value) for cut in c):
        exactly = _any(_ends_meet(name, p, c) for p in kernel.pairs(s))
        if exactly is None:
            warn(PrecisionLimitWarning, _UNDECIDED, op=f'{name}_rev')
        return exactly is not False
    if meets and any(isinstance(w, PrecisionLimitWarning) for w in given):
        if not _meets(_without_given_up(name, s, image), c):
            warn(PrecisionLimitWarning, _UNDECIDED, op=f'{name}_rev')
    return meets


def _ends_meet(name: str, s: Cuts, c: Cuts) -> Optional[bool]:
    """
    whether f(t) is in c for some t of the one piece s, exactly: between an extremum and the next, f takes what lies
    between its values at the ends of s, and tan over one pole what lies above the low end's or below the high end's.
    None where that is not known
    """
    image = functions.apply(name, s, outward=True)
    (s_lo, s_lo_closed, s_hi, s_hi_closed), = kernel.pieces(s)
    ends = (s_lo, s_lo_closed), (s_hi, s_hi_closed)

    def at_end(end: Tuple[Value, bool], v: Value, v_closed: bool, side: int) -> Optional[bool]:
        order = _order(name, end[0], v) * side
        return None if math.isnan(order) else order > 0 or (order == 0 and end[1] and v_closed)

    if len(image) == 4:  # one pole inside s
        return _any(_any((at_end(ends[0], v_hi, v_hi_closed, -1), at_end(ends[1], v_lo, v_lo_closed, 1)))
                    for v_lo, v_lo_closed, v_hi, v_hi_closed in kernel.pieces(c))
    (lo, lo_closed, hi, hi_closed), = kernel.pieces(image)
    if is_infinite(lo) or is_infinite(hi):  # more than a period: every value
        return _meets(image, c)

    def reaches(end: Value, attained: bool, v: Value, v_closed: bool, side: int) -> Optional[bool]:
        if attained:  # an extremum, or 0 at 0: the value itself
            return (end - v) * side > 0 or (end == v and v_closed)
        return _any(at_end(t, v, v_closed, side) for t in ends)

    def meets(v_lo: Value, v_lo_closed: bool, v_hi: Value, v_hi_closed: bool) -> Optional[bool]:
        below = reaches(lo, lo_closed, v_hi, v_hi_closed, -1)
        if below is False:
            return False
        above = reaches(hi, hi_closed, v_lo, v_lo_closed, 1)
        return above if below or above is False else None
    return _any(starmap(meets, kernel.pieces(c)))


def _trig_holds(name: str) -> Callable[..., Optional[bool]]:
    """`holds(x, c, s)` for a point s: whether f(s) is in c, compared exactly (`_trig_solves` reads c's ends only to
    within a double)"""
    def holds(x: Cuts, c: Cuts, s: Cuts) -> Optional[bool]:
        return _point_meets(name, s[0].value, c)
    return holds


def _point_meets(name: str, t: Any, c: Cuts) -> Optional[bool]:
    """whether f(t) is in c, f(t) enclosed once for both ends of a piece of c"""
    at = partial(_order, name, t, seen={}), True
    return _image_meets(at, at, c)


def _cosh_holds(c: Cuts, s: Cuts) -> Optional[bool]:
    """`holds(c, s)` for `cosh(t) in c` at the one point of s"""
    return _point_meets('cosh', abs(s[0].value), c)


def _once_each_size(holds: Callable[[Cuts, Cuts], Optional[bool]]) -> Callable[[Cuts, Cuts], Optional[bool]]:
    """
    `holds(c, s)` of an even f, asked once for t and -t. for one call of a reverse op, whose c it does not look at
    again; the answer is kept, not the work, so nothing turns on what ran before (IV-112)
    """
    answers: Dict[Any, Optional[bool]] = {}

    def once(c: Cuts, s: Cuts) -> Optional[bool]:
        size = abs(s[0].value)
        if size not in answers:
            answers[size] = holds(c, s)
        return answers[size]
    return once


def _without_given_up(name: str, s: Cuts, image: Cuts) -> Cuts:
    """
    f's outward image of a piece s without the values that are not known to be f's: where f was given up on at an end t
    of s, f(t) is beside a double d, and an end of the image for it is the double before or after d. f takes what is past
    d from there, but d, and what is between, only maybe. an end of the image that the other end of s has, settled, stays
    """
    low, high, given_up = set(), set(), []
    for t in (Fraction(cut.value) for cut in s):
        with recorded() as given:
            down = elementary.rounded(name, t, DOWN)
        if any(isinstance(w, PrecisionLimitWarning) for w in given):
            given_up.append(elementary.rounded(name, t, NEAREST))  # d: far from a midpoint, so no work
        else:
            low.add(down)
            high.add(elementary.rounded(name, t, UP))
    unsure = []
    for d in given_up:
        for lo, lo_closed, hi, hi_closed in kernel.pieces(image):
            if lo == math.nextafter(d, -INF) and not lo_closed and lo not in low:
                unsure.append(_one(lo, d))
            if hi == math.nextafter(d, INF) and not hi_closed and hi not in high:
                unsure.append(_one(d, hi))
    return kernel.difference(image, kernel.union(*unsure))


# an end of an interval of values: the sign of the end minus v, as a function of v, and whether the end is closed
End = Tuple[Callable[[Value], float], bool]


def _image_meets(low: End, high: End, c: Cuts) -> Optional[bool]:
    """
    whether the interval of values from `low` to `high`, which may be irrational, meets c, exactly; None where a
    comparison `_order` gave up on decides it
    """
    def reaches(end: End, v: Value, v_closed: bool, side: int) -> Optional[bool]:
        order = end[0](v) * side
        return None if math.isnan(order) else order > 0 or (order == 0 and end[1] and v_closed)

    def meets(lo: Value, lo_closed: bool, hi: Value, hi_closed: bool) -> Optional[bool]:
        below = reaches(low, hi, hi_closed, -1)
        if below is False or below is None and low is high and lo == hi:  # not the same question twice: it is up to 17 s
            return below
        above = reaches(high, lo, lo_closed, 1)
        return above if below or above is False else None
    return _any(starmap(meets, kernel.pieces(c)))


def _any(answers: Iterable[Optional[bool]]) -> Optional[bool]:
    """whether one of the answers is yes; None if none is and one is not known"""
    known = True
    for answer in answers:
        if answer:
            return True
        known = known and answer is not None
    return False if known else None


# the text of an undecided end, one for every such end of a call: `_reverse` gives it once
_UNDECIDED = ('the value at an end of x, or at a rounding boundary beside it, is too close to an end of c, or to a '
              'double, to order within the work budget, so the result may leave out a double that a solution in x rounds '
              'to, or hold one that none does. to fail instead: warnings.simplefilter("error", PrecisionLimitWarning)')


def _decided(op: str, answer: Optional[bool]) -> bool:
    """whether there is a solution: one not known counts as none, with a warning (IV-91)"""
    if answer is None:
        warn(PrecisionLimitWarning, _UNDECIDED, op=op)
    return bool(answer)


def _order(name: str, u: Any, v: Any, base: Any = None, seen: Optional[Dict[int, Any]] = None) -> float:
    """
    the sign of `f(u) - v`, f being `elementary`'s `name` (`base`: the logarithm's), for exact u and v. where f(u) is
    irrational its enclosures come to leave v out; past the work budget of one rounded value it is nan, not
    known: `_image_meets` then is None (u or v has 30,000 bits or more, chosen to be that close). `seen` keeps the
    enclosures of one f(u) by precision, for the next v asked of it

    >>> _order('cosh', 1, Fraction(3, 2)), _order('log', 8, 3, 2)
    (1, 0)
    """
    value = elementary.exact(name, u, base)
    if value is not None:
        return (value > v) - (value < v)
    # cosh(u) > 2 ** abs(u) / 2, so a u past v's bits needs no enclosure, which would not fit or not end
    if name == 'cosh' and (v == INF or v != -INF and abs(u) > math.ceil(abs(v)).bit_length() + 2):
        return -1 if v == INF else 1
    p = 64
    with elementary._metered(elementary._Work()) as work:
        while True:
            try:
                if seen is not None and p in seen:
                    lo, hi = seen[p]
                else:
                    lo, hi = elementary._enclose(name, Fraction(u), p, base)
                    if seen is not None:
                        seen[p] = lo, hi
                if lo > v or hi < v:
                    return 1 if lo > v else -1
            except elementary._Retry:
                pass
            if not work.can_double():
                return math.nan
            p *= 2


def _decorated(name: str, c: Any, x: Any, preimage: Callable[..., Cuts], solves: Callable[..., Optional[bool]],
               given: Sequence[Any], periodic: bool,
               holds: Optional[Callable[..., Optional[bool]]]) -> DecoratedInterval:
    """the decorated reverse op (M13's merge of M13e and M13g): the op on the operands' intervals,
    decorated trv as 1788 decorates a reverse op's result (`decorated.py::_trivial`). an operand is a
    DecoratedInterval or a real number (a point); a bare MultiInterval is refused, as the wrapper's
    ops refuse it, but for the omitted `x` (the default, the affine extended reals)"""
    def interval(a: Any) -> Any:
        if isinstance(a, DecoratedInterval):
            return a.interval
        if a is not _REALS and (not isinstance(a, Real) or isinstance(a, bool)):
            raise TypeError(f'{name}: expected a DecoratedInterval or a real number, got {type(a).__name__}')
        return a  # a number, or the default x
    result = _reverse(name, interval(c), interval(x), preimage, solves, tuple(map(interval, given)), periodic, holds)
    return _trivial(result)  # type: ignore[arg-type]  # undecorated operands: a MultiInterval


@overload
def sqr_rev(c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def sqr_rev(c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def sqr_rev(c: Any, x: Any = ...) -> MultiInterval: ...


def sqr_rev(c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : t ** 2 in c}` (ieee 1788's sqrRev; with `x`, sqrRevBin)

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `sqr_rev(2.0, math.sqrt(2))` is empty. to ask whether `x` is the double nearest a solution, meet afterwards:
    `sqr_rev(2.0) & MultiInterval(math.sqrt(2))`. this works only to nearest with a float `c`: with an exact one, or
    in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure and the meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> sqr_rev(M(0.0, 25.0), M(-4.1, 6.0))
    MultiInterval.parse('[-4.1, 5.0]')
    >>> sqr_rev(M(-10, -1))
    MultiInterval.parse('{}')
    >>> x = 2.0 ** 0.5  # the double nearest sqrt(2), not sqrt(2) itself
    >>> sqr_rev(2.0, x), sqr_rev(2.0) & M(x)
    (MultiInterval.parse('{}'), MultiInterval.parse('[1.4142135623730951]'))
    """
    return _reverse('sqr_rev', c, x, lambda cuts, outward: _even(cuts, _SQRT, outward), _pown_solves(2),
                    holds=_pown_holds(2))


_SQRT = named('sqrt', _NON_NEGATIVE)


@overload
def abs_rev(c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def abs_rev(c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def abs_rev(c: Any, x: Any = ...) -> MultiInterval: ...


def abs_rev(c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : abs(t) in c}` (ieee 1788's absRev; with `x`, absRevBin)

    >>> from multiinterval import MultiInterval as M
    >>> abs_rev(M.parse('[-1, 1) | (2, 3]'))
    MultiInterval.parse('{ [-3, -2) , (-1, 1) , (2, 3] }')
    """
    return _reverse('abs_rev', c, x, lambda cuts, outward: _even(cuts, _IDENTITY, outward),
                    lambda cuts, s: _meets(ops.absolute(s), cuts))


@overload
def pown_rev(c: DecoratedInterval, n: int, x: Any = ...) -> DecoratedInterval: ...

@overload
def pown_rev(c: Any, n: int, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def pown_rev(c: Any, n: int, x: Any = ...) -> MultiInterval: ...


def pown_rev(c: Any, n: int, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : t ** n in c}` for an int n (ieee 1788's pownRev; with `x`, pownRevBin). `t ** 0` is 1
    everywhere, ±inf included; for n < 0, 0 has no value (`1/[0]` is empty) and `(±inf) ** n` is 0

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `pown_rev(2.0, 2, math.sqrt(2))` is empty. to ask whether `x` is the double nearest a solution, meet afterwards:
    `pown_rev(2.0, 2) & MultiInterval(math.sqrt(2))`. this works only to nearest with a float `c`: with an exact
    one, or in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure and the meet is `{}`
    too

    >>> from multiinterval import MultiInterval as M
    >>> pown_rev(M(-8, 27), 3)
    MultiInterval.parse('[-2, 3]')
    >>> pown_rev(M(1, 4), -2)
    MultiInterval.parse('{ [-1, -1/2] , [1/2, 1] }')
    >>> pown_rev(M.parse('[0, inf)'), -1)
    MultiInterval.parse('{ [-inf] , (0, inf] }')
    """
    if isinstance(n, bool) or not isinstance(n, Integral) or is_numpy_time(n):
        raise TypeError(f'pown_rev: the exponent must be an int, got {type(n).__name__}')
    n = int(n)  # numpy's ints too
    if n == 0:
        return _reverse('pown_rev', c, x, lambda cuts, outward: kernel.REALS if kernel.contains_point(cuts, 1) else (),
                        lambda cuts, s: kernel.contains_point(cuts, 1))
    if n > 0:  # t ** n rises from 0 to inf on [0, inf]
        branch = named('rootn', _NON_NEGATIVE, base=n)
    else:  # falls from inf (not attained: 0 has no value) to 0 (at inf) on (0, inf]
        branch = named('rootn', _one(0, INF, True, False), increasing=False, base=n)
    parity = _even if n % 2 == 0 else _odd
    return _reverse('pown_rev', c, x, lambda cuts, outward: parity(cuts, branch, outward), _pown_solves(n),
                    holds=_pown_holds(n))


def _pown_solves(n: int) -> Callable[[Cuts, Cuts], Optional[bool]]:
    """`solves(c, s)` for `t ** n in c`, n != 0: a negative t by the power of -t (`_power_solves`)"""
    def solves(c: Cuts, s: Cuts) -> Optional[bool]:
        return _any(_power_solves(kernel.intersection(t, _NON_NEGATIVE), _one(n, n), values)
                    for t, values in ((s, c), (negate(s), negate(c) if n % 2 else c)))
    return solves


def _pown_holds(n: int) -> Callable[[Cuts, Cuts], Optional[bool]]:
    """`holds(c, s)` for `t ** n in c` at the one point of s: the power itself where it is short, else `_pown_solves`"""
    def holds(c: Cuts, s: Cuts) -> Optional[bool]:
        t = s[0].value
        if t != 0 and elementary.exact_power_bits(t, n) <= elementary.EXACT_POWER_LIMIT:
            return kernel.contains_point(c, Fraction(t) ** n)
        return _pown_solves(n)(c, s)
    return holds


@overload
def cosh_rev(c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def cosh_rev(c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def cosh_rev(c: Any, x: Any = ...) -> MultiInterval: ...


def cosh_rev(c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : cosh(t) in c}` (ieee 1788's coshRev; with `x`, coshRevBin)

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `cosh_rev(2.0, 1.3169578969248168)` is empty. to ask whether `x` is the double nearest a solution, meet
    afterwards: `cosh_rev(2.0) & MultiInterval(1.3169578969248168)`. this works only to nearest with a float `c`:
    with an exact one, or in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure and the
    meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> cosh_rev(M(1, 2), M(0, 10))
    MultiInterval.parse('[0, 1.3169578969248168)')
    """
    return _reverse('cosh_rev', c, x, lambda cuts, outward: _even(cuts, _ACOSH, outward), _cosh_solves,
                    holds=_once_each_size(_cosh_holds))


def _cosh_solves(c: Cuts, s: Cuts) -> Optional[bool]:
    def meets(lo: Value, lo_closed: bool, hi: Value, hi_closed: bool) -> Optional[bool]:
        low = partial(_order, 'cosh', lo), lo_closed
        return _image_meets(low, low if lo == hi else (partial(_order, 'cosh', hi), hi_closed), c)
    return _any(starmap(meets, kernel.pieces(ops.absolute(s))))


_ACOSH = named('acosh', _one(1, INF))


# MULTIPLICATION (M13e: ieee 1788's mulRev, mulRevTen and mulRevToPair)

@overload
def mul_rev(b: DecoratedInterval, c: Any, x: Any = ...) -> DecoratedInterval: ...

@overload
def mul_rev(b: Any, c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def mul_rev(b: Any, c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def mul_rev(b: Any, c: Any, x: Any = ...) -> MultiInterval: ...


def mul_rev(b: Any, c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : t * y in c for some y in b}`, `*` being the library's (ieee 1788's mulRev; with `x`,
    mulRevTen; mulRevToPair's two intervals are the pieces of this one set)

    `*` is the set of the values of the defined pairs (`multiinterval.ops`), so `t` is in the result iff
    `{t} * b` meets `c`. `0 * ±inf` has no value and `±inf * y` is the signed infinity for `y != 0`,
    so, by the kind of `t` (the derivation, for `_mul_preimage`):

    * `t = 0`: `0 * y = 0` for every finite `y`, so 0 is in iff `0 ∈ c` and `b` has a finite point
    * finite `t != 0`: from a finite `y != 0`, `t = v / y` for a finite `v != 0` of `c` (`v = 0`
      gives `t = 0`); from `y = 0`, every such `t` if `0 ∈ b` and `0 ∈ c`; from `y = ±inf`, every
      `t` of the sign that makes `t * y` an infinity of `c`
    * `t = ±inf`: `t * y` is an infinity for every `y != 0` (none for `y = 0`), so `t` is in iff `c`
      holds the infinity it makes with a nonzero point of `b`

    ieee 1788 answers the hull (or two intervals, mulRevToPair) and has no infinite points: `0 * y =
    0` for every `y` there. every end is 0, ±inf or a quotient `v / w` of an end of `c` by one of `b`,
    computed by the library's own division (`multiinterval.ops.div`), so it is rounded exactly where the
    division `c / w` would round it: exact for int and Fraction ends, and where a float is involved
    to nearest in a `MultiInterval` (as `/` closes its ends) or outward in an `OutwardMultiInterval` (a moved end
    open). a point `b = [w]`, `w` finite and nonzero, gives `c / w` in both classes. then `∩ x`

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `mul_rev(3.0, 1.0, 1 / 3)` is empty. to ask whether `x` is the double nearest a solution, meet afterwards:
    `mul_rev(3.0, 1.0) & MultiInterval(1 / 3)`. this works only to nearest with a float `b` or `c`: with an exact
    one, or in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure and the meet is `{}`
    too

    >>> from multiinterval import MultiInterval as M
    >>> mul_rev(M(2, 4), M(1, 8))
    MultiInterval.parse('[1/4, 4]')
    >>> mul_rev(M(-1, 1), M(1, 2))  # 1788 answers entire (mulRev) or the two pieces (mulRevToPair)
    MultiInterval.parse('{ (-inf, -1] , [1, inf) }')
    >>> mul_rev(M(0), M(0))  # t * 0 = 0 for every finite t; inf * 0 has no value
    MultiInterval.parse('(-inf, inf)')
    >>> mul_rev(M.parse('[1, inf]'), M(3), M(0, 10))  # 0 * inf has no value, so 0 is not in
    MultiInterval.parse('(0, 3]')
    """
    return _reverse('mul_rev', c, x, _mul_preimage, _mul_solves, given=(b,), holds=_mul_holds)


_REAL_LINE = _one(-INF, INF, False, False)  # (-inf, inf)
_NEGATIVE = _one(-INF, 0, False, False)
_POSITIVE = _one(0, INF, False, False)
_NONZERO = kernel.union(_NEGATIVE, _POSITIVE)  # the finite t != 0, and the finite y != 0
_SIDE = {1: _one(0, INF, False, True), -1: _one(-INF, 0, True, False)}  # the y != 0 of each sign, ±inf included
_FINITE_OF_SIGN = {1: _POSITIVE, -1: _NEGATIVE}


def _mul_solves(b: Cuts, c: Cuts, s: Cuts) -> bool:
    return _meets(_quietly(lambda: ops.mul(s, exact_cuts(b))), c)


def _mul_holds(b: Cuts, c: Cuts, s: Cuts) -> bool:
    """
    `_mul_solves` at the one point of s: `t * b` piece by piece, its ends exact, each found in c by one bisection
    (c may have many pieces, IV-97) and no set built (IV-112)
    """
    t = s[0].value
    if t == 0:  # 0 * ±inf has no value: the product's own rules
        return _mul_solves(b, c, s)
    for lo, lo_closed, hi, hi_closed in kernel.pieces(b):  # t != 0 keeps the piece's shape
        # the sign alone times ±inf: a Fraction too small or too large for a float has no product with it
        ends = [((y if t > 0 else -y) if is_infinite(y) else t * Fraction(y), closed)
                for y, closed in ((lo, lo_closed), (hi, hi_closed))]
        if t < 0:
            ends.reverse()
        start, stop = start_cut(*ends[0]), end_cut(*ends[1])
        i = bisect_right(c, start)  # odd: start is inside a piece of c; else c[i] starts the next one
        if i % 2 == 1 or (i < len(c) and c[i] < stop):
            return True
    return False


def _mul_preimage(b: Cuts, c: Cuts, outward: bool) -> Cuts:
    """`{t : t * y in c for some y in b}` for non-empty `b` and `c` (the cases: `mul_rev`); only the
    quotients round, in `ops.div`"""
    has = kernel.contains_point
    parts = []
    if has(c, 0) and kernel.intersection(b, _REAL_LINE):  # t = 0
        parts.append(_one(0, 0))
    b_nonzero, c_nonzero = kernel.intersection(b, _NONZERO), kernel.intersection(c, _NONZERO)
    if b_nonzero and c_nonzero:  # finite t != 0 and finite y != 0: t = v / y, never 0 nor ±inf
        parts.append(ops.div(c_nonzero, b_nonzero, outward))
    if has(b, 0) and has(c, 0):  # finite t != 0 and y = 0
        parts.append(_NONZERO)
    for c_sign in (1, -1):  # an infinity of c, made by t * y with y = ±inf or t = ±inf
        if not has(c, c_sign * INF):
            continue
        for y_sign in (1, -1):
            if has(b, y_sign * INF):  # every finite t != 0 of the sign that makes c_sign * inf
                parts.append(_FINITE_OF_SIGN[c_sign * y_sign])
            if kernel.intersection(b, _SIDE[y_sign]):  # t = ±inf with a nonzero y of this sign
                parts.append(_one(c_sign * y_sign * INF, c_sign * y_sign * INF))
    return kernel.union(*parts)


# PERIODIC FUNCTIONS (M13e: ieee 1788's sinRev, cosRev, tanRev and their *Bin forms; D12)

class _Periodic(NamedTuple):
    """
    a periodic f as its branches: the k-th holds the finite t with `floor(t / pi - offset) = k` (its
    ends aside), and `branch(k)` is it, with the inverse `m pi + sign * g(v)` for g `elementary`'s
    asin, acos or atan
    """
    name: str
    image: Cuts
    offset: Fraction
    branch: Callable[[int], Branch]
    gapless: bool  # whether a c holding the whole image has every finite t in its preimage (no poles)


def _trig_branch(g: str, image: Cuts, sign: int, m: int, increasing: bool) -> Branch:
    """the branch whose inverse is `m pi + sign * g(v)`: rational only at m = 0 where g(v) = 0"""
    op = {'asin': 'sin_rev', 'acos': 'cos_rev', 'atan': 'tan_rev'}[g]  # the reverse op, for a give-up's warning
    return Branch(image, lambda v: 0 if m == 0 and elementary.exact(g, v) == 0 else None,
                  lambda v, direction: elementary.rounded_inverse_trig(g, v, sign, m, direction, op), increasing)


_UNIT = _one(-1, 1)
# sin on [k pi - pi/2, k pi + pi/2]: `k pi + (-1)**k asin v`, rising for an even k
_SIN = _Periodic('sin_rev', _UNIT, Fraction(-1, 2),
                 lambda k: _trig_branch('asin', _UNIT, 1 if k % 2 == 0 else -1, k, k % 2 == 0), True)
# cos on [k pi, (k + 1) pi]: `k pi + acos v`, falling, for an even k; `(k + 1) pi - acos v`, rising, for an odd k
_COS = _Periodic('cos_rev', _UNIT, Fraction(0),
                 lambda k: _trig_branch('acos', _UNIT, 1, k, False) if k % 2 == 0
                 else _trig_branch('acos', _UNIT, -1, k + 1, True), True)
# tan on (k pi - pi/2, k pi + pi/2): `k pi + atan v`, rising over all the reals; the poles between the
# branches have no value (as 0 for `1/x`), so they are in no preimage, and ±inf is not in the image
_TAN = _Periodic('tan_rev', _REAL_LINE, Fraction(-1, 2),
                 lambda k: _trig_branch('atan', _REAL_LINE, 1, k, True), False)

# over more branches than this, the preimage of a c that is not the whole image has more than
# ENUMERATION_CAP pieces: each period (two branches) holds a solution and a point that is not one
_BRANCH_LIMIT = 2 * ENUMERATION_CAP + 8


def _periodic_preimage(fn: _Periodic, x: Cuts, c: Cuts, outward: bool,
                       trim: Callable[[Cuts], Cuts] = _as_it_is) -> Cuts:
    """
    `{t in x : f(t) in c}` as the union of the branches' preimages meeting each piece of x, D12's cap
    as `steps.step` has it: a piece of x whose part would take the count of pieces past
    `ENUMERATION_CAP`, or holds infinitely many (unbounded), gives its part's hull, and one
    `HullWarning` is emitted. f has no value at ±inf, so they are in no preimage
    """
    # the pieces of c that meet the image, not cut to it: `branch_preimage` asks for the types of their own ends
    c = tuple(cut for p in kernel.pairs(c) if kernel.intersection(p, fn.image) for cut in p)
    x = kernel.intersection(x, _REAL_LINE)
    if not c or not x:
        return kernel.EMPTY
    if fn.gapless and kernel.is_subset(fn.image, c):  # every finite t: one piece, however wide x is
        return x
    out, count, hulled = [], 0, False
    for lo, lo_closed, hi, hi_closed in kernel.pieces(x):
        part = _one(lo, hi, lo_closed, hi_closed)
        # one branch more on each side: x may start inside the one-double slack of the enclosure of the
        # branch before it (just past a pole or an extremum), which the union of every branch holds
        first = None if lo == -INF else elementary.floor_over_pi(lo, fn.offset)[0] - 1
        last = None if hi == INF else elementary.floor_over_pi(hi, fn.offset)[0] + 1
        if first is not None and last is not None and last - first < _BRANCH_LIMIT:
            p = kernel.intersection(
                kernel.union(*(branch_preimage(c, fn.branch(k), outward) for k in range(first, last + 1))), part)
            if count + len(p) // 2 <= ENUMERATION_CAP:
                count += len(p) // 2
                out.append(p)
                continue
            hull = kernel.hull(trim(p))
        else:
            hull = _periodic_hull(fn, c, part, first, last, outward, trim)
        out.append(hull if outward else _to_own_ends(fn, c, part, hull))
        hulled = True
    if hulled:
        warn(HullWarning, f'more than {ENUMERATION_CAP} pieces, or infinitely many, so their hull '
                          f'was returned', op=fn.name)
    return kernel.union(*out)


def _periodic_hull(fn: _Periodic, c: Cuts, part: Cuts, first: Optional[int], last: Optional[int],
                   outward: bool, trim: Callable[[Cuts], Cuts] = _as_it_is) -> Cuts:
    """
    the hull of the preimage in one piece of x spanning more than `_BRANCH_LIMIT` branches or unbounded
    (`first`/`last` None): every branch holds a solution, so the preimage is unbounded where the piece
    is (never reaching ±inf, open there), and elsewhere its end is in one of the first branches met
    walking inward from the piece's end

    the walk leaps over the branches whose rounded preimage misses the ray from the piece's end inward
    (`_leap`, trig-rev-far; far out it starts at a guess of `_hints`, IV-94): to nearest, every branch within half
    an ulp of the end rounds onto that one double, which an open end does not hold (ulp/(2 pi) branches, 2**942
    at 1e300), and past the doubles onto ±inf, which a finite end never holds. it lands on the branch the
    step-by-step walk would reach first, so the result is the same

    the branches may also all round outside the piece (IV-74): to nearest, over a gap between two far
    doubles, or past MAX, each rounds onto a double (or ±inf) the piece does not hold. so the walk ends, empty, at
    the first two consecutive branches that miss the ray from the piece's other end back over its start: by
    `_leap`'s argument the ends of a parity's rounded preimages only move away from that ray, so every later
    branch misses it too and none can meet the piece. few branches are tried: one that meets both rays but
    not the piece has solutions rounded to either side of it, so it straddles a point where the rounding
    changes, as at most two neighbouring branches do. an empty walk from one end means an empty one from the
    other, and nothing of the rounded preimage in the piece; `_keep_squeezed` then adds the doubles its solutions
    round onto

    where all ends of c round by one rule (floats to nearest, or every end outward), the first branch met has the hull's
    end value: the solutions of a later one are above it (walking up), so they round to no less. to nearest, with floats
    and exact numbers mixed in c, a later branch m can start one double below it, where its low end is exact, so rounded
    down, and that of k, the first branch met, was rounded to nearest (IV-88). so the pieces of c that are not of floats
    alone take the union of k, k + 1 and k + 2, which has the hull's end. for let m' be the one of k + 1 and k + 2 with
    m's parity, and take the piece of c that gives m its low end:

    * m' starts no higher than m, as its ends only move up from m' to m (`_leap`)
    * m' meets the piece of x. its solutions are above those of k, so its high end rounds to no less than k's low end
      did, and k's is past e, the piece's own low end, or open at e. past e, that is enough. open at e, k has solutions
      above e, so all those of m' are above e (e lies in branch k or before it) and no end of m' rounds below e: if its
      high end is e, so is its low end, and the preimage is squeezed onto the point e, which x holds

    the pieces of floats are walked apart, so that they end as they do alone: where sin's exact 1 cuts one, the enclosure
    of its solution in the next branch would move the end, with no solution beyond it. its closedness is taken (IV-75):
    that cut rounds the end of k outward, so open, where k + 1 or k + 2 (by the parity argument above) may hold the double
    itself, as the union of the branches does. so for a c reaching an end of the image, an open end is closed if one of
    the two holds it. they are not walked from an end where the hull of the others is already the piece's own: nothing in
    the piece is past that, and their walk is the slow one (0.9 s at 1e300, as for the floats alone)

    the hull of the branches can still leave out an end of the piece itself: `_to_own_ends`. `trim` takes off each
    branch what it holds at an end of the piece with no solution in x behind it, so the walk goes on past it (D-176)
    """
    if not outward and ops.mixed(c):
        floats = [p for p in kernel.pairs(c) if all(isinstance(cut.value, float) for cut in p)]
        other = [p for p in kernel.pairs(c) if p not in floats]
        if floats and other:
            found = _periodic_hull(fn, kernel.normalize(other), part, first, last, outward, trim)
            if found == part:
                return found
            if found:  # an end not walked from is infinite, and cut to the piece's
                first, last = None if found[0] == part[0] else first, None if found[-1] == part[-1] else last
            by_floats = _periodic_hull(fn, kernel.normalize(floats), part, first, last, outward, trim)
            return kernel.hull(kernel.union(found, kernel.intersection(by_floats, part)))
    more = 2 if not outward and ops.mixed(c) else 0  # branches to take after the first one met
    # whether c reaches an end of the image, where the cut to it is exact and so rounds a branch's end outward
    cut = not outward and (c[0].value <= fn.image[0].value or c[-1].value >= fn.image[-1].value)
    preimages = {}

    def preimage(k: int) -> Cuts:
        if k not in preimages:
            preimages[k] = branch_preimage(c, fn.branch(k), outward)
        return preimages[k]

    def walk(k: int, step: int, ray: Cuts, back: Cuts) -> Cuts:
        k = _leap(lambda j: not kernel.intersection(preimage(j), ray), k, step, _hints(fn, k, step, ray))
        while kernel.intersection(preimage(k), back) or kernel.intersection(preimage(k + step), back):
            found = trim(kernel.intersection(preimage(k), part))
            if found:
                found = kernel.union(found, *(kernel.intersection(preimage(k + n * step), part)
                                              for n in range(1, more + 1)))
                end = found[0 if step == 1 else -1].value
                if cut and not kernel.contains_point(found, end) and any(
                        kernel.contains_point(kernel.intersection(preimage(k + n * step), part), end) for n in (1, 2)):
                    found = kernel.union(found, _one(end, end))  # held by a later branch: the flag alone
                return trim(found)
            k += step
        return kernel.EMPTY

    (part_lo, part_lo_closed, part_hi, part_hi_closed), = kernel.pieces(part)
    # from each end inward, closed at its infinite end (`_leap`) but where that is the piece's own open end
    up = _one(part_lo, INF, part_lo_closed, True)
    down = _one(-INF, part_hi, True, part_hi_closed)
    lo: Value = -INF
    hi: Value = INF
    lo_closed = hi_closed = False
    if first is not None:
        found = walk(first, 1, up, down)
        if not found:
            return kernel.EMPTY
        lo, lo_closed = next(kernel.pieces(found))[:2]
    if last is not None:
        found = walk(last, -1, down, up)
        if not found:
            return kernel.EMPTY
        hi, hi_closed = next(kernel.pieces(found[-2:]))[2:]
    return _one(lo, hi, lo_closed, hi_closed)


def _to_own_ends(fn: _Periodic, c: Cuts, part: Cuts, hull: Cuts) -> Cuts:
    """
    a hull of c's preimage in one piece of x, to nearest, with each closed end of that piece that is a solution (IV-88,
    IV-93). it can be in no branch's rounded preimage: a float end of c that is open rounds onto it and is open there,
    and far out every branch near may do so. `f(t) in c` at the one point t is decided exactly, without rounding

    an empty hull stays so: `_keep_squeezed` asks for its solutions
    """
    if not hull:
        return hull
    (lo, lo_closed, hi, hi_closed), = kernel.pieces(part)
    for t, closed in ((lo, lo_closed), (hi, hi_closed)):
        if closed and not kernel.contains_point(hull, t):
            at = partial(_order, fn.name[:-len('_rev')], t), True
            if _decided(fn.name, _image_meets(at, at, c)):
                hull = kernel.hull(kernel.union(hull, _one(t, t)))
    return hull


# at a k past this `elementary.rounded_inverse_trig` rounds every branch as a value past the doubles, by k's sign
# alone (its own bound is 2**1026; 4 more, for the k + 1 and k - 1 of cos's branches and the pair `_leap` tries)
_PAST_DOUBLES = 2 ** 1026 + 4


def _hints(fn: _Periodic, k: int, step: int, ray: Cuts) -> Iterator[int]:
    """
    guesses for `_leap`, largest first, of how many branches from k on round onto doubles outside the ray: those
    up to the middle of the ray's first gap between doubles, and of its second, less 4. none below 2**60, where
    there are few, or past the doubles. `_leap` checks a guess before it uses it, so it sets only the speed (IV-94)

    a generator: nothing is computed unless `_leap` has a branch to pass
    """
    try:
        d = float(ray[0 if step == 1 else -1].value)
    except OverflowError:  # an exact end past the doubles
        return
    if math.isinf(d) or abs(d) < 2.0 ** 60:
        return
    guesses = []
    for _ in range(2):
        following = math.nextafter(d, step * INF)  # inward
        if math.isinf(following):
            break
        middle = (Fraction(d) + Fraction(following)) / 2
        guesses.append(abs(elementary.floor_over_pi(middle, fn.offset)[0] - k) - 4)
        d = following
    yield from (n for n in reversed(guesses) if n > 1)


def _leap(misses: Callable[[int], bool], k: int, step: int, hints: Iterable[int] = ()) -> int:
    """
    the first branch from k on (in the direction `step`) that `misses` does not hold for, or one before
    it: `misses(j)` says branch j's rounded preimage misses the ray from the piece's end inward, so it
    cannot meet the piece, and the walk may start past every such j

    found by a gallop then a bisection, on pairs: within one parity of j (every j for tan), each end of
    a branch's rounded preimage is `round(j pi + C)`, one constant C and one rounding direction per end
    (the branches: `_SIN`, `_COS`, `_TAN`), so it only moves inward as j does; and an end lying on the
    ray's own end that is closed stays closed while it lies there (its flag is constant, or its piece
    is squeezed onto that one double, and stays squeezed; a squeezed piece may close an open end, never open
    a closed one). an end moved out to hold an exact end's solution (`reaching`)
    is the outer of two such ends, so all of this holds for it. so per parity `misses` holds up to some j and
    never after it, and over all j so does "j and j + step both miss". the ray is closed at its
    infinite end: past the doubles a branch rounds onto that infinity, which must not count as missing

    a hint is a guess at how far the gallop will get: the first at which both miss starts it there, any other is
    dropped. by the above, the branch returned is the same for any hints (IV-94)

    from `_PAST_DOUBLES` on, every branch of one parity and sign of j rounds alike, whatever j is, so the gallop starts
    there: for an x that ends at 10**10000 it had 10**10000 branches to double its way over (IV-75)
    """
    def both(n: int) -> bool:
        return misses(k + n * step) and misses(k + (n + 1) * step)

    if not both(0):
        return k
    low, high = 0, 1  # both(low) holds, both(high) is to be tried
    if k * step < 0 and abs(k) > _PAST_DOUBLES:  # inward from past the doubles: every branch there misses as k does
        k += (abs(k) - _PAST_DOUBLES) * step
        high = _PAST_DOUBLES // 2  # the first that may not miss is about 2 pi times nearer to 0
    else:
        for n in hints:
            if both(n):
                low, high = n, n + 1
                break
    start = low
    while both(high):
        low, high = high, start + 2 * (high - start)
    while high - low > 1:
        middle = (low + high) // 2
        if both(middle):
            low = middle
        else:
            high = middle
    return k + (low + 2) * step  # every branch up to low + 1 misses


@overload
def sin_rev(c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def sin_rev(c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def sin_rev(c: Any, x: Any = ...) -> MultiInterval: ...


def sin_rev(c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : sin(t) in c}` (ieee 1788's sinRev; with `x`, sinRevBin), sin having no value at ±inf

    the exact pieces over a bounded `x`, where 1788 answers their hull: every end is `k pi ± asin v`,
    irrational but where it is 0, so its tightest float enclosure, open (a float `c` rounds as the
    other reverse ops do). past `steps.ENUMERATION_CAP` pieces, or infinitely many (an unbounded `x`,
    the default among them), their hull and a `HullWarning` (D12). a `c` holding [-1, 1] needs no
    hull: every finite t is a solution

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `sin_rev(0.5, 0.5235987755982989)` is empty. to ask whether `x` is the double nearest a solution, meet
    afterwards: `sin_rev(0.5, MultiInterval(0.0, 1.0)) & MultiInterval(0.5235987755982989)`. this works only to
    nearest with a float `c`: with an exact one, or in an `OutwardMultiInterval`, a solution that is no double stays
    an open enclosure and the meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> len(sin_rev(M(0.5, 1), M(0, 20)).pieces)  # D12's example
    4
    >>> sin_rev(M(0), M(-1, 4))
    MultiInterval.parse('{ [0] , (3.141592653589793, 3.1415926535897936) }')
    >>> sin_rev(M(-1, 1))
    MultiInterval.parse('(-inf, inf)')
    >>> sin_rev(M(2))
    MultiInterval.parse('{}')
    """
    return _reverse('sin_rev', c, x, _periodic(_SIN),
                    lambda x, c, s: _trig_solves('sin', c, s), given=(x,), periodic=True, holds=_trig_holds('sin'))


@overload
def cos_rev(c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def cos_rev(c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def cos_rev(c: Any, x: Any = ...) -> MultiInterval: ...


def cos_rev(c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : cos(t) in c}` (ieee 1788's cosRev; with `x`, cosRevBin): as `sin_rev`, the ends
    `2k pi ± acos v`

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `cos_rev(0.0, math.pi / 2)` is empty. to ask whether `x` is the double nearest a solution, meet afterwards:
    `cos_rev(0.0, MultiInterval(1.0, 2.0)) & MultiInterval(math.pi / 2)`. this works only to nearest with a float
    `c`: with an exact one, or in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure
    and the meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> cos_rev(M(1), M(-1, 7))
    MultiInterval.parse('{ [0] , (6.283185307179586, 6.283185307179587) }')
    >>> x = 1.5707963267948966  # the double nearest pi / 2, not pi / 2 itself
    >>> cos_rev(0.0, x), cos_rev(0.0, M(1.0, 2.0)) & M(x)
    (MultiInterval.parse('{}'), MultiInterval.parse('[1.5707963267948966]'))
    """
    return _reverse('cos_rev', c, x, _periodic(_COS),
                    lambda x, c, s: _trig_solves('cos', c, s), given=(x,), periodic=True, holds=_trig_holds('cos'))


@overload
def tan_rev(c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def tan_rev(c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def tan_rev(c: Any, x: Any = ...) -> MultiInterval: ...


def tan_rev(c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : tan(t) in c}` (ieee 1788's tanRev; with `x`, tanRevBin): as `sin_rev`, the ends
    `k pi + atan v`. the poles `pi/2 + k pi` have no value, so they are in no preimage (as 0 is in none
    of `pown_rev(c, -1)`), even for a `c` holding ±inf, which is therefore no solution at all; since
    every branch has one, any `c` with a finite point over an unbounded `x` gives a hull

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `tan_rev(1.0, 0.7853981633974483)` is empty. to ask whether `x` is the double nearest a solution, meet
    afterwards: `tan_rev(1.0, MultiInterval(0.0, 1.0)) & MultiInterval(0.7853981633974483)`. this works only to
    nearest with a float `c`: with an exact one, or in an `OutwardMultiInterval`, a solution that is no double stays
    an open enclosure and the meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> tan_rev(M(1), M(0, 4))
    MultiInterval.parse('{ (0.7853981633974483, 0.7853981633974484) , (3.9269908169872414, 3.926990816987242) }')
    >>> tan_rev(M.parse('[inf]'))
    MultiInterval.parse('{}')
    """
    return _reverse('tan_rev', c, x, _periodic(_TAN),
                    lambda x, c, s: _trig_solves('tan', c, s), given=(x,), periodic=True, holds=_trig_holds('tan'))


def _periodic(fn: _Periodic) -> Callable[[Cuts, Cuts, bool], Cuts]:
    """the preimage function `_reverse` calls: x comes first, as the periodic ops' `given`, since which
    branches to list depends on it"""
    def preimage(x: Cuts, c: Cuts, outward: bool, trim: Callable[[Cuts], Cuts] = _as_it_is) -> Cuts:
        return _periodic_preimage(fn, x, c, outward, trim)
    return preimage


# POWER (M13e: ieee 1788's powRev1 and powRev2, the reverse ops of pow, D11)
#
# the library's pow (`functions.pow_`) at a point: `0 ** y` = 0 for y in (0, inf], and nothing for
# y <= 0; `1 ** y` = 1 for a finite y, nothing at ±inf; `inf ** y` = inf for y in (0, inf], 0 for y in
# [-inf, 0), nothing at 0; `x ** 0` = 1 for a finite x > 0; for x in (0, 1) ∪ (1, inf), `x ** inf` is 0
# below 1 and inf above, `x ** -inf` the reverse; a negative base has no value. every other `x ** y`
# (x in (0, 1) ∪ (1, inf) finite, y finite and not 0) is finite, positive and not 1

_OPEN_UNIT = _one(0, 1, False, False)  # (0, 1)
_ABOVE_ONE = _one(1, INF, False, False)  # (1, inf)
_BASES = kernel.union(_OPEN_UNIT, _ABOVE_ONE)  # the finite x > 0 but 1, and the values x ** y there
_BASE_PARTS = ((-1, _OPEN_UNIT), (1, _ABOVE_ONE))  # by the side of 1 (ln's sign)
_EXPONENT_PARTS = ((-1, _NEGATIVE), (1, _POSITIVE))  # the finite y != 0, by sign
_UP_TO_INF = _one(0, INF, False, True)  # (0, inf]: the y with `0 ** y` = 0 and `inf ** y` = inf
_FROM_MINUS_INF = _one(-INF, 0, True, False)  # [-inf, 0): the y with `inf ** y` = 0
_BELOW_ONE_FROM_0 = _one(0, 1, True, False)  # [0, 1): the x with `x ** inf` = 0
_ABOVE_ONE_TO_INF = _one(1, INF, False, True)  # (1, inf]: the x with `x ** inf` = inf and `x ** -inf` = 0


@overload
def pow_rev1(b: DecoratedInterval, c: Any, x: Any = ...) -> DecoratedInterval: ...

@overload
def pow_rev1(b: Any, c: DecoratedInterval, x: Any = ...) -> DecoratedInterval: ...

@overload
def pow_rev1(b: Any, c: Any, x: DecoratedInterval) -> DecoratedInterval: ...

@overload
def pow_rev1(b: Any, c: Any, x: Any = ...) -> MultiInterval: ...


def pow_rev1(b: Any, c: Any, x: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{t in x : t ** y in c for some y in b}`, `**` being the library's pow (`functions.pow_`, D11:
    ieee 1788's pow, with ±inf as points where it has a limit); ieee 1788's powRev1

    `t` is in the result iff `{t} ** b` meets `c`. by the kind of `t` (the derivation, for `_pow1_preimage`):

    * `t = 0`: iff `0 ∈ c` and `b` meets `(0, inf]`; `t = 1`: iff `1 ∈ c` and `b` has a finite point;
      `t = inf`: iff `inf ∈ c` and `b` meets `(0, inf]`, or `0 ∈ c` and `b` meets `[-inf, 0)`
    * a finite `t > 0` other than 1: from `y = 0`, all of them if `0 ∈ b` and `1 ∈ c`; from `y = inf`,
      those below 1 if `0 ∈ c` and those above 1 if `inf ∈ c` (`y = -inf` the other way round); from a
      finite `y != 0`, `t = v ** (1/y)` for `v` in `c ∩ ((0, 1) ∪ (1, inf))`: the library's pow of those
      `v` by those `1/y`, box by box (`functions._power_box`), so an end is exact where rational and
      rounded where not exactly as `**` rounds `v ** (1/y)` (to nearest in a `MultiInterval` with a
      float operand, an open end closed where its double is a solution; outward in an `OutwardMultiInterval`, a moved end
      open; for exact
      operands, an irrational end is its tightest float enclosure, open)

    1788 answers the hull and has no infinite points. then `∩ x`

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `pow_rev1(2.0, 2.0, math.sqrt(2))` is empty. to ask whether `x` is the double nearest a solution, meet
    afterwards: `pow_rev1(2.0, 2.0) & MultiInterval(math.sqrt(2))`. this works only to nearest with a float `b` or
    `c`: with an exact one, or in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure
    and the meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> pow_rev1(M(2), M(4, 9))
    MultiInterval.parse('[2, 3]')
    >>> pow_rev1(M(-1, 1), M(2))  # t = 2 ** (1/y): [2, inf) for y in (0, 1], (0, 1/2] for y in [-1, 0)
    MultiInterval.parse('{ (0, 1/2] , [2, inf) }')
    >>> pow_rev1(M(0), M(1))  # t ** 0 = 1 for a finite t > 0; 0 ** 0 and inf ** 0 have no value
    MultiInterval.parse('(0, inf)')
    >>> pow_rev1(M(-2), M(0, 1))  # inf ** -2 = 0; 0 ** -2 has no value
    MultiInterval.parse('[1, inf]')
    >>> print(pow_rev1(M(2), M(2)))
    (1.414213562373095, 1.4142135623730951)
    """
    return _reverse('pow_rev1', c, x, _pow1_preimage, _pow1_solves, given=(b,), holds=_pow1_solves)


def _pow1_solves(b: Cuts, c: Cuts, s: Cuts) -> Optional[bool]:
    return _power_solves(s, exact_cuts(b), c)


def _pow1_preimage(b: Cuts, c: Cuts, outward: bool) -> Cuts:
    """`{t : t ** y in c for some y in b}` for non-empty `b` and `c` (the cases: `pow_rev1`)"""
    has, meets = kernel.contains_point, _meets
    parts = []
    if has(c, 0) and meets(b, _UP_TO_INF):  # 0 ** y = 0 for y > 0
        parts.append(_one(0, 0))
    if has(c, 1) and meets(b, _REAL_LINE):  # 1 ** y = 1 for a finite y
        parts.append(_one(1, 1))
    if (has(c, INF) and meets(b, _UP_TO_INF)) or (has(c, 0) and meets(b, _FROM_MINUS_INF)):  # inf ** y
        parts.append(_one(INF, INF))
    if has(b, 0) and has(c, 1):  # t ** 0 = 1
        parts.append(_BASES)
    for y, small, large in ((INF, 0, INF), (-INF, INF, 0)):  # t ** ±inf: by the side of 1, 0 or inf
        if has(b, y):
            if has(c, small):
                parts.append(_OPEN_UNIT)
            if has(c, large):
                parts.append(_ABOVE_ONE)
    as_float = has_finite_float(b) or has_finite_float(c)
    powers, boxes = [], []
    for sv, v_part in _BASE_PARTS:  # finite t and y != 0: t = v ** (1/y), v = t ** y in (0, 1) ∪ (1, inf)
        for sw, w_part in _EXPONENT_PARTS:
            for v in kernel.pieces(kernel.intersection(c, v_part)):
                for w in kernel.pieces(kernel.intersection(b, w_part)):
                    y = _reciprocal(w, sw)
                    lo, lo_closed, hi, hi_closed = power = functions._power_box(v, y, sv, sw, as_float, outward)
                    powers.append(power)
                    boxes.append((v, y, sv, sw))
                    parts.append(_one(lo, hi, lo_closed, hi_closed))
    result = kernel.union(*parts)
    if not outward and len(result) > 2 and ops.mixed(b, c):
        return functions.without_false_gaps(result, powers, boxes)
    return result


def _power_solves(bases: Cuts, exponents: Cuts, c: Cuts) -> Optional[bool]:
    """
    whether `t ** y in c` for some t of `bases` and y of `exponents`, sets of exact numbers: the boxes of
    `functions.pow_`, with each corner's power compared exactly with the ends of c, not rounded first; None if
    that is not known
    """
    known = True
    for p, q in product(kernel.pieces(bases), kernel.pieces(exponents)):
        for sx, px in functions._tagged_parts(p, functions._BASE_PARTS):
            for sy, py in functions._tagged_parts(q, functions._EXPONENT_PARTS):
                if sx == 0 or sx is None or sy == 0:
                    value = functions._power_box(px, py, sx, sy, False, True)  # a point, 0 or 1, or no value
                    if isinstance(value, tuple) and kernel.contains_point(c, value[0]):
                        return True
                    continue
                least, greatest = functions._power_extremes(px, py, sx, sy)
                low = partial(_power_order, *least[:2], sx, sy), least[2]
                high = low if least == greatest else (partial(_power_order, *greatest[:2], sx, sy), greatest[2])
                meets = _image_meets(low, high, c)
                if meets:
                    return True
                known = known and meets is not None
    return False if known else None


def _power_order(x: Any, y: Any, sx: int, sy: int, v: Value) -> float:
    """
    the sign of `x ** y - v` at a corner of a box (`functions._power_corner`): that of `y - log_x v`, or its opposite
    for x < 1
    """
    value = functions._exact_corner(x, y, sx, sy, elementary.EXACT_RESULT_LIMIT)
    if value is not None and value is not functions._TOO_LONG:
        return (value > v) - (value < v)
    if v <= 0 or v == INF:  # a power is finite and above 0
        return 1 if v <= 0 else -1
    return -sx * _order('log', Fraction(v), y, x)


def _reciprocal(w: Any, sign: int) -> Any:
    """`{1/y : y in w}` for a piece w of one sign, exactly: its ends swapped, 1/0 the signed infinity"""
    lo, lo_closed, hi, hi_closed = w

    def inverse(y: Any) -> Any:
        return sign * INF if y == 0 else 0 if is_infinite(y) else 1 / Fraction(y)
    return inverse(hi), hi_closed, inverse(lo), lo_closed


def _meets(cuts: Cuts, part: Cuts) -> bool:
    """whether the sets meet, by one bisection for each piece of the smaller: either may have many (IV-97)"""
    if len(part) > len(cuts):
        cuts, part = part, cuts
    return any(_cut_to(cuts, piece) for piece in kernel.pairs(part))


@overload
def pow_rev2(a: DecoratedInterval, c: Any, y: Any = ...) -> DecoratedInterval: ...

@overload
def pow_rev2(a: Any, c: DecoratedInterval, y: Any = ...) -> DecoratedInterval: ...

@overload
def pow_rev2(a: Any, c: Any, y: DecoratedInterval) -> DecoratedInterval: ...

@overload
def pow_rev2(a: Any, c: Any, y: Any = ...) -> MultiInterval: ...


def pow_rev2(a: Any, c: Any, y: Any = _REALS) -> Union[MultiInterval, DecoratedInterval]:
    """
    `{s in y : t ** s in c for some t in a}`, `**` being the library's pow (`functions.pow_`, D11);
    ieee 1788's powRev2

    `s` is in the result iff `a ** {s}` meets `c`. by the kind of `s` (the derivation, for `_pow2_preimage`):

    * `s = 0`: iff `1 ∈ c` and `a` meets `(0, inf)`; `s = inf`: iff `0 ∈ c` and `a` meets `[0, 1)`, or
      `inf ∈ c` and `a` meets `(1, inf]`; `s = -inf`: iff `inf ∈ c` and `a` meets `(0, 1)`, or `0 ∈ c` and
      `a` meets `(1, inf]`
    * a finite `s != 0`: from `t = 0`, every `s > 0` if `0 ∈ a` and `0 ∈ c`; from `t = 1`, every `s` if
      `1 ∈ a` and `1 ∈ c`; from `t = inf`, every `s > 0` if `inf ∈ c` and every `s < 0` if `0 ∈ c`;
      from a finite `t` in `(0, 1) ∪ (1, inf)`, `s = log_t v` for `v` in `c ∩ ((0, 1) ∪ (1, inf))`,
      box by box (`_log_box`), each end `elementary`'s correctly rounded `log(v, t)`: exact where
      rational (`log_4 2` = 1/2), else rounded as `pow_rev1` rounds

    1788 answers the hull and has no infinite points. then `∩ y`

    `x` is the exact number a float holds, so a point `x` that is a rounded solution usually gives `{}`:
    `pow_rev2(2.0, 3.0, 1.584962500721156)` is empty. to ask whether `x` is the double nearest a solution, meet
    afterwards: `pow_rev2(2.0, 3.0) & MultiInterval(1.584962500721156)`. this works only to nearest with a float `a`
    or `c`: with an exact one, or in an `OutwardMultiInterval`, a solution that is no double stays an open enclosure
    and the meet is `{}` too

    >>> from multiinterval import MultiInterval as M
    >>> pow_rev2(M(2), M(4, 8))
    MultiInterval.parse('[2, 3]')
    >>> pow_rev2(M(1, 4), M(2))  # log_t 2 for t in (1, 4]: [1/2, inf); 1 ** s is never 2
    MultiInterval.parse('[1/2, inf)')
    >>> pow_rev2(M(0), M(0))  # 0 ** s = 0 for s in (0, inf]
    MultiInterval.parse('(0, inf]')
    >>> print(pow_rev2(M(3), M(2)))
    (0.6309297535714574, 0.6309297535714575)
    """
    return _reverse('pow_rev2', c, y, _pow2_preimage, _pow2_solves, given=(a,), holds=_pow2_solves)


def _pow2_solves(a: Cuts, c: Cuts, s: Cuts) -> Optional[bool]:
    return _power_solves(exact_cuts(a), s, c)


def _pow2_preimage(a: Cuts, c: Cuts, outward: bool) -> Cuts:
    """`{s : t ** s in c for some t in a}` for non-empty `a` and `c` (the cases: `pow_rev2`)"""
    has, meets = kernel.contains_point, _meets
    parts = []
    if has(c, 1) and meets(a, _POSITIVE):  # t ** 0 = 1 for a finite t > 0
        parts.append(_one(0, 0))
    if (has(c, 0) and meets(a, _BELOW_ONE_FROM_0)) or (has(c, INF) and meets(a, _ABOVE_ONE_TO_INF)):  # t ** inf
        parts.append(_one(INF, INF))
    if (has(c, INF) and meets(a, _OPEN_UNIT)) or (has(c, 0) and meets(a, _ABOVE_ONE_TO_INF)):  # t ** -inf
        parts.append(_one(-INF, -INF))
    if has(a, 0) and has(c, 0):  # 0 ** s = 0 for s > 0
        parts.append(_POSITIVE)
    if has(a, 1) and has(c, 1):  # 1 ** s = 1
        parts.append(_NONZERO)
    if has(a, INF):  # inf ** s: inf for s > 0, 0 for s < 0
        if has(c, INF):
            parts.append(_POSITIVE)
        if has(c, 0):
            parts.append(_NEGATIVE)
    as_float = has_finite_float(a) or has_finite_float(c)
    for st, t_part in _BASE_PARTS:  # finite t and s != 0: s = log_t v, v = t ** s in (0, 1) ∪ (1, inf)
        for sv, v_part in _BASE_PARTS:
            for t in kernel.pieces(kernel.intersection(a, t_part)):
                for v in kernel.pieces(kernel.intersection(c, v_part)):
                    lo, lo_closed, hi, hi_closed = _log_box(v, t, sv, st, as_float, outward)
                    parts.append(_one(lo, hi, lo_closed, hi_closed))
    return kernel.union(*parts)


def _log_box(v: Any, t: Any, sv: int, st: int, as_float: bool, outward: bool) -> Any:
    """
    `{log_r u : u in v, r in t}` as a piece, for pieces v and t on sides `sv` and `st` of 1: `log_r u =
    ln u / ln r` rises with u iff `st > 0` and with r iff `sv < 0`, so the least value is at v's low end
    iff `st > 0` and t's low end iff `sv < 0`, the greatest at the other two
    """
    ends = []
    for want, other in ((DOWN, False), (UP, True)):
        v_hi, t_hi = (st < 0) != other, (sv > 0) != other
        u, u_closed = (v[2], v[3]) if v_hi else (v[0], v[1])
        r, r_closed = (t[2], t[3]) if t_hi else (t[0], t[1])
        ends.append(_log_corner(u, r, sv, st, want, u_closed and r_closed, as_float, outward))
    (lo, lo_closed), (hi, hi_closed) = ends
    if lo == hi:  # rounding to nearest squeezed the piece to one point: keep it, closed
        return lo, True, hi, True
    if outward or not as_float:
        return lo, lo_closed, hi, hi_closed

    return lo, lo_closed, hi, hi_closed


def _log_corner(u: Any, r: Any, sv: int, st: int, want: int, attained: bool, as_float: bool, outward: bool) -> Any:
    """
    `(log_r u, closed)` at a corner, the limit where the corner is an open end at 0, 1 or inf (an extreme
    corner never pairs 1 with 1, nor 0 or inf with 0 or inf), rounded as `functions._power_corner` rounds
    a power
    """
    direction = (want if outward else NEAREST) if as_float else want
    value: Value
    if u == 1:
        value = 0
    elif r == 1:  # ln r -> 0 from st's side
        value = sv * st * INF
    elif u == 0:
        value = -st * INF
    elif u == INF:
        value = st * INF
    elif r == 0 or r == INF:
        value = 0
    else:
        value = elementary.exact('log', Fraction(u), Fraction(r))
        if value is None:  # irrational
            return elementary.rounded('log', Fraction(u), direction, Fraction(r)), attained and direction == NEAREST
    if is_infinite(value) or not as_float:
        return value, attained
    rounded = round_rational(value, direction)
    return rounded, attained and (direction == NEAREST or rounded == value)
