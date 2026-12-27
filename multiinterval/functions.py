"""
elementary functions over cut tuples: sqrt, exp, log, trig, hyperbolic, their reciprocals and
inverses, roots, and the two-argument atan2, pow and hypot

`apply(name, a)` is the set `{f(x) : x in a}`, with ±inf as ordinary points where f has a limit there
(`exp(-inf)` = 0, `atan(inf)` = pi/2, `tanh(inf)` = 1). every endpoint is closed iff attained.

* **domain**: points where f has no value are dropped with one `DomainClippedWarning`: `sqrt` and the
  logs below 0, `log1p` below -1, `asin` `acos` `atanh` outside [-1, 1], `acoth` inside (-1, 1),
  `acosh` below 1, an even root below 0, and the six trigonometric functions at ±inf (no limit).
  the end of a domain is a point of it wherever f has a limit there, so `log([0, 1])` = `[-inf, 0]`,
  `sqrt([-1, 4])` = `[0, 2]` + warning, and `atanh([1])` = `[inf]`: the domain reaches 0 and 1 from
  one side only, so there is no second limit to disagree with
* **shape**: each function is monotone on each piece once split where its direction changes (cosh
  and sech at 0); a monotone continuous function maps a piece to the piece between its ends' images,
  each end closed iff the piece's end is. sin, cos, csc and sec also attain their extrema (±1) inside
  a piece, an exact ±1 from a float piece too (D32: attained, so no rounding touched it), as cosh, sech,
  cos and sec attain the exact 1 at a closed end 0, a float 0.0 too (D35 (c)), and tan,
  cot, csc and sec map a piece holding a pole to both sides of it with both infinities attained, as `1/x` does at a zero inside a piece. coth, csch and an odd negative root
  have a pole at 0 with a side each way, as do cot and csc: a piece ending at 0 takes the one-sided
  limit there (closed iff the piece holds 0, as `1/[0, 1]` = `[1, inf]`), and the point 0 alone has
  no value (`IndeterminateResultWarning`, as `1/[0]`)
* **values**: `multiinterval.elementary` computes each end, so a result is the same on every platform. an exact end
  (int, Fraction, ±inf) gives an exact result where the value is rational (`sqrt([9/4])` = `[3/2]`, `exp([0])` =
  `[1]`) and otherwise its tightest float enclosure, so an exact operand never loses the true value: `sqrt([2])` is
  the open one-ulp piece around the square root of 2, open because neither double is attained. a float end gives a
  float, rounded to nearest (a closed end stays closed, and an open one is closed where its double is in the image,
  D-175), or outward with `outward=True` (`OutwardMultiInterval`), where an end that rounding moved is open as well.
  to nearest, a piece with one float and one exact end holds f at each of its closed ends: where the float end's
  double passes the exact end's value, the piece reaches on to that value's enclosure (`reaching`, IV-85;
  `lower_end` for a piece of sin or cos with one extremum inside, IV-81). asin or acos of a piece that reaches past
  ±1 can still miss it by one double (D-32)
* **gaps**: each piece is rounded by itself, so to nearest two pieces whose images overlap by less than an ulp can
  leave out the double between them. that gap is filled where the pieces overlap in |x| (cosh, sech, cos, sec:
  `_settle_even`, IV-75, IV-72). it stays between pieces a periodic function maps onto each other by its period or its
  other symmetries, which turns on pi. every other function is one-to-one, so its gaps are the operand's

>>> from multiinterval.fmt import format_cuts, parse
>>> format_cuts(apply('sqrt', parse('[1/4, 9]')))
'[1/2, 3]'
>>> format_cuts(apply('exp', parse('[-inf, 0)')))
'[0, 1)'
>>> format_cuts(apply('tan', parse('[1, 2]')))
'{ [-inf, -2.185039863261519) , (1.557407724654902, inf] }'
>>> format_cuts(apply('sin', parse('[0, 4]')))
'(-0.7568024953079283, 1]'
"""
import math
from bisect import bisect_right
from fractions import Fraction
from itertools import product
from numbers import Integral
from numbers import Real
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from multiinterval import elementary
from multiinterval import fmt
from multiinterval import kernel
from multiinterval import ops
from multiinterval import periodic
from multiinterval.applicator import certain
from multiinterval.applicator import named_by
from multiinterval.applicator import note_overflow
from multiinterval.applicator import silenced
from multiinterval.applicator import split_pieces
from multiinterval.applicator import warn
from multiinterval.cuts import Value
from multiinterval.cuts import is_numpy_time
from multiinterval.cuts import normalize_value
from multiinterval.cuts import shown
from multiinterval.errors import DomainClippedWarning
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.errors import PowerLimitWarning
from multiinterval.kernel import Cuts
from multiinterval.kernel import Pair
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import Told
from multiinterval.rounding import close_inward
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import has_finite_float
from multiinterval.rounding import is_float
from multiinterval.rounding import is_infinite
from multiinterval.rounding import round_rational
from multiinterval.rounding import round_value
from multiinterval.rounding import told_past

INF = math.inf

Piece = Tuple[Value, bool, Value, bool]

_ALL = kernel.REALS
_FINITE = kernel.normalize([kernel.piece(-INF, INF, False, False)])
_NON_NEGATIVE = kernel.normalize([kernel.piece(0, INF)])
_UNIT = kernel.normalize([kernel.piece(-1, 1)])
_FROM_ONE = kernel.normalize([kernel.piece(1, INF)])
_FROM_MINUS_ONE = kernel.normalize([kernel.piece(-1, INF)])
_OUTSIDE_UNIT = kernel.normalize([kernel.piece(-INF, -1), kernel.piece(1, INF)])

# name -> (domain, where it is decreasing: 'never', 'always', 'below 0' or 'above 0')
MONOTONE = {
    'sqrt': (_NON_NEGATIVE, 'never'),
    'exp': (_ALL, 'never'),
    'exp2': (_ALL, 'never'),
    'exp10': (_ALL, 'never'),
    'log': (_NON_NEGATIVE, 'never'),
    'log2': (_NON_NEGATIVE, 'never'),
    'log10': (_NON_NEGATIVE, 'never'),
    'asin': (_UNIT, 'never'),
    'acos': (_UNIT, 'always'),
    'atan': (_ALL, 'never'),
    'sinh': (_ALL, 'never'),
    'cosh': (_ALL, 'below 0'),
    'tanh': (_ALL, 'never'),
    'asinh': (_ALL, 'never'),
    'acosh': (_FROM_ONE, 'never'),
    'atanh': (_UNIT, 'never'),
    'expm1': (_ALL, 'never'),
    'log1p': (_FROM_MINUS_ONE, 'never'),
    'cbrt': (_ALL, 'never'),
    'acot': (_ALL, 'always'),
    'sech': (_ALL, 'above 0'),
    'acoth': (_OUTSIDE_UNIT, 'always'),
}
PERIODIC = ('sin', 'cos', 'tan')
# periodic with a pole in each period: name -> (the poles' offset, the extrema's, as multiples of pi)
RECIPROCAL_TRIG: Dict[str, Tuple[Fraction, Optional[Fraction]]] = {'cot': (Fraction(0), None), 'csc': (Fraction(0), Fraction(1, 2)), 'sec': (Fraction(1, 2), Fraction(0))}
# falling on each side of a pole at 0 with a side each way: -inf just below 0, +inf just above
POLE_AT_ZERO = ('coth', 'csch')
# f(-x) = f(x), so pieces of the operand on the two sides of 0 can overlap in f (in cos and sec, others can too)
EVEN = ('cosh', 'sech', 'cos', 'sec')
NAMES = tuple(MONOTONE) + PERIODIC + tuple(RECIPROCAL_TRIG) + POLE_AT_ZERO


def domain(name: str, base: Any = None) -> Cuts:
    """
    the points of the reals where f has a value or a one-sided limit (`base` is rootn's n)

    >>> from multiinterval.fmt import format_cuts
    >>> format_cuts(domain('acoth')), format_cuts(domain('rootn', -2))
    ('{ [-inf, -1] , [1, inf] }', '[0, inf]')
    """
    if name == 'rootn':
        return _ALL if _check_degree(base) % 2 else _NON_NEGATIVE
    if name not in NAMES:
        raise ValueError(f'unknown function {name!r}')
    if name in PERIODIC or name in RECIPROCAL_TRIG:
        return _FINITE
    if name in POLE_AT_ZERO:
        return _ALL
    return MONOTONE[name][0]


# the functions without a pole, whose ±inf from a finite operand is an overflow
_OVERFLOWING = frozenset({'exp', 'exp2', 'exp10', 'expm1', 'sinh', 'cosh'})


def apply(name: str, a: Cuts, outward: bool = False, base: Any = None) -> Cuts:
    """
    `{f(x) : x in a}` for f named by `name`, one of `NAMES` or `rootn`; `base` is the logarithm's (a
    real > 0 other than 1), and for `rootn` its degree n (an int other than 0), `rootn(x, n)` being
    the real n-th root of x (of `1/x` for n < 0), which needs x >= 0 for an even n

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(apply('log', parse('[1/8, 4]'), base=2))
    '[-3, 2]'
    >>> format_cuts(apply('rootn', parse('[-8, 27]'), base=3))
    '[-2, 3]'
    >>> format_cuts(apply('coth', parse('[-1, 1]')))
    '{ [-inf, -1.3130352854993312) , (1.3130352854993312, inf] }'
    """
    if name not in NAMES and name != 'rootn':
        raise ValueError(f'unknown function {name!r}')
    if name == 'rootn':
        base = _check_degree(base)
    elif base is not None:
        if name != 'log':
            raise TypeError(f'{name}() takes no base')
        base = _check_base(base)
    if not a:
        warn(EmptySetPropagationWarning, 'the operand is empty, so the result is empty', op=name)
        return kernel.EMPTY
    where = domain(name, base)
    inside = kernel.restrict(a, where)  # an end the operand has keeps its type; a clip point is exact (D32)
    if inside != a:
        warn(DomainClippedWarning, f'points outside its domain {fmt.format_cuts(where)} were dropped', op=name)
    fn = _Function(name, outward, base)
    out: List[Piece] = []
    pieces: Sequence[Piece] = list(kernel.pieces(inside))
    held = None
    sources, images = pieces, []  # the operand's pieces, and the pieces each is mapped to
    if periodic.EARLY_EXIT and (name in PERIODIC or name == 'cot') and len(pieces) > 1:
        out, held, per_piece = _periodic_early_exit(fn, list(pieces))
        sources, images, pieces = sorted(pieces, key=periodic.cost_key), per_piece, ()
    for p in pieces:
        if name in PERIODIC:
            images.append(fn.periodic(p))
        elif name in RECIPROCAL_TRIG:
            images.append(fn.reciprocal_trig(p))
        elif fn.where == 'pole':
            images.append(fn.pole_at_zero(p))
        else:
            images.append(fn.monotone(p))
        out.extend(images[-1])
    if fn.poles_hit:
        warn(IndeterminateResultWarning, '[0] has no value (a pole with a side each way), so that part '
                                         'contributes nothing', op=name)
    if fn.too_long:
        warn(PowerLimitWarning, f'the power of an exact operand is longer than {elementary.EXACT_RESULT_LIMIT} '
                                f'bits, so its tightest float enclosure was returned', op=name)
    result = kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in out)
    if held:
        periodic.emit_held(held, per_piece)
    if name in _OVERFLOWING:
        note_overflow(False, (a,), result)
    if name in EVEN and not outward and len(result) > 2 and has_finite_float(a) and ops.touching(result):
        return _settle_even(a, sources, images, result)
    return result


def _settle_even(a: Cuts, sources: Sequence[Piece], images: Sequence[Sequence[Piece]], result: Cuts) -> Cuts:
    """
    the nearest result of an even function with a float among the operand's ends, without the false gaps between
    pieces that overlap in |x| (`ops.settle_even`, IV-75): `{(-1.1, 0], (Fraction(1.1) - 10**-20, 9)}.cosh()` left out a sliver just
    above cosh 1.1. a piece holding a pole of sec has an image in two parts, so |x| does not tell which of them
    meets another piece's, and it is left out
    """
    split, boxes = [], []
    for source, image in zip(sources, images):
        cuts = kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in image)
        if len(cuts) == 2:
            for half in split_pieces([source], (0,)):
                split.append(half)
                boxes.append((cuts[0], cuts[1]))
    return ops.settle_even(ops.ABS, (a,), [split], [], boxes, result)


def _check_base(base: Any) -> Value:
    """any real but bool, as the python number `normalize_value` makes it (so a numpy float never
    reaches the functions with numpy's own arithmetic)"""
    if isinstance(base, bool) or not isinstance(base, Real):
        raise TypeError(f'the base must be a real number, got {type(base).__name__}')
    try:
        value = normalize_value(base)
    except ValueError:  # nan
        value = None
    if value is None or not (0 < value < INF) or value == 1:
        raise ValueError(f'a logarithm needs a finite base > 0 other than 1, got {shown(base)}')
    return value


def _check_degree(n: Any) -> int:
    """any `Integral` but bool, as an int (numpy's ints included, as `ops.power` takes them)"""
    if isinstance(n, bool) or not isinstance(n, Integral) or is_numpy_time(n):  # a timedelta64 is numpy's Integral
        raise TypeError(f'the degree of a root must be an int, got {type(n).__name__}')
    n = int(n)
    if n == 0:
        raise ValueError('rootn(x, 0) has no value: the degree must be an int other than 0')
    return n


class _Function:
    def __init__(self, name: str, outward: bool, base: Any, float_operands: Optional[bool] = None) -> None:
        """`float_operands` forces the float rules on every end (hypot: exact ends of float operands)"""
        self.name = name
        self.outward = outward
        self.base = base
        self.float_operands = float_operands
        self.poles_hit = False  # a piece that is the point 0 of a pole with a side each way
        self.where: Optional[str]
        self.too_long = False  # exp2/exp10 of an exact int past elementary.EXACT_RESULT_LIMIT
        self.told: Dict[Any, List[Told]] = {}  # by a float x, what `end`'s rounding of f(x) to nearest told
        if name == 'rootn':
            self.where = 'never' if base > 0 else 'always' if base % 2 == 0 else 'pole'
        elif name in POLE_AT_ZERO:
            self.where = 'pole'
        else:
            self.where = MONOTONE[name][1] if name in MONOTONE else None

    # ONE END

    def end(self, x: Any, closed: bool, want: int) -> Tuple[Value, bool]:
        """
        a result end from a piece's end x, as `(f(x), closed)`: `want` is DOWN for a result's low end
        and UP for its high end. an exact x gives the exact value, or the enclosure's end when the value
        is irrational, or (exp2, exp10) rational past `elementary.EXACT_RESULT_LIMIT`; a float x gives a
        float, to nearest or (outward) in the `want` direction. an end that a directed rounding moved is
        open, since nothing attains it
        """
        if closed and x == 0 and self.name in EVEN:  # the extremum, reached: the exact 1, from a float 0.0 too (D35 (c))
            return 1, True
        as_float = is_float(x) if self.float_operands is None else self.float_operands and not is_infinite(x)
        direction = (want if self.outward else NEAREST) if as_float else want
        exact_x = Fraction(x) if as_float else x
        limit = elementary.EXACT_POWER_LIMIT if as_float else elementary.EXACT_RESULT_LIMIT
        value = elementary.exact(self.name, exact_x, self.base, limit)
        if value is None:  # irrational, or a power too long to build
            if not as_float and self.name in elementary.EXP_BASES and not is_infinite(x) \
                    and Fraction(x).denominator == 1:
                self.too_long = True
            if direction == NEAREST and not closed:  # an open end is asked about again (D-175), so keep what it tells
                told = self.told[x] = []
                return elementary.rounded(self.name, exact_x, direction, self.base, told=told), False
            return elementary.rounded(self.name, exact_x, direction, self.base), closed and direction == NEAREST
        if is_infinite(value) or not as_float:
            return value, closed
        rounded = round_rational(value, direction)
        return rounded, closed and (direction == NEAREST or rounded == value)

    # AN OPEN END WHOSE DOUBLE IS IN THE IMAGE (D-175)

    def past(self, x: Any, d: float, want: int) -> bool:
        """whether f(x) is below d (`want` DOWN) or above it (UP), exactly; False where that is not known"""
        answer = told_past(self.told.get(x, ()), d, want)
        if answer is not None:
            return answer
        exact_x = Fraction(x) if is_float(x) else x
        value = elementary.exact(self.name, exact_x, self.base, elementary.EXACT_POWER_LIMIT)
        if value is None:  # irrational, so no double: it is below d iff it rounded down is
            value = certain(elementary.rounded, self.name, exact_x, want, self.base)
            if value is None:
                return False
        return value < d if want == DOWN else value > d

    def held(self, piece: Piece, xs: Sequence[Any], known: Sequence[Value] = ()) -> Piece:
        """
        a monotone segment's piece, an open end closed where its double is in the segment's image, which lies between
        f at the ends `xs` and the values `known` (a limit, an extremum). only a segment with an end rounded to nearest
        """
        if all(self._rounds_directed(x) for x in xs):
            return piece

        def beyond(want: int, ends: Sequence[Any]) -> Callable[[float], bool]:
            return lambda d: (any(v < d if want == DOWN else v > d for v in known)
                              or any(self.past(x, d, want) for x in ends))
        return close_inward(piece, beyond(DOWN, xs), beyond(UP, xs[::-1]))  # xs: the likelier low end first

    def point(self, x: Any) -> Piece:
        lo, lo_closed = self.end(x, True, DOWN)
        hi, hi_closed = self.end(x, True, UP)
        return _settled(lo, lo_closed, hi, hi_closed)

    def between(self, low_end: Tuple[Any, bool], high_end: Tuple[Any, bool]) -> Piece:
        """the piece from f at one `(x, closed)` end to f at another"""
        low, high = self.end(*low_end, DOWN), self.end(*high_end, UP)
        if self._rounds_directed(low_end[0]) == self._rounds_directed(high_end[0]):
            piece = _settled(*low, *high)
        else:
            piece = reaching(self.end, low_end, high_end, low, high)
        return self.held(piece, (low_end[0], high_end[0]))

    # MONOTONE FUNCTIONS

    def increasing(self, p: Piece) -> bool:
        if self.where == 'below 0':
            return p[0] >= 0
        if self.where == 'above 0':
            return p[2] <= 0
        increasing = self.where == 'never'
        if self.name == 'log' and self.base is not None and self.base < 1:
            increasing = not increasing
        return increasing

    def monotone(self, p: Piece) -> List[Piece]:
        split = (0,) if self.where in ('below 0', 'above 0') else ()
        return [self.monotone_piece(q) for q in split_pieces([p], split)]

    # A POLE AT 0 WITH A SIDE EACH WAY (coth, csch, an odd negative root: falling on each side)

    def pole_at_zero(self, p: Piece) -> List[Piece]:
        lo, lo_closed, hi, hi_closed = p
        if lo == hi == 0:
            self.poles_hit = True
            return []
        if lo >= 0 or hi <= 0:
            if lo == 0 or hi == 0:  # a piece ending at the pole: the one limit on its side
                if lo == 0:
                    below, below_closed = self.end(hi, hi_closed, DOWN)
                    return [self.held(_settled(below, below_closed, INF, lo_closed), (hi,), (INF,))]
                above, above_closed = self.end(lo, lo_closed, UP)
                return [self.held(_settled(-INF, hi_closed, above, above_closed), (lo,), (-INF,))]
            return [self.monotone_piece(p)]
        # the pole inside: both infinities attained, as at a zero inside a divisor
        above, above_closed = self.end(lo, lo_closed, UP)
        below, below_closed = self.end(hi, hi_closed, DOWN)
        return [self.held(_settled(-INF, True, above, above_closed), (lo,), (-INF,)),
                self.held(_settled(below, below_closed, INF, True), (hi,), (INF,))]

    def monotone_piece(self, p: Piece) -> Piece:
        lo, lo_closed, hi, hi_closed = p
        if lo == hi:
            return self.point(lo)
        ends = (lo, lo_closed), (hi, hi_closed)
        return self.between(*(ends if self.increasing(p) else ends[::-1]))

    # SIN, COS, TAN

    def periodic(self, p: Piece) -> List[Piece]:
        lo, lo_closed, hi, hi_closed = p
        if lo == hi:
            return [self.point(lo)]
        unbounded = is_infinite(lo) or is_infinite(hi)
        if self.name == 'tan':
            return self.tan(p, unbounded)
        one = 1  # an extremum inside the piece: attained, at an irrational point, so exactly ±1 (D32)
        if unbounded:
            return [(-one, True, one, True)]
        # the extrema: sin at pi/2 + k pi, cos at k pi; a maximum for even k
        first, last = self.critical_inside(lo, hi)
        if last - first >= 1:
            return [(-one, True, one, True)]
        ends = [(lo, lo_closed), (hi, hi_closed)]
        if first > last:  # monotone: after a maximum it falls
            rising = (first - 1) % 2 == 1
            return [self.between(*(ends if rising else ends[::-1]))]
        # one extremum inside: it is one end of the result, the lower of the piece's ends the other
        if first % 2 == 0:
            lo, lo_closed = self.lower_end(ends, DOWN)
            return [self.held(_settled(lo, lo_closed, one, True), (p[0], p[2]), (one,))]
        hi, hi_closed = self.lower_end(ends, UP)
        return [self.held(_settled(-one, True, hi, hi_closed), (p[0], p[2]), (-one,))]

    def lower_end(self, ends: Any, want: int = DOWN) -> Any:
        """
        the result end `(f(x), closed)` of a piece with one extremum inside: the lower of f at the piece's two ends,
        rounded DOWN (`want` DOWN), or the higher, rounded UP (`want` UP); the ends are ordered by their rounded values

        why that is exact for two ends that round by one rule: rounding is monotone, so `round(f(a)) < round(f(b))` in one
        direction implies `f(a) < f(b)`, and the rounding of the lesser of two values is the lesser of their roundings.
        so the order of the two values is read from the two doubles `end` already returns, and no value is compared
        (`elementary.compare` ran two enclosures until they separated, which for two values a few 2^-K apart is K
        bits; cos over [-1/3, 1/3 + 2^-64000] timed out). where one end is rounded to nearest (a float end of a
        non-outward class) and the other in the `want` direction, the doubles do not order the values, and they need
        no order: the outer of the two results is the end, so that the piece holds the value at each closed end, as
        the other functions do (`reaching`, D-155, D-158, IV-81). so `[-1.0, 1 - 10**-30]` starts below cos -1.0's
        double, at the enclosure of the exact end's cos

        when the doubles are equal:

        * the flags differ: the closed end's. rounded to nearest, its value is r, so r is in the result; rounded in the
          `want` direction and still closed, its value is r exactly, the other's r or beyond it (IV-93, D-162)
        * else one end's value is exact (an int or Fraction, `exact` gave it, e.g. sin 0): the exact end, or the type
          would turn on which end comes first (IV-79). (a closed float 0.0 of cos is the exact 1 as well, beside a
          float end rounded to nearest: only UP is asked there, and 1 is the maximum, so it is the end)
        * else the two ends give the same result and either is returned

        cos is even, so over [-x, x] the two ends share one value, the only way two points do: it is closed if either end
        is there (the union of the two halves' images, as cosh, sech and an even power give it, IV-79)
        """
        (a, a_closed), (b, b_closed) = ends
        if self.name == 'cos' and a == -b and self._rounds_directed(a) == self._rounds_directed(b):
            return self.end(a, a_closed or b_closed, want)
        end_a, end_b = self.end(a, a_closed, want), self.end(b, b_closed, want)
        (va, ca), (vb, cb) = end_a, end_b
        if va != vb:
            return end_a if (va < vb) == (want == DOWN) else end_b
        if ca != cb:
            return end_a if ca else end_b
        if is_float(va) != is_float(vb):  # one end exact, the other rounded onto it
            return end_b if is_float(va) else end_a
        return end_b

    def _rounds_directed(self, x: Any) -> bool:
        """whether `end` rounds x's value in the `want` direction (an exact x, or a float x of an outward class), not to nearest"""
        as_float = is_float(x) if self.float_operands is None else self.float_operands and not is_infinite(x)
        return not as_float or self.outward

    def critical_inside(self, lo: Any, hi: Any) -> Tuple[int, int]:
        """the k with the critical point strictly inside (lo, hi), as a range `first..last`"""
        offset = Fraction(0) if self.name == 'cos' else Fraction(1, 2)  # cos: k pi, sin and tan: pi/2 + k pi
        return _inside_k(lo, hi, offset)

    def tan(self, p: Piece, unbounded: bool) -> List[Piece]:
        lo, lo_closed, hi, hi_closed = p
        if unbounded:
            return [(-INF, True, INF, True)]
        first, last = self.critical_inside(lo, hi)
        if last - first >= 1:  # a whole branch between two poles
            return [(-INF, True, INF, True)]
        if first > last:
            return [self.between((lo, lo_closed), (hi, hi_closed))]
        # one pole: both infinities attained there, as at a zero inside a divisor
        below, below_closed = self.end(hi, hi_closed, UP)
        above, above_closed = self.end(lo, lo_closed, DOWN)
        return [self.held((-INF, True, below, below_closed), (hi,), (-INF,)),
                self.held((above, above_closed, INF, True), (lo,), (INF,))]

    # COT, CSC, SEC

    def reciprocal_trig(self, p: Piece) -> List[Piece]:
        """
        the piece cut at its poles and extrema into monotone segments, each mapped between the values
        at its ends: a piece's end gives f there (the one-sided limit at the pole 0 of cot and csc,
        closed iff the end is), a pole inside the piece its two infinities and an extremum its ±1,
        both attained. three poles inside hold a whole period, so the whole range
        """
        lo, lo_closed, hi, hi_closed = p
        pole_offset, extremum_offset = RECIPROCAL_TRIG[self.name]
        pole_at_zero = pole_offset == 0
        if lo == hi:
            if lo == 0 and pole_at_zero:
                self.poles_hit = True
                return []
            return [self.point(lo)]
        one = 1  # as in `periodic`: an extremum is used only where it is inside the piece, so exact (D32)
        whole: List[Piece] = [(-INF, True, INF, True)] if self.name == 'cot' else [(-INF, True, -one, True), (one, True, INF, True)]
        if is_infinite(lo) or is_infinite(hi):
            return whole
        first, last = _inside_k(lo, hi, pole_offset)
        if last - first >= 2:
            return whole
        # the breaks inside the piece in order, each as (where, its value from the left, from the right)
        breaks = [(k + pole_offset, -self.after_pole(k), self.after_pole(k)) for k in range(first, last + 1)]
        if extremum_offset is not None:
            e_first, e_last = _inside_k(lo, hi, extremum_offset)
            breaks += [(k + extremum_offset, one if k % 2 == 0 else -one, one if k % 2 == 0 else -one)
                       for k in range(e_first, e_last + 1)]
        breaks.sort(key=lambda b: b[0])
        # a piece's end: None means f at it, to be rounded; the pole 0 gives its one-sided limit
        start = (INF, lo_closed) if lo == 0 and pole_at_zero else None
        stop = (-INF, hi_closed) if hi == 0 and pole_at_zero else None
        lefts = [start] + [(b[2], True) for b in breaks]  # the value at each segment's left end
        rights = [(b[1], True) for b in breaks] + [stop]
        out = []
        for i, (left, right) in enumerate(zip(lefts, rights)):
            left_x = (lo, lo_closed) if i == 0 else None
            right_x = (hi, hi_closed) if i == len(breaks) else None
            sides = [(left, left_x), (right, right_x)]
            out.append(self.held(self.segment(left, left_x, right, right_x),
                                 [x[0] for value, x in sides if value is None and x is not None],
                                 [value[0] for value, _ in sides if value is not None]))
        return out

    def after_pole(self, k: int) -> float:
        """f's limit just after its k-th pole, ±inf (cot and csc: at k pi; sec: at pi/2 + k pi)"""
        if self.name == 'cot':
            return INF
        after = 1 if (k % 2 == 0) == (self.name == 'csc') else -1
        return after * INF

    def segment(self, left: Any, left_x: Any, right: Any, right_x: Any) -> Piece:
        """
        one monotone segment: `left` and `right` are `(value, closed)` where known (a pole's limit, an
        extremum, the pole 0), else None, and then `left_x`/`right_x` is the piece's `(end, closed)`
        """
        if left is not None and right is not None:
            (v0, c0), (v1, c1) = sorted((left, right), key=lambda v: v[0])
            return _settled(v0, c0, v1, c1)
        if left is None and right is None:
            # order the two ends by their rounded values, as `lower_end` (rounding is monotone): by the DOWN values,
            # then by the UP values, then, flags alike on both, either order gives the same piece; compare last
            # `compare` is metered where the doubles are equal or neighbours, and when it runs out the outer doubles
            # are given, closed (D-116, `mixed_segment`)
            up_a: Optional[Tuple[Value, bool]]
            up_b: Optional[Tuple[Value, bool]]
            a: Tuple[Any, bool] = left_x
            b: Tuple[Any, bool] = right_x
            if self._rounds_directed(a[0]) != self._rounds_directed(b[0]):  # one end to nearest
                return self.mixed_segment(*((a, b) if is_float(a[0]) else (b, a)))
            down_a, down_b = self.end(*a, DOWN), self.end(*b, DOWN)
            up_a = up_b = None
            if down_a[0] != down_b[0]:
                a_low = down_a[0] < down_b[0]
            else:
                up_a, up_b = self.end(*a, UP), self.end(*b, UP)
                if up_a[0] != up_b[0]:
                    a_low = up_a[0] < up_b[0]
                elif down_a[1] == down_b[1] and up_a[1] == up_b[1]:
                    a_low = True
                else:
                    order = elementary.compare(self.name, a[0], b[0], self.name)  # equal doubles: neighbours
                    if order == 0:
                        return _settled(down_a[0], True, up_a[0], True)
                    a_low = order < 0
            if a_low:
                return _settled(*down_a, *(up_b or self.end(*b, UP)))
            return _settled(*down_b, *(up_a or self.end(*a, UP)))
        known = left if right is None else right
        x_end: Tuple[Any, bool] = right_x if right is None else left_x
        v, v_closed = known
        # +inf, and -1 (the top of a negative branch), sit above the rest of their segment
        if v == INF or v == -1:
            lo, lo_closed = self.end(*x_end, DOWN)
            return _settled(lo, lo_closed, v, v_closed)
        hi, hi_closed = self.end(*x_end, UP)
        return _settled(v, v_closed, hi, hi_closed)

    def mixed_segment(self, x: Tuple[Any, bool], q: Tuple[Any, bool]) -> Piece:
        """
        the monotone segment between a float end x, its value rounded to nearest (r), and an exact end q

        r and a double on one side of f(q) order the two values where they differ: with U >= f(q) and U < r, f(x) is
        above the midpoint of r and the double before it, which is at or above U; so too with D <= f(q) and D > r. (D
        and U are doubles, or both the exact 1 of sec 0.)
        `compare` is asked only for the rest, r between D and U: monotonicity holds only between roundings in one
        direction, so there the doubles say nothing. where they are equal or neighbours the values may be within 2^-K of
        each other for any K, so `compare` is metered (D-116): when its budget runs out it warns
        (`PrecisionLimitWarning`) and the outer doubles are given, closed, at most one ulp past the right ends
        """
        near, below = self.end(*x, DOWN), self.end(*q, DOWN)
        r, down = near[0], below[0]
        if r > math.nextafter(down, INF, steps=2):  # U is at most that double (`reaching`)
            return _settled(*below, *near)
        above = self.end(*q, UP)
        up = above[0]
        if down > r:
            return _settled(*near, *above)
        if up < r:
            return _settled(*below, *near)
        metered = _neighbours(r, down) and _neighbours(r, up)
        order = elementary.compare(self.name, x[0], q[0], self.name if metered else None)
        if order == 0:
            return _settled(min(r, down), True, max(r, up), True)
        return reaching(self.end, x, q, near, above) if order < 0 else reaching(self.end, q, x, below, near)


# the sorted early exit (IV-47), shared with `x % m` (multiinterval/periodic.py, whose docstring is the contract): sin, cos,
# tan and cot on a set of several pieces. `periodic.EARLY_EXIT = False` is the reference path (every piece mapped)
#
# a width strictly above 2 pi, as an exact rational: 710/113 = 2 * 355/113, and 355/113 = 3.14159292035... is above pi
# = 3.14159265358... (by 2.7e-7; 355/113 is the classical convergent that overshoots pi, and 355/113 > 3.14159266 > pi
# is checked by `tests/test_periodic_early_exit.py::test_the_wide_bound_is_above_two_pi`). STRICTLY above: an open piece
# of width exactly 2 pi can miss an extremum (the ends sit on two maxima), though no rational or float width equals 2 pi.
# an open piece wider than 2 pi holds two critical points, so one maximum and one minimum (sin, cos: the whole [-1, 1]),
# and two poles (tan: a whole branch between them, the line; cot: the segment between two poles is the line)
_WIDE = Fraction(710, 113)


def _periodic_early_exit(fn: '_Function', pieces: List[Piece]) -> Tuple[List[Piece], List[periodic.Held], List[List[Piece]]]:
    """`periodic.sorted_early_exit` over `fn.periodic` (sin, cos, tan) or `fn.reciprocal_trig` (cot)"""
    name = fn.name
    full = (-INF, True, INF, True) if name in ('tan', 'cot') else (-1, True, 1, True)

    def poles(pieces: Sequence[Piece]) -> None:  # an exact pole of cot is only 0 (tan has none in the rationals and floats): a skipped point [0] still sets it
        if name == 'cot' and any(lo == 0 == hi for lo, _, hi, _ in pieces):
            fn.poles_hit = True

    return periodic.sorted_early_exit(pieces, fn.periodic if name != 'cot' else fn.reciprocal_trig, full, _WIDE,
                                      exact_only=name in ('sin', 'cos'), prescan=poles)


def _neighbours(u: Any, v: Any) -> bool:
    """whether two end values are equal, or two neighbouring doubles (an exact int or Fraction counts as the double it equals)"""
    if u == v:
        return True
    try:
        fu, fv = float(u), float(v)
    except OverflowError:
        return False
    return fu == u and fv == v and math.nextafter(fu, fv) == fv


def _inside_k(lo: Any, hi: Any, offset: Fraction) -> Tuple[int, int]:
    """the k with `(k + offset) pi` strictly inside (lo, hi), as a range `first..last`"""
    k, _ = elementary.floor_over_pi(lo, offset)
    first = k + 1
    k, exact = elementary.floor_over_pi(hi, offset)
    last = k - 1 if exact else k
    return first, last


def _settled(lo: Any, lo_closed: bool, hi: Any, hi_closed: bool) -> Piece:
    """
    a piece rounding squeezed to one point keeps it, closed; one whose ends rounding crossed is the piece between
    the two values, each keeping its flag (both as in the applicator, whose ends are the least and greatest corner
    values). ends cross only to nearest, an exact end beside a float end rounded past it: `rootn((10 ** -30,
    1.0000000000000003e-30], 5)` is `[1e-06, 1/1000000)` (fuzz x10 on CI, 2026-10-03; a reversed piece raised)
    """
    if lo == hi:
        return lo, True, hi, True
    if lo > hi:
        return hi, hi_closed, lo, lo_closed
    return lo, lo_closed, hi, hi_closed


def reaching(end: Callable[[Any, bool, int], Tuple[Value, bool]], low_end: Tuple[Any, bool], high_end: Tuple[Any, bool],
             low: Tuple[Value, bool], high: Tuple[Value, bool]) -> Piece:
    """
    the piece from `low` to `high`, f at `low_end` rounded DOWN and at `high_end` rounded UP, one of the two ends a
    float (its value to nearest, r) and the other, q, exact: made to hold f at q alone, if q is closed (IV-85).
    `end(x, closed, direction)` is f at one end, `_Function.end` or a reverse op's (`reverse.branch_preimage`, IV-87).
    r can lie past f(q), and then the enclosure of an irrational f(q) sticks out on r's side: sqrt over
    `[49/5, 9.8]` was the one double r = 3.1304951684997055, just below sqrt(49/5)

    say q is the high end; the other case is its mirror. `high` is U, the double above f(q), and f at q alone is
    the open (D, U), so the piece starts at D where D < r. r <= U, as rounding is monotone; where r = U the end U is
    closed if the float end is, as r is f there. D is the double before U. where a rounding gave up
    (`PrecisionLimitWarning`), both are at most one double off, and f(q) is beside one double d only: D >= prev(d)
    and U <= next(d). so D is never below the second double before U, and with r at or below that one it need not be
    computed. this counts doubles, so it holds for subnormals and past the largest one (U = inf, D the largest) as
    it is

    a rational f(q) is exact, its own enclosure: the two ends hold it already, crossed or not (`_settled`)

    where f(q) rounds to nearest onto r as well, the piece holds r whatever the flags, as two float ends that round to
    one double do (IV-104, D-26)
    """
    piece = None
    if is_float(low_end[0]):
        float_value, exact_end, exact_value = low[0], high_end, high[0]
        if high_end[1] and not high[1] and low[0] > math.nextafter(high[0], -INF, steps=2):
            below, _ = end(*high_end, DOWN)
            if below < low[0]:
                piece = below, False, high[0], low[1] and low[0] == high[0]
    else:
        float_value, exact_end, exact_value = high[0], low_end, low[0]
        if low_end[1] and not low[1] and high[0] < math.nextafter(low[0], INF, steps=2):
            above, _ = end(*low_end, UP)
            if above > high[0]:
                piece = low[0], high[1] and low[0] == high[0], above, False
    lo, lo_closed, hi, hi_closed = piece or _settled(*low, *high)
    at_open_end = (lo == float_value and not lo_closed) or (hi == float_value and not hi_closed)
    # f(q) rounds onto r only from within one double of it, two where its rounding gave up
    near = at_open_end and math.nextafter(float_value, -INF, steps=2) <= exact_value \
        <= math.nextafter(float_value, INF, steps=2)
    if near and round_value(end(*exact_end, NEAREST)[0], NEAREST) == float_value:
        lo_closed, hi_closed = lo_closed or lo == float_value, hi_closed or hi == float_value
    return lo, lo_closed, hi, hi_closed


# ATAN2

def atan2(y: Cuts, x: Cuts, outward: bool = False) -> Cuts:
    """
    `{atan2(v, u) : v in y, u in x}`, the angle of the point (u, v), in [-pi, pi]

    pointwise, with ±inf as ordinary points where the angle has a limit: `atan2(0, u)` is 0 for u > 0
    and pi for u < 0 (there is no -0, so the negative u axis is at pi, and points just below it are
    near -pi), `atan2(v, 0)` is ±pi/2, `atan2(±inf, u)` is ±pi/2 for a finite u, `atan2(v, inf)` is 0
    and `atan2(v, -inf)` is pi for v >= 0 and -pi for v < 0 (python's values, and the limits).
    `atan2(0, 0)` and `atan2(±inf, ±inf)` have no value: a box that is one of those points gives
    nothing and one `IndeterminateResultWarning`, and a larger box takes the limits along its edges
    there, as the arithmetic does at `0 * inf`.

    both operands split into negative, zero and positive parts, so each box lies in one open quadrant
    or on one half-axis. there the angle is continuous and monotone in each coordinate, so its ends
    are two corners' values, each closed iff its corner is in the box, or it is reached along an edge
    at ±inf, where the angle is constant.

    to nearest, a pair of pieces with a finite float end rounds as float in every one of its boxes (IV-74): a
    part's own ends do not say it (`(0, inf)` beside [0], cut from `[-1.0, 1.0]`), and the open enclosure an
    exact box gives, beside boxes rounded to nearest, left a hole at pi/2. directed rounding is the same for
    float and exact, so outward keeps each box's own ends, which only decide whether a 0 is typed float there.
    two pairs can still leave out the one double their angles share: with a float among the operands that gap is
    filled where the exact result has none (`ops.fill_false_gaps`, IV-75, IV-72)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(atan2(parse('[0, 1]'), parse('[1]')))
    '[0, 0.7853981633974484)'
    """
    if not y or not x:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='atan2')
        return kernel.EMPTY
    out, indeterminate = [], []
    boxes = []  # the sign parts each piece of `out` comes from
    for box in product(kernel.pieces(y), kernel.pieces(x)):
        as_float = not outward and any(is_float(p[i]) for p in box for i in (0, 2))
        # a box warns only if no point of it has an angle: (0, 0) or (±inf, ±inf) itself
        found = False
        for py, px in product(_sign_parts(_cuts(box[0])), _sign_parts(_cuts(box[1]))):
            p = _angle_box(py, px, as_float, outward)
            if p is not None:
                found = True
                out.append(p)
                boxes.append((py, px))
        if not found:
            indeterminate.append(box)
    if indeterminate:
        shown = [fmt.format_piece(*kernel.piece(lo, hi, lo_closed, hi_closed))
                 for lo, lo_closed, hi, hi_closed in indeterminate[0]]
        warn(IndeterminateResultWarning, 'a part of the operands has no value at any point, so that part '
                                         'contributes nothing', op='atan2', operands=shown)
    pairs = [kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in out]
    result = kernel.normalize(pairs)
    if not outward and len(result) > 2 and (has_finite_float(y) or has_finite_float(x)) and ops.touching(result):
        starts = result[::2]
        return ops.fill_false_gaps(result, [bisect_right(starts, start) - 1 for start, _ in pairs],
                                   [_ordered_angles(py, px) for py, px in boxes])
    return result


def _ordered_angles(py: Piece, px: Piece) -> Pair:
    """
    the exact angles of one box that has some, each `atan(q) + m pi/2` given as the rational `m + q / (1 + |q|)`,
    which rises with it: atan q and q / (1 + |q|) both rise with q and share the sign, the first within pi/2 and
    the second within 1
    """
    ends = _angle_ends(py, px)
    assert ends is not None
    (low, low_attained), (high, high_attained) = ends
    lo, hi = (m + Fraction(q) / (1 + abs(q)) for q, m in (low, high))
    return kernel.piece(lo, hi, low_attained, high_attained)


_NEGATIVE = kernel.normalize([kernel.piece(-INF, 0, True, False)])
_ZERO = kernel.normalize([kernel.piece(0, 0)])
_POSITIVE = kernel.normalize([kernel.piece(0, INF, False, True)])


def _cuts(p: Piece) -> Cuts:
    return kernel.normalize([kernel.piece(p[0], p[2], p[1], p[3])])


def _sign_parts(cuts: Cuts) -> List[Piece]:
    """each piece cut into its negative part, [0] and its positive part (the parts open at 0)"""
    return [q for part in (_NEGATIVE, _ZERO, _POSITIVE) for q in kernel.pieces(kernel.restrict(cuts, part))]


def _side(p: Piece) -> int:
    return 0 if p[0] == p[2] == 0 else 1 if p[0] >= 0 else -1


def _angle(v: Any, u: Any, sv: int, su: int) -> Any:
    """
    the angle at (u, v) as `(q, m)`, meaning atan(q) + m pi/2, where a 0 end of a positive or negative
    part is the limit from inside the part's quadrant; None at (±inf, ±inf) and (0, 0)
    """
    if sv == 0:
        return None if su == 0 else (0, 0) if su > 0 else (0, 2)
    if su == 0:
        return 0, sv
    if is_infinite(v):
        return None if is_infinite(u) else (0, sv)
    if u == INF:
        return 0, 0
    if u == -INF:
        return 0, 2 * sv
    if v == 0:
        return (0, 0) if su > 0 else (0, 2 * sv)
    if u == 0:
        return 0, sv
    return Fraction(v) / Fraction(u), 0 if su > 0 else 2 * sv


# the corners holding the least and the greatest angle of an open quadrant, as (y end, x end) with
# 0 for a piece's low end and 1 for its high end. the angle rises with y where x > 0 and falls where
# x < 0, and rises with x where y < 0 and falls where y > 0
_EXTREMES = {
    (1, 1): ((0, 1), (1, 0)),
    (1, -1): ((1, 1), (0, 0)),
    (-1, -1): ((1, 0), (0, 1)),
    (-1, 1): ((0, 0), (1, 1)),
}


def _stand_in(p: Piece) -> Any:
    """a finite point strictly inside a non-degenerate piece of one sign"""
    lo, _, hi, _ = p
    if is_infinite(lo) and is_infinite(hi):
        return 1
    if is_infinite(lo):
        return hi - 1 if hi <= 0 else Fraction(hi) / 2
    if is_infinite(hi):
        return lo + 1 if lo >= 0 else Fraction(lo) / 2
    return (Fraction(lo) + Fraction(hi)) / 2


def _has_finite(p: Piece) -> bool:
    return not (p[0] == p[2] and is_infinite(p[0]))


def _angle_value(a: Any) -> float:
    """an angle's approximate value, only to order two candidates"""
    q, m = a
    return math.atan(float(q)) + m * math.pi / 2


def _angle_box(py: Piece, px: Piece, as_float: bool, outward: bool) -> Any:
    """the angles of one box (one quadrant or half-axis) as a piece, as float if `as_float` (the pieces the box
    was cut from have a float end) or an end of its own is one; None if no point has one"""
    as_float = as_float or any(is_float(v) for v in (py[0], py[2], px[0], px[2]))
    ends = _angle_ends(py, px)
    if ends is None:
        return None
    (low, low_attained), (high, high_attained) = ends
    low_told: List[Told] = []
    high_told: List[Told] = []
    lo, lo_moved = _rounded_angle(low, DOWN, as_float, outward, None if low_attained else low_told)
    hi, hi_moved = _rounded_angle(high, UP, as_float, outward, None if high_attained else high_told)
    piece = _settled(lo, low_attained and not lo_moved, hi, high_attained and not hi_moved)
    if outward or not as_float:
        return piece
    return close_inward(piece, lambda d: _angle_past(low, d, DOWN, low_told),
                        lambda d: _angle_past(high, d, UP, high_told))  # D-175


def _angle_ends(py: Piece, px: Piece) -> Any:
    """the least and the greatest angle of one box, each as `(_angle, attained)`; None if no point has one"""
    sv, su = _side(py), _side(px)
    if sv == 0 or su == 0:  # on an axis: the same angle at every point
        a = _angle(0 if sv == 0 else py[0], 0 if su == 0 else px[0], sv, su)
        return None if a is None else [(a, True), (a, True)]
    ends = []
    for index, (y_end, x_end) in enumerate(_EXTREMES[sv, su]):
        yv, y_closed = (py[0], py[1]) if y_end == 0 else (py[2], py[3])
        xv, x_closed = (px[0], px[1]) if x_end == 0 else (px[2], px[3])
        a = _angle(yv, xv, sv, su)
        if a is not None:
            # along an edge at ±inf the angle is constant, so a closed infinite end attains it too
            attained = (y_closed and x_closed) or (is_infinite(yv) and y_closed and _has_finite(px)) or \
                (is_infinite(xv) and x_closed and _has_finite(py))
        else:  # (±inf, ±inf): the limits along the edges leaving it, each constant along its edge
            limits = []
            if py[0] != py[2]:
                limits.append((_angle(_stand_in(py), xv, sv, su), x_closed))
            if px[0] != px[2]:
                limits.append((_angle(yv, _stand_in(px), sv, su), y_closed))
            if not limits:
                return None
            pick = min if index == 0 else max
            a, attained = pick(limits, key=lambda item: _angle_value(item[0]))
        ends.append((a, attained))
    return ends


def _rounded_angle(a: Any, want: int, as_float: bool, outward: bool,
                   told: Optional[List[Told]]) -> Tuple[Value, bool]:
    """`(value, moved)`: the angle 0 is exact (0.0 when float); any other is rounded, to nearest into `told`"""
    q, m = a
    if q == 0 and m == 0:
        return (0.0 if as_float else 0), False
    direction = (want if outward else NEAREST) if as_float else want
    if direction != NEAREST:
        return elementary.rounded_angle(q, m, direction), True
    return elementary.rounded_angle(q, m, direction, told=told), False


def _angle_past(a: Any, d: float, want: int, told: List[Told]) -> bool:
    """whether the angle `(q, m)` is below the double d (`want` DOWN) or above it (UP); False where not known"""
    answer = told_past(told, d, want)
    if answer is not None:
        return answer
    q, m = a
    value = 0 if q == 0 and m == 0 else certain(elementary.rounded_angle, q, m, want)  # irrational but the angle 0
    if value is None:
        return False
    return value < d if want == DOWN else value > d


# POW (ieee 1788's: the real power, defined for x > 0, and for x = 0 where y > 0)

_ZERO_BASE = kernel.normalize([kernel.piece(0, 0)])
_BELOW_ONE = kernel.normalize([kernel.piece(0, 1, False, False)])
_ONE = kernel.normalize([kernel.piece(1, 1)])
_ABOVE_ONE = kernel.normalize([kernel.piece(1, INF, False, True)])
_BASE_PARTS = ((0, _ZERO_BASE), (-1, _BELOW_ONE), (None, _ONE), (1, _ABOVE_ONE))  # by the side of 1
_EXPONENT_PARTS = ((-1, _NEGATIVE), (0, _ZERO), (1, _POSITIVE))  # by sign

# the corners holding the least and the greatest power in a box, by (the base's side of 1, the
# exponent's sign), as (x end, y end) with 0 for a piece's low end and 1 for its high end: x ** y
# rises with x where y > 0 and falls where y < 0, and rises with y where x > 1 and falls where x < 1
_POW_EXTREMES = {
    (1, 1): ((0, 0), (1, 1)),
    (1, -1): ((1, 0), (0, 1)),
    (-1, 1): ((0, 1), (1, 0)),
    (-1, -1): ((1, 1), (0, 0)),
}
_OUTSIDE = object()  # a box outside pow's domain
_TOO_LONG = object()  # a rational power longer than its limit


def pow_(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    """
    `{x ** y : x in a, y in b}`, ieee 1788's pow: defined for x > 0, and for x = 0 where y > 0
    (`0 ** y` = 0). the pairs outside that are dropped with one `DomainClippedWarning` (a negative
    base, or `0 ** y` for y <= 0). ±inf are points where the power has a limit: `inf ** y` is inf for
    y > 0 and 0 for y < 0, `x ** inf` is 0 for x < 1 and inf for x > 1 (the reverse at -inf);
    `1 ** ±inf` and `inf ** 0` have none, so a box that is one of those points gives nothing and one
    `IndeterminateResultWarning`, as `atan2` does at its own.

    the base splits at 0 and 1 and the exponent at 0, so x lies in [0], (0, 1), [1] or (1, inf] and y
    has one sign or is 0. the power is 0 at x = 0 and 1 at x = 1 or y = 0; in the other boxes it is
    monotone in each coordinate, so its ends are two corners' values (the limit where the corner is
    not in the box), each closed iff the corner is in the box or on a closed infinite edge, along
    which the power is constant. exact operands give an exact end where it is rational
    (`[4] ** [1/2]` = `[2]`) and the tightest float enclosure where not; float operands round once,
    to nearest, or outward with `outward=True`

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(pow_(parse('[1/4, 4]'), parse('[1/2]')))
    '[1/2, 2]'
    >>> format_cuts(pow_(parse('[0, 2]'), parse('[1/2, 1]')))
    '[0, 2]'
    >>> format_cuts(pow_(parse('[2]'), parse('[1/2]')))
    '(1.414213562373095, 1.4142135623730951)'
    """
    if not a or not b:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='**')
        return kernel.EMPTY
    inside = kernel.restrict(a, _NON_NEGATIVE)
    clipped = inside != a
    as_float = has_finite_float(a) or has_finite_float(b)
    out: List[Piece] = []
    indeterminate: List[Any] = []
    too_long: List[Any] = []
    parts: List[Any] = []  # the split box each piece of `out` comes from
    for box in product(kernel.pieces(inside), kernel.pieces(b)):
        found, undefined = 0, False
        for sx, px in _tagged_parts(box[0], _BASE_PARTS):
            for sy, py in _tagged_parts(box[1], _EXPONENT_PARTS):
                p = _power_box(px, py, sx, sy, as_float, outward, too_long)
                if p is _OUTSIDE:
                    clipped = True
                elif p is None:
                    undefined = True
                else:
                    found += 1
                    out.append(p)
                    parts.append((px, py, sx, sy))
        if undefined and not found:
            indeterminate.append(box)
    if clipped:
        warn(DomainClippedWarning, 'pairs outside its domain (x > 0, or x = 0 with y > 0) were dropped', op='**')
    if indeterminate:
        shown = [fmt.format_piece(*kernel.piece(lo, hi, lo_closed, hi_closed))
                 for lo, lo_closed, hi, hi_closed in indeterminate[0]]
        warn(IndeterminateResultWarning, 'a part of the operands has no value at any point, so that part '
                                         'contributes nothing', op='**', operands=shown)
    if too_long:
        warn(PowerLimitWarning, f'the power of exact operands is longer than {elementary.EXACT_RESULT_LIMIT} '
                                f'bits, so its tightest float enclosure was returned', op='**')
    result = kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in out)
    if not outward and len(result) > 2 and as_float:
        return without_false_gaps(result, out, parts)
    return result


def without_false_gaps(result: Cuts, pieces: List[Piece], parts: List[Any]) -> Cuts:
    """
    the nearest result of pow (and of `pow_rev1`, a power too) with a float among the operands, without the
    one-double gaps the exact result does not have (IV-72, as `ops._settle_nearest`): two boxes that overlap by less
    than an ulp can both end open at one double. every end is a double here, so such a gap lies between two open ends
    of one value, and it is false where a box below it ends, exactly, above the start of a box above it

    only a rational power that `exact_pow` builds is compared (within its limit); the exact end of any other box is
    not known, so a gap that turns on an irrational one stays
    """
    doubles = {end[0] for end, start in zip(result[1::2], result[2::2]) if end[0] == start[0]}
    if not doubles:
        return result
    ends: Dict[Any, Any] = {}  # double -> the greatest exact end of the boxes below it
    starts: Dict[Any, Any] = {}  # double -> the least exact start of the boxes above it
    for (lo, _, hi, _), (px, py, sx, sy) in zip(pieces, parts):
        if lo == hi:
            continue
        for v, corner, best, pick in ((lo, 0, starts, min), (hi, 1, ends, max)):
            if v in doubles:
                x_end, y_end = _POW_EXTREMES[sx, sy][corner]
                exact = _exact_corner(px[2 * x_end], py[2 * y_end], sx, sy, elementary.EXACT_POWER_LIMIT)
                if exact is not None and exact is not _TOO_LONG:
                    best[v] = pick(best.get(v, exact), exact)
    out = list(result[:1])
    for end, start in zip(result[1::2], result[2::2]):
        v = end[0]
        if not (v == start[0] and v in ends and v in starts and ends[v] > starts[v]):
            out += (end, start)
    return (*out, result[-1])


def _tagged_parts(p: Piece, parts: Any) -> List[Tuple[Any, Piece]]:
    """the piece cut into its parts, each with the part's tag"""
    if p[0] != p[2] or type(p[0]) is type(p[2]):  # a point of two types comes out of `restrict` as one
        for tag, part in parts:
            if part[0].value < p[0] and p[2] < part[1].value:  # inside one part, so in no other: no set is built
                return [(tag, p)]
    return [(tag, q) for tag, part in parts for q in kernel.pieces(kernel.restrict(_cuts(p), part))]


def _power_box(px: Piece, py: Piece, sx: Any, sy: int, as_float: bool, outward: bool, too_long: Optional[list] = None) -> Any:
    """
    the powers of one box as a piece; None if no point has one, `_OUTSIDE` if it is outside the domain.
    a corner of exact operands whose power is too long to build appends to `too_long`, if given
    """
    if sx == 0:
        return _OUTSIDE if sy <= 0 else _point(0, as_float)
    if sx is None:  # 1 ** y
        return _point(1, as_float) if _has_finite(py) else None
    if sy == 0:  # x ** 0
        return _point(1, as_float) if _has_finite(px) else None
    least, greatest = _power_extremes(px, py, sx, sy)
    least_told: List[Told] = []
    greatest_told: List[Told] = []
    (lo, lo_closed), (hi, hi_closed) = (
        _power_corner(x, y, sx, sy, want, attained, as_float, outward, too_long, told)
        for want, (x, y, attained), told in zip((DOWN, UP), (least, greatest), (least_told, greatest_told)))
    piece = _settled(lo, lo_closed, hi, hi_closed)
    if outward or not as_float:
        return piece
    return close_inward(piece, lambda d: _power_past(*least[:2], sx, sy, d, DOWN, least_told),
                        lambda d: _power_past(*greatest[:2], sx, sy, d, UP, greatest_told))  # D-175


def _power_extremes(px: Piece, py: Piece, sx: int, sy: int) -> List[Tuple[Value, Value, bool]]:
    """the corners `(x, y, attained)` of the least and the greatest power of a box on one side of 1 and of 0"""
    out = []
    for x_end, y_end in _POW_EXTREMES[sx, sy]:
        xv, x_closed = (px[0], px[1]) if x_end == 0 else (px[2], px[3])
        yv, y_closed = (py[0], py[1]) if y_end == 0 else (py[2], py[3])
        # along a closed infinite edge the power is constant, so any point of it attains the corner's value
        attained = (x_closed and y_closed) or (xv == INF and x_closed) or (is_infinite(yv) and y_closed)
        out.append((xv, yv, attained))
    return out


def _point(v: Value, as_float: bool) -> Piece:
    v = float(v) if as_float else v
    return v, True, v, True


def _power_corner(x: Any, y: Any, sx: int, sy: int, want: int, attained: bool, as_float: bool, outward: bool,
                  too_long: Optional[list] = None, told: Optional[List[Told]] = None) -> Any:
    """
    `(value, closed)` at a corner of a box with x on side `sx` of 1 and y of sign `sy`. exact operands
    build a rational power while it is at most `elementary.EXACT_RESULT_LIMIT` bits, the limit pown and
    exp2/exp10 share, and past it round it like an irrational one (appending to `too_long`); with a float
    operand the limit is `elementary.EXACT_POWER_LIMIT`, a speed choice: the double is the same. `told` takes
    what a rounding to nearest tells, for `_power_past`
    """
    direction = (want if outward else NEAREST) if as_float else want
    value = _exact_corner(x, y, sx, sy, elementary.EXACT_POWER_LIMIT if as_float else elementary.EXACT_RESULT_LIMIT)
    if value is _TOO_LONG:  # rational, but too long to build
        value = None
        if too_long is not None and not as_float:
            too_long.append((x, y))
    if value is None:  # irrational, or too long
        if direction == NEAREST and not attained:
            return elementary.rounded_pow(Fraction(x), Fraction(y), direction, told=told), False
        return elementary.rounded_pow(Fraction(x), Fraction(y), direction), attained and direction == NEAREST
    if is_infinite(value) or not as_float:
        return value, attained
    rounded = round_rational(value, direction)
    return rounded, attained and (direction == NEAREST or rounded == value)


def _power_past(x: Any, y: Any, sx: int, sy: int, d: float, want: int, told: List[Told]) -> bool:
    """whether the power at a corner is below the double d (`want` DOWN) or above it (UP); False where not known"""
    answer = told_past(told, d, want)
    if answer is not None:
        return answer
    value = _exact_corner(x, y, sx, sy, elementary.EXACT_POWER_LIMIT)
    if value is None or value is _TOO_LONG:  # irrational, or too long to build: no double
        value = certain(elementary.rounded_pow, Fraction(x), Fraction(y), want)
        if value is None:
            return False
    return value < d if want == DOWN else value > d


def _exact_corner(x: Any, y: Any, sx: int, sy: int, limit: int) -> Any:
    """the exact value (or limit) at a corner, None where it is irrational, `_TOO_LONG` past `limit` bits"""
    if x == INF:
        return INF if sy > 0 else 0
    if is_infinite(y):
        return INF if (y > 0) == (sx > 0) else 0
    if x == 0:  # the limit at an open end of (0, 1)
        return 0 if sy > 0 else INF
    if x == 1 or y == 0:  # the limit at an open end of a part
        return 1
    return elementary.exact_pow(Fraction(x), Fraction(y), limit, _TOO_LONG)


# HYPOT

@named_by('hypot')
def hypot(a: Cuts, b: Cuts, outward: bool = False) -> Cuts:
    """
    `{sqrt(x**2 + y**2) : x in a, y in b}`: the sums of squares as an exact set (a float operand as the
    rational it is), then one square root, exact where rational for exact operands and else the
    tightest float enclosure; with a float operand it is rounded once, to nearest or (outward) outward.
    with operands that mix floats and exact ends, an end of the squares only exact ends give keeps the
    exact rules (IV-62): `hypot([3/7, 1.5], [4/7])` starts at the exact `5/7`. to nearest each corner is
    rounded by its own rule and the outermost is the end (`ops.outer_ends`, IV-83)

    >>> from multiinterval.fmt import format_cuts, parse
    >>> format_cuts(hypot(parse('[3, 5]'), parse('[-4, 0]')))
    '[3, 6.403124237432849)'
    >>> format_cuts(hypot(parse('[3/7, 1.5]'), parse('[4/7]')))
    '[5/7, 1.605157503874588]'
    """
    if not a or not b:
        warn(EmptySetPropagationWarning, 'an operand is empty, so the result is empty', op='hypot')
        return kernel.EMPTY
    squares = ops.add(ops.power(exact_cuts(a), 2), ops.power(exact_cuts(b), 2))
    float_operands = has_finite_float(a) or has_finite_float(b)
    fn = _Function('sqrt', outward, None, float_operands=float_operands)
    if not (float_operands and ops.mixed(a, b)):
        out = [q for p in kernel.pieces(squares) for q in fn.monotone(p)]
        return kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in out)
    exact_fn = _Function('sqrt', outward, None, float_operands=False)
    if not outward:
        def end(v: Any, closed: bool, from_float: bool, start: bool) -> Tuple[Value, bool]:
            return (fn if from_float else exact_fn).end(v, closed, DOWN if start else UP)
        ys = _square_ends(b)
        corners = [(x + y, xc and yc, xf or yf, x_side + y_side)
                   for x, xc, xf, x_side in _square_ends(a) for y, yc, yf, y_side in ys]
        return ops.outer_ends(squares, _near_squares(corners), end,
                              lambda d: d >= 0 and kernel.contains_point(squares, Fraction(d) ** 2))
    with silenced(Warning):  # outward, the probe: which ends of the squares come from exact ends alone
        keep = ops.exact_ends(ops.add(ops.power(a, 2, outward=True), ops.power(b, 2, outward=True), outward=True))
    pieces = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(squares):  # sqrt rises on the squares, all >= 0
        keep_lo, keep_hi = keep(lo, True, lo_closed), keep(hi, False, hi_closed)
        if lo == hi and (keep_lo or keep_hi):  # a point one end of which an exact corner gives is exact (D31, IV-69)
            keep_lo = keep_hi = True
        low = (exact_fn if keep_lo else fn).end(lo, lo_closed, DOWN)
        high = (exact_fn if keep_hi else fn).end(hi, hi_closed, UP)
        pieces.append(_settled(*low, *high))
    return kernel.normalize(kernel.piece(lo, hi, lo_closed, hi_closed) for lo, lo_closed, hi, hi_closed in pieces)


def _square_ends(a: Cuts) -> List[ops.Corner]:
    """the ends of the squares of a's pieces; the 0 a piece reaches is the exact 0, from a float 0.0 too (D-35 (c))"""
    out: List[ops.Corner] = [(0, True, False, -1) for lo, _, hi, _ in kernel.pieces(a) if lo < 0 < hi]
    for v, closed, from_float, side in ops.finite_ends(a):
        # squaring turns the ends below 0 round, and a 0 is where the squares start
        out.append((v * v, closed, from_float and not (closed and v == 0),
                    side if v > 0 else -side if v < 0 else -abs(side)))
    return out


def _near_squares(corners: List[ops.Corner]) -> ops.Near:
    """
    the corners whose root can round onto or past the root of an end v of the squares: those within a share 2**-40 of v,
    with every one asked where v is outside [2**-900, 2**1000].

    a root is kept, rounded to nearest, or (exact and irrational) moved to the double before or after it, so by less
    than the one gap between doubles it lies in. in that range of v the roots are normal doubles and nowhere near an
    overflow, where a gap is at most 2**-52 of the value: two roots that meet differ by a share below 2**-50 and their
    squares by one below 2**-48, and the doubles of v and of the corner add 2**-52. a corner let in for nothing is only
    rounded for nothing. outside the range the share means nothing: v as a double can be 0, subnormal or inf
    """
    doubles = [round_rational(corner[0], NEAREST) for corner in corners]

    def near(v: Value) -> List[ops.Corner]:
        if is_infinite(v) or not _LEAST_SQUARE <= v <= _GREATEST_SQUARE:
            return corners
        double = round_rational(v, NEAREST)
        return [corner for corner, other in zip(corners, doubles) if abs(other - double) <= double * 2.0 ** -40]
    return near


_LEAST_SQUARE, _GREATEST_SQUARE = 2.0 ** -900, 2.0 ** 1000
