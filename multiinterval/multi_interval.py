"""
the MultiInterval class: an immutable cut tuple with one-line dunders over the kernel

set algebra is `| & ^ ~` plus named methods; `-` is reserved for arithmetic subtraction (as in v1),
so set difference is the `difference()` method. `==` and `hash` are structural set equality and do
not coerce scalars: `MultiInterval(5) == 5` is False, because `hash(MultiInterval(5))` cannot equal
`hash(5)` for every such pair.

float arithmetic rounds to nearest; `OutwardMultiInterval` is the same class with outward rounding,
so its results enclose the exact result. the rounding is a property of the type, never a flag.
mixing the two, by an operator or by a method taking another set, gives an `OutwardMultiInterval`.
"""
import functools
import math
from fractions import Fraction  # the doctests below run in this namespace and use it too
from numbers import Integral
from numbers import Real
from typing import Any
from typing import Callable
from typing import Self
from typing import FrozenSet
from typing import Iterable
from typing import Iterator
from typing import Tuple
from typing import TypeVar
from typing import cast

from multiinterval import fmt
from multiinterval import functions
from multiinterval import kernel
from multiinterval import modulo
from multiinterval import numeric
from multiinterval import numpy_compat
from multiinterval import ops
from multiinterval import relations
from multiinterval import rounding
from multiinterval import steps
from multiinterval.cuts import Cut
from multiinterval.cuts import Value
from multiinterval.cuts import above
from multiinterval.cuts import as_end
from multiinterval.cuts import as_start
from multiinterval.cuts import below
from multiinterval.cuts import flag
from multiinterval.cuts import is_numpy_time
from multiinterval.cuts import normalize_value
from multiinterval.cuts import shortened
from multiinterval.cuts import shown
from multiinterval.kernel import Cuts
from multiinterval.kernel import Size
from multiinterval.relations import Allen
from multiinterval.relations import TruthSet

F = TypeVar('F', bound=Callable[..., Any])


def _subclass_decides(method: F) -> F:
    """
    a method taking other sets computes in the receiver's class, unless an operand's class is a proper
    subclass of it, which then decides (owner, 2026-10-03, Q15(h)). the receiver is promoted to that
    class and the class's own method runs: `M(0.1).hypot(O(0.1))` is `O(0.1).hypot(O(0.1))`. a number
    operand decides nothing (it becomes a point of the receiver's class). for the library's two classes
    that is the class the operators give. a user's subclass on the right of an operator decides only if it
    overrides the reflected method, as `OutwardMultiInterval` does: with a plain `class S(MultiInterval)`,
    `M(1).union(S(1))` is an `S`, `M(1) | S(1)` a `MultiInterval`
    """
    name = method.__name__

    @functools.wraps(method)
    def deciding(self: Any, *args: Any, **kwargs: Any) -> Any:
        cls = type(self)
        for other in (*args, *kwargs.values()):
            if isinstance(other, cls) and type(other) is not cls:
                cls = type(other)
        if cls is not type(self):
            return getattr(cls._wrap(self._cuts), name)(*args, **kwargs)
        return method(self, *args, **kwargs)
    return cast(F, deciding)


class MultiInterval:
    """
    zero or more disjoint pieces of the affine extended reals, each with open or closed ends

    >>> MultiInterval(1, 2, end_closed=False) | MultiInterval(2, 3)
    MultiInterval.parse('[1, 3]')
    >>> print(MultiInterval.parse('[1, 2) | (2, 3]'))
    { [1, 2) , (2, 3] }

    accessors: a part of the set or a yes/no question about it is a property (`inf`, `sup`, `hull`, `pieces`,
    `is_empty`); an operation or a number computed with a 1788 rounding rule is a method (`mid()`, `wid()`, `complement()`).
    """
    __slots__ = ('_cuts',)
    _cuts: Cuts
    # float results round to nearest here and outward in OutwardMultiInterval
    _outward = False
    # numpy interop (M16d): ufuncs are python's operators or the methods of the same set, and an
    # array holds a MultiInterval as one element, never as the sequence of its pieces
    __array_ufunc__: Callable[..., Any] = numpy_compat.array_ufunc
    __array__: Callable[..., Any] = numpy_compat.array

    # CONSTRUCTION

    def __init__(self, start: Any = None, end: Any = None, *, start_closed: bool = True, end_closed: bool = True) -> None:
        """
        `MultiInterval()` is empty, `MultiInterval(x)` is the point `[x]`, and
        `MultiInterval(a, b, start_closed=..., end_closed=...)` is one piece. an infinite bound is
        taken literally: `MultiInterval(1, inf)` is `[1, inf]`, which contains inf. a flag is a bool, else
        a TypeError
        """
        start_closed, end_closed = flag(start_closed, 'start_closed'), flag(end_closed, 'end_closed')
        if start is None:
            if end is not None:
                raise ValueError('an end without a start')
            cuts = kernel.EMPTY
        elif end is None:
            if start_closed != end_closed:
                raise ValueError(f'half-open degenerate interval at {shown(start)}')
            cuts = kernel.normalize([kernel.piece(start, start, start_closed, end_closed)])
        else:
            cuts = kernel.normalize([kernel.piece(start, end, start_closed, end_closed)])
        object.__setattr__(self, '_cuts', cuts)

    @classmethod
    def _wrap(cls, cuts: Cuts) -> Self:
        """internal: wrap a cut tuple the kernel produced (checked only under __debug__)"""
        if __debug__:
            assert kernel.is_valid(cuts), cuts
        out = object.__new__(cls)
        object.__setattr__(out, '_cuts', cuts)
        return out

    @classmethod
    def from_cuts(cls, cuts: Iterable[Any]) -> Self:
        """wrap a normalized cut tuple; raises ValueError if it is not one"""
        cuts = tuple(cuts)
        if not kernel.is_valid(cuts):
            # D35: say why for the one refusal that is not obvious, a point of an exact and a float cut
            if (len(cuts) % 2 == 0 and all(isinstance(cut, kernel.Cut) for cut in cuts)
                    and all(a < b for a, b in zip(cuts, cuts[1:]))):
                for lo, hi in kernel.pairs(cuts):
                    if lo.value == hi.value and (type(lo.value) is float) != (type(hi.value) is float):  # is_valid's test
                        raise ValueError(f'a point is one value: its ends are {lo.value!r} and {hi.value!r}; '
                                         f'write [{lo.value!r}] or [{hi.value!r}] (in {cuts!r})')
            raise ValueError(f'not a normalized cut tuple: {cuts!r}')
        return cls._wrap(cuts)

    @classmethod
    def from_pieces(cls, pieces: Iterable[Tuple[Any, ...]]) -> Self:
        """
        the union of `(lo, hi)` or `(lo, hi, lo_closed, hi_closed)` tuples; the ends of `(lo, hi)` are closed.
        a flag is a bool, and an item one of these, else a TypeError
        """
        return cls._wrap(kernel.normalize(kernel.checked_piece(*_piece_args(p)) for p in pieces))

    @classmethod
    def parse(cls, text: str) -> Self:
        """see `multiinterval.fmt` for the grammar; strings are never coerced implicitly"""
        return cls._wrap(fmt.parse(text))

    @classmethod
    def _coerce(cls, other: Any) -> 'MultiInterval':
        """numbers and MultiIntervals only; anything else is NotImplemented"""
        if isinstance(other, MultiInterval):
            return other
        if isinstance(other, Real) and not isinstance(other, bool):
            return cls(other)
        return NotImplemented

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f'{type(self).__name__} is immutable')

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f'{type(self).__name__} is immutable')

    def __reduce__(self) -> Tuple[Any, ...]:
        return type(self).from_cuts, (self._cuts,)

    @property
    def cuts(self) -> Cuts:
        """the cut tuple the set is stored as (see `multiinterval.cuts`); `from_cuts` takes it back"""
        return self._cuts

    # SET ALGEBRA (a method taking other sets has the operators' result class: `_subclass_decides`)

    @_subclass_decides
    def union(self, *others: Any) -> Self:
        """
        the union of self and every other; mixed with an `OutwardMultiInterval`, one, as `|` gives

        >>> MultiInterval(1).union(OutwardMultiInterval(2), 3)
        OutwardMultiInterval.parse('{ [1] , [2] , [3] }')
        """
        return self._wrap(kernel.union(self._cuts, *self._coerce_all(others)))

    @_subclass_decides
    def intersection(self, *others: Any) -> Self:
        """the points in self and in every other (`&`)"""
        return self._wrap(kernel.intersection(self._cuts, *self._coerce_all(others)))

    @_subclass_decides
    def difference(self, *others: Any) -> Self:
        """the points of self in none of the others (there is no set `-`: `-` subtracts values)"""
        return self._wrap(kernel.difference(self._cuts, *self._coerce_all(others)))

    @_subclass_decides
    def symmetric_difference(self, *others: Any) -> Self:
        """the points in an odd number of self and the others (`^`)"""
        return self._wrap(kernel.symmetric_difference(self._cuts, *self._coerce_all(others)))

    def complement(self) -> Self:
        """every point of [-inf, inf] not in self (`~`)"""
        return self._wrap(kernel.complement(self._cuts))

    def issubset(self, other: Any) -> bool:
        """whether every point of self is in other"""
        return kernel.is_subset(self._cuts, self._coerce_or_raise(other)._cuts)

    def issuperset(self, other: Any) -> bool:
        """whether every point of other is in self"""
        return kernel.is_subset(self._coerce_or_raise(other)._cuts, self._cuts)

    def isdisjoint(self, other: Any) -> bool:
        """whether self and other share no point"""
        return not kernel.intersection(self._cuts, self._coerce_or_raise(other)._cuts)

    def _coerce_all(self, others: Any) -> Tuple[Cuts, ...]:
        return tuple(self._coerce_or_raise(other)._cuts for other in others)

    def _coerce_or_raise(self, other: Any) -> 'MultiInterval':
        coerced = self._coerce(other)
        if coerced is NotImplemented:
            raise TypeError(f'expected a MultiInterval or a real number, got {type(other).__name__}')
        return coerced

    def __or__(self, other: Any) -> Self:
        """`self | other`: the union"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else self._wrap(kernel.union(self._cuts, other._cuts))

    __ror__ = __or__

    def __and__(self, other: Any) -> Self:
        """`self & other`: the intersection"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else self._wrap(kernel.intersection(self._cuts, other._cuts))

    __rand__ = __and__

    def __xor__(self, other: Any) -> Self:
        """`self ^ other`: the symmetric difference"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else self._wrap(
            kernel.symmetric_difference(self._cuts, other._cuts))

    __rxor__ = __xor__

    def __invert__(self) -> Self:
        """`~self`: the complement"""
        return self.complement()

    def __contains__(self, item: Any) -> bool:
        """
        a number: membership. a MultiInterval: the documented subset alias, `A in B` iff `A <= B`
        as sets (`<=` itself is the pointwise comparison)
        """
        if isinstance(item, MultiInterval):
            return kernel.is_subset(item._cuts, self._cuts)
        if isinstance(item, Real) and not isinstance(item, bool) and not is_numpy_time(item):
            if item != item:  # noqa: PLR0124  a deliberate nan test: nan is not a point of the extended reals
                return False
            return kernel.contains_point(self._cuts, item)  # type: ignore[arg-type]  # a foreign real is accepted by value (D-71)
        raise TypeError(f'expected a MultiInterval or a real number, got {type(item).__name__}')

    def __getitem__(self, item: slice) -> Self:
        """`A[a:b]` is the restriction to the closed `[a, b]`; a missing bound is infinite"""
        if not isinstance(item, slice):
            raise TypeError('MultiInterval supports slicing only, e.g. A[0:5]; use `in` for membership')
        if item.step is not None:
            raise TypeError('slice step is not supported')
        start = -math.inf if item.start is None else item.start
        stop = math.inf if item.stop is None else item.stop
        return self._wrap(kernel.intersection(self._cuts, kernel.normalize([kernel.piece(start, stop)])))

    # ARITHMETIC (the set of values attained; see multiinterval.ops)

    def _binary(self, other: Any, op: Callable[..., Cuts], reflected: bool = False) -> Self:
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        a, b = (other._cuts, self._cuts) if reflected else (self._cuts, other._cuts)
        return self._wrap(op(a, b, outward=self._outward))

    def __add__(self, other: Any) -> Self:
        """`self + other`: every sum `x + y` of a point of each (the set of values attained)"""
        return self._binary(other, ops.add)

    def __radd__(self, other: Any) -> Self:
        """`other + self`, for a number"""
        return self._binary(other, ops.add, reflected=True)

    def __sub__(self, other: Any) -> Self:
        """arithmetic subtraction; set difference is `difference()`"""
        return self._binary(other, ops.sub)

    def __rsub__(self, other: Any) -> Self:
        """`other - self`, for a number: every difference"""
        return self._binary(other, ops.sub, reflected=True)

    def __mul__(self, other: Any) -> Self:
        """`self * other`: every product `x * y` of a point of each"""
        return self._binary(other, ops.mul)

    def __rmul__(self, other: Any) -> Self:
        """`other * self`, for a number"""
        return self._binary(other, ops.mul, reflected=True)

    def __truediv__(self, other: Any) -> Self:
        """
        >>> 1 / MultiInterval.parse('[-1, 1]')
        MultiInterval.parse('{ [-inf, -1] , [1, inf] }')
        >>> MultiInterval(1) / 3
        MultiInterval.parse('[1/3]')
        """
        return self._binary(other, ops.div)

    def __rtruediv__(self, other: Any) -> Self:
        """`other / self`, for a number: every quotient"""
        return self._binary(other, ops.div, reflected=True)

    def __neg__(self) -> Self:
        """`-self`: every point negated"""
        return self._wrap(ops.neg(self._cuts))

    def __pos__(self) -> Self:
        """`+self`: the same points"""
        return self._wrap(ops.pos(self._cuts))

    def __abs__(self) -> Self:
        """`abs(self)`: every absolute value"""
        return self._wrap(ops.absolute(self._cuts))

    def __pow__(self, exponent: Any, modulo: Any = None) -> Self:
        """
        a number with an integral value (int, or a float or Fraction equal to one; not bool) is ieee
        1788's pown, as for python's numbers: every base, and on exact operands `A ** -n` is
        `(A ** n).reciprocal()`. any other real exponent, and every `MultiInterval` one (even `[2]`), is
        1788's pow (`functions.pow_`): `{x ** y}` over the bases x > 0, and x = 0 where y > 0, the
        others dropped with a `DomainClippedWarning`. 3-argument `pow` is a TypeError

        >>> MultiInterval(-3, 1) ** 2.0
        MultiInterval.parse('[0, 9]')
        >>> MultiInterval(1, 4) ** MultiInterval.parse('[1/2]')
        MultiInterval.parse('[1, 2]')
        """
        if modulo is not None or isinstance(exponent, bool):
            return NotImplemented
        if isinstance(exponent, MultiInterval):
            return self._wrap(functions.pow_(self._cuts, exponent._cuts, outward=self._outward))
        if not isinstance(exponent, Real):
            return NotImplemented
        if _is_integral(exponent):
            return self._wrap(ops.power(self._cuts, int(exponent), outward=self._outward))  # type: ignore[call-overload]  # a foreign real, integral by `_is_integral`
        return self._wrap(functions.pow_(self._cuts, self._coerce_or_raise(exponent)._cuts, outward=self._outward))

    def __rpow__(self, base: Any) -> Self:
        """`b ** A` for a real b is `MultiInterval(b) ** A`, 1788's pow (an interval exponent)"""
        other = self._coerce(base)
        if other is NotImplemented:
            return NotImplemented
        return self._wrap(functions.pow_(other._cuts, self._cuts, outward=self._outward))

    def reciprocal(self) -> Self:
        """
        `1 / self`; the sign of an infinity comes from the side of zero a piece lies on

        >>> MultiInterval.parse('[1, inf)').reciprocal()
        MultiInterval.parse('(0, 1]')
        """
        return self._wrap(ops.reciprocal(self._cuts, outward=self._outward))

    def __mod__(self, other: Any) -> Self:
        """
        python's floor-mod over every pair (see multiinterval.modulo)

        >>> MultiInterval.parse('[3, 7]') % MultiInterval.parse('[-5, -2]')
        MultiInterval.parse('(-5, 0]')
        >>> -7 % MultiInterval(2, 5)  # just below y = 7/2, -7 mod y = 2y - 7 nears 7/2
        MultiInterval.parse('[0, 7/2)')

        to nearest, the exact result's ends are rounded, and an open one is closed only when its double is in the exact
        result (D-175), so python's rounded answer at a point of an operand, a closed end too, can be that double and
        lie outside (IV-93). -1e-20 % 0.1 is just below 0.1, which the set never attains:

        >>> MultiInterval(-0.3, -1e-20, start_closed=False) % 0.1, -1e-20 % 0.1
        (MultiInterval.parse('[0.0, 0.1)'), 0.1)
        """
        return self._binary(other, modulo.mod)

    def __rmod__(self, other: Any) -> Self:
        """`other % self`, for a number"""
        return self._binary(other, modulo.mod, reflected=True)

    def __floordiv__(self, other: Any) -> Self:
        """
        `floor(self / other)`, listing the integers it holds (a hull and a HullWarning past
        `modulo.FLOOR_ENUMERATION_CAP` of them)

        >>> MultiInterval(1, 2, end_closed=False) // 1
        MultiInterval.parse('[1]')

        to nearest, a quotient past the doubles rounds onto an infinity that the result's open end does not hold, as
        for `%` (IV-93); here -1e300 // 1e-10 is -inf:

        >>> y = MultiInterval(0.0, 1e-10, start_closed=False)
        >>> import warnings
        >>> with warnings.catch_warnings(action='ignore'):  # HullWarning: too many integers to list
        ...     MultiInterval(-1e300, -1.0) // y, -1e300 // 1e-10
        (MultiInterval.parse('(-inf, -10000000000.0]'), -inf)
        """
        return self._binary(other, modulo.floordiv)

    def __rfloordiv__(self, other: Any) -> Self:
        """`other // self`, for a number"""
        return self._binary(other, modulo.floordiv, reflected=True)

    def __divmod__(self, other: Any) -> Tuple[Self, Self]:
        """`(self // other, self % other)`: two sets, not a set of pairs"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        q, r = modulo.divmod_(self._cuts, other._cuts, outward=self._outward)
        return self._wrap(q), self._wrap(r)

    def __rdivmod__(self, other: Any) -> Tuple[Self, Self]:
        """`divmod(other, self)`, for a number"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        q, r = modulo.divmod_(other._cuts, self._cuts, outward=self._outward)
        return self._wrap(q), self._wrap(r)

    def floor(self) -> Self:
        """
        the integers `floor(x)` for x in self, listed up to `steps.ENUMERATION_CAP` of them (then their
        hull, with a HullWarning); `math.floor(A)` is the same

        >>> MultiInterval.parse('[-1/2, 2)').floor()
        MultiInterval.parse('{ [-1] , [0] , [1] }')
        """
        return self._wrap(modulo.floor(self._cuts, outward=self._outward))

    def ceil(self) -> Self:
        """the integers `ceil(x)` for x in self (as `floor()`); `math.ceil(A)` is the same"""
        return self._wrap(steps.ceil(self._cuts, outward=self._outward))

    def trunc(self) -> Self:
        """floor above 0 and ceil below; `math.trunc(A)` is the same"""
        return self._wrap(steps.trunc(self._cuts, outward=self._outward))

    def round(self, ndigits: Any = None) -> Self:
        """
        `round(x, ndigits)` for x in self, ties to even as python rounds; `round(A)` is the same

        >>> round(MultiInterval.parse('[1/2, 5/2]'))
        MultiInterval.parse('{ [0] , [1] , [2] }')
        """
        return self._wrap(steps.round_(self._cuts, ndigits, outward=self._outward))

    def round_ties_away(self, ndigits: Any = None) -> Self:
        """as `round()`, with ties away from zero (ieee 1788 roundTiesToAway)"""
        return self._wrap(steps.round_ties_away(self._cuts, ndigits, outward=self._outward))

    def sign(self) -> Self:
        """
        the signs attained, among -1, 0 and 1 (`sign(±inf)` = ±1)

        >>> MultiInterval.parse('[-2, 0]').sign()
        MultiInterval.parse('{ [-1] , [0] }')
        """
        return self._wrap(steps.sign(self._cuts))

    def __floor__(self) -> Self:
        """`math.floor(self)`: as `floor()`"""
        return self.floor()

    def __ceil__(self) -> Self:
        """`math.ceil(self)`: as `ceil()`"""
        return self.ceil()

    def __trunc__(self) -> Self:
        """`math.trunc(self)`: as `trunc()`"""
        return self.trunc()

    def __round__(self, ndigits: Any = None) -> Self:
        """`round(self)` and `round(self, ndigits)`: as `round()`"""
        return self.round(ndigits)

    @_subclass_decides
    def minimum(self, other: Any) -> Self:
        """
        `{min(x, y) : x in self, y in other}` (builtin `min` needs a bool from `<`, which is pointwise)

        >>> MultiInterval(0, 10).minimum(MultiInterval(3, 5))
        MultiInterval.parse('[0, 5]')
        """
        return self._wrap(ops.minimum(self._cuts, self._coerce_or_raise(other)._cuts))

    @_subclass_decides
    def maximum(self, other: Any) -> Self:
        """`{max(x, y) : x in self, y in other}`"""
        return self._wrap(ops.maximum(self._cuts, self._coerce_or_raise(other)._cuts))

    @_subclass_decides
    def fma(self, factor: Any, addend: Any) -> Self:
        """
        `self * factor + addend`, rounded once (ieee 1788 fma), outward if any operand is an
        `OutwardMultiInterval`

        >>> MultiInterval(0.1).fma(OutwardMultiInterval(3), 0)
        OutwardMultiInterval.parse('(0.3, 0.30000000000000004)')
        """
        return self._wrap(ops.fma(self._cuts, self._coerce_or_raise(factor)._cuts,
                                  self._coerce_or_raise(addend)._cuts, outward=self._outward))

    @_subclass_decides
    def cancel_minus(self, other: Any) -> Self:
        """
        the largest `X` with `other + X ⊆ self`, the Minkowski difference (ieee 1788's
        `cancelMinus`). any two sets have one: `∅` when nothing fits, `[-inf, inf]` when `other` is
        empty. exact for exact operands; a float operand rounds it once, to nearest, or outward if
        either operand is an `OutwardMultiInterval` (an enclosure of `X`, as 1788 gives). derivation in
        `multiinterval.ops.cancel_minus`

        >>> A, B = MultiInterval(0, 10), MultiInterval(1, 3)
        >>> X = A.cancel_minus(B)
        >>> X, (B + X).issubset(A)
        (MultiInterval.parse('[-1, 7]'), True)
        >>> MultiInterval(0, 1).cancel_minus(MultiInterval(0, 2))  # 1788 answers entire here
        MultiInterval.parse('{}')
        >>> MultiInterval.parse('[0, 1] | [10, 12]').cancel_minus(MultiInterval.parse('[0] | [10, 11]'))
        MultiInterval.parse('[0, 1]')
        >>> OutwardMultiInterval(1.9).cancel_minus(0.1)  # the two doubles around the exact difference
        OutwardMultiInterval.parse('(1.7999999999999998, 1.8)')
        """
        return self._wrap(ops.cancel_minus(self._cuts, self._coerce_or_raise(other)._cuts, outward=self._outward))

    @_subclass_decides
    def cancel_plus(self, other: Any) -> Self:
        """
        `self.cancel_minus(-other)`: the largest `X` with `X - other ⊆ self` (ieee 1788's `cancelPlus`)

        >>> MultiInterval(0, 10).cancel_plus(MultiInterval(1, 3))
        MultiInterval.parse('[3, 11]')
        """
        return self._wrap(ops.cancel_plus(self._cuts, self._coerce_or_raise(other)._cuts, outward=self._outward))

    # ELEMENTARY FUNCTIONS (see multiinterval.functions)

    def _function(self, name: str, base: Any = None) -> Self:
        return self._wrap(functions.apply(name, self._cuts, outward=self._outward, base=base))

    def sqrt(self) -> Self:
        """
        points below 0 are dropped with a DomainClippedWarning; an irrational value of an exact
        point is its tightest float enclosure, open because neither double is attained

        >>> MultiInterval.parse('[1/4, 9]').sqrt()
        MultiInterval.parse('[1/2, 3]')
        >>> MultiInterval(2).sqrt()
        MultiInterval.parse('(1.414213562373095, 1.4142135623730951)')
        """
        return self._function('sqrt')

    def exp(self) -> Self:
        """`exp(-inf)` = 0 and `exp(inf)` = inf"""
        return self._function('exp')

    def exp2(self) -> Self:
        """`2 ** x` for x in self"""
        return self._function('exp2')

    def exp10(self) -> Self:
        """`10 ** x` for x in self"""
        return self._function('exp10')

    def log(self, base: Any = None) -> Self:
        """
        the natural logarithm, or to a finite `base` > 0 other than 1; `log(0)` = -inf

        >>> MultiInterval(1, 8).log(2)
        MultiInterval.parse('[0, 3]')
        """
        return self._function('log', base)

    def log2(self) -> Self:
        """the base 2 logarithm; points below 0 are dropped with a DomainClippedWarning, `log2(0)` = -inf"""
        return self._function('log2')

    def log10(self) -> Self:
        """the base 10 logarithm; points below 0 are dropped with a DomainClippedWarning, `log10(0)` = -inf"""
        return self._function('log10')

    def sin(self) -> Self:
        """±inf are dropped with a DomainClippedWarning (no limit there)"""
        return self._function('sin')

    def cos(self) -> Self:
        """the cosines; ±inf are dropped with a DomainClippedWarning (no limit there)"""
        return self._function('cos')

    def tan(self) -> Self:
        """a piece holding a pole maps to both sides of it, with -inf and inf attained"""
        return self._function('tan')

    def asin(self) -> Self:
        """the arc sines, in [-pi/2, pi/2]; points outside [-1, 1] are dropped with a DomainClippedWarning"""
        return self._function('asin')

    def acos(self) -> Self:
        """the arc cosines, in [0, pi]; points outside [-1, 1] are dropped with a DomainClippedWarning"""
        return self._function('acos')

    def atan(self) -> Self:
        """the arc tangents, in [-pi/2, pi/2]; `atan(±inf)` = ±pi/2"""
        return self._function('atan')

    def sinh(self) -> Self:
        """the hyperbolic sines"""
        return self._function('sinh')

    def cosh(self) -> Self:
        """the hyperbolic cosines"""
        return self._function('cosh')

    def tanh(self) -> Self:
        """the hyperbolic tangents"""
        return self._function('tanh')

    def asinh(self) -> Self:
        """the inverse hyperbolic sines"""
        return self._function('asinh')

    def acosh(self) -> Self:
        """the inverse hyperbolic cosines; points below 1 are dropped with a DomainClippedWarning"""
        return self._function('acosh')

    def atanh(self) -> Self:
        """`atanh(±1)` = ±inf"""
        return self._function('atanh')

    def expm1(self) -> Self:
        """`exp(x) - 1`, correctly rounded near 0 as well; `expm1(-inf)` = -1"""
        return self._function('expm1')

    def log1p(self) -> Self:
        """`log(1 + x)` (ieee 1788's logp1); points below -1 are dropped, and `log1p(-1)` = -inf"""
        return self._function('log1p')

    def cbrt(self) -> Self:
        """
        the real cube root, negative bases included

        >>> MultiInterval(-8, 27).cbrt()
        MultiInterval.parse('[-2, 3]')
        """
        return self._function('cbrt')

    def rootn(self, n: int) -> Self:
        """
        the real n-th root for an int n other than 0, of `1/x` for n < 0 (ieee 1788's rootn); an even
        root drops the points below 0, and an odd negative one has a pole at 0, as `reciprocal()`

        >>> MultiInterval(0, 16).rootn(4)
        MultiInterval.parse('[0, 2]')
        >>> MultiInterval(1, 8).rootn(-3)
        MultiInterval.parse('[1/2, 1]')
        """
        return self._function('rootn', n)

    @_subclass_decides
    def hypot(self, other: Any) -> Self:
        """
        `sqrt(x**2 + y**2)` for x in self and y in other, rounded once (outward if either operand is
        an `OutwardMultiInterval`, so `np.hypot` gives the same in either order)

        >>> MultiInterval(3).hypot(MultiInterval(-4, 0))
        MultiInterval.parse('[3, 5]')
        >>> MultiInterval(0.1).hypot(OutwardMultiInterval(0.1))
        OutwardMultiInterval.parse('(0.1414213562373095, 0.14142135623730953)')
        """
        return self._wrap(functions.hypot(self._cuts, self._coerce_or_raise(other)._cuts, outward=self._outward))

    def cot(self) -> Self:
        """poles at every k pi, 0 included: a piece ending at 0 takes the limit on its side"""
        return self._function('cot')

    def sec(self) -> Self:
        """`1 / cos(x)`: a piece holding a pole maps to both sides of it, with -inf and inf attained"""
        return self._function('sec')

    def csc(self) -> Self:
        """poles at every k pi, 0 included: a piece ending at 0 takes the limit on its side"""
        return self._function('csc')

    def acot(self) -> Self:
        """`pi/2 - atan(x)`, continuous and falling from pi at -inf to 0 at inf"""
        return self._function('acot')

    def coth(self) -> Self:
        """a pole at 0: `coth([0, 1])` is `[coth 1, inf]`, and `coth([0])` is empty with a warning"""
        return self._function('coth')

    def csch(self) -> Self:
        """a pole at 0, as `coth`"""
        return self._function('csch')

    def sech(self) -> Self:
        """`1 / cosh(x)`"""
        return self._function('sech')

    def acoth(self) -> Self:
        """defined for `|x| >= 1`; `acoth(±1)` = ±inf and `acoth(±inf)` = 0"""
        return self._function('acoth')

    @_subclass_decides
    def atan2(self, x: Any) -> Self:
        """
        the angles `atan2(y, x)` for y in self, in [-pi, pi]; `atan2(0, x < 0)` is pi, as there is no -0

        >>> MultiInterval(1).atan2(MultiInterval(0, math.inf))
        MultiInterval.parse('[0, 1.5707963267948968)')
        """
        return self._wrap(functions.atan2(self._cuts, self._coerce_or_raise(x)._cuts, outward=self._outward))

    # POINTWISE COMPARISONS (a TruthSet; see multiinterval.relations)

    def __lt__(self, other: Any) -> TruthSet:
        """`self < other`, pointwise: a `TruthSet` of the values `x < y` takes, not a bool"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else relations.lt(self._cuts, other._cuts)

    def __le__(self, other: Any) -> TruthSet:
        """`self <= other`, pointwise: a `TruthSet` (for the subset test use `issubset` or `in`)"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else relations.le(self._cuts, other._cuts)

    def __gt__(self, other: Any) -> TruthSet:
        """`self > other`, pointwise: a `TruthSet`"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else relations.gt(self._cuts, other._cuts)

    def __ge__(self, other: Any) -> TruthSet:
        """`self >= other`, pointwise: a `TruthSet`"""
        other = self._coerce(other)
        return NotImplemented if other is NotImplemented else relations.ge(self._cuts, other._cuts)

    def eq_pointwise(self, other: Any) -> TruthSet:
        """`{T, F}` for any non-degenerate `A.eq_pointwise(A)`; `==` is structural"""
        return relations.eq_pointwise(self._cuts, self._coerce_or_raise(other)._cuts)

    # SET-LEVEL RELATIONS (bool, decided on cuts)

    def before(self, other: Any) -> bool:
        """whether every point of self is below every point of other; false if either is empty"""
        return relations.before(self._cuts, self._coerce_or_raise(other)._cuts)

    def after(self, other: Any) -> bool:
        """whether every point of self is above every point of other; false if either is empty"""
        return relations.after(self._cuts, self._coerce_or_raise(other)._cuts)

    def adjoins(self, other: Any) -> bool:
        """whether one ends exactly where the other starts, sharing no point: `[0, 1)` and `[1, 2]`"""
        return relations.adjoins(self._cuts, self._coerce_or_raise(other)._cuts)

    def overlaps(self, other: Any) -> bool:
        """whether the two share at least one point"""
        return relations.overlaps(self._cuts, self._coerce_or_raise(other)._cuts)

    def contains(self, other: Any) -> bool:
        """whether other is a subset of self"""
        return relations.contains(self._cuts, self._coerce_or_raise(other)._cuts)

    def within(self, other: Any) -> bool:
        """whether self is a subset of other"""
        return relations.within(self._cuts, self._coerce_or_raise(other)._cuts)

    def allen(self, other: Any) -> Allen:
        """allen's relation between two contiguous MultiIntervals (ValueError otherwise)"""
        return relations.allen(self._cuts, self._coerce_or_raise(other)._cuts)

    def allen_matrix(self, other: Any) -> Tuple[Tuple[Allen, ...], ...]:
        """
        `allen()` of every pair of pieces, a row per piece of self and a column per piece of
        other: `A.allen_matrix(B)[i][j] is A.pieces[i].allen(B.pieces[j])`. an empty operand has
        no pairs, so no rows or empty rows

        >>> A, B = MultiInterval.parse('[0, 1] | [3, 5]'), MultiInterval(1, 4)
        >>> A.allen_matrix(B)  # [0, 1] and [1, 4] share the point 1: OVERLAPS, on cuts
        ((<Allen.OVERLAPS: 'overlaps'>,), (<Allen.OVERLAPPED_BY: 'overlapped by'>,))
        >>> A.allen_matrix(MultiInterval()), MultiInterval().allen_matrix(A)
        (((), ()), ())
        """
        return relations.allen_matrix(self._cuts, self._coerce_or_raise(other)._cuts)

    def allen_relations(self, other: Any) -> FrozenSet[Allen]:
        """
        the relations holding between some piece of self and some piece of other: the entries of
        `allen_matrix`, found in `O(n + m)` without building it; `frozenset()` if either is empty.
        extensional: each relation in it holds between some pair of pieces; not allen's algebra's
        disjunction ("one of these holds"), though it has that type

        >>> A = MultiInterval.parse('[0, 1] | [4, 5]')
        >>> sorted(r.name for r in A.allen_relations(MultiInterval.parse('[2, 3] | [6, 7]')))
        ['AFTER', 'BEFORE']
        >>> A.allen_relations(MultiInterval())
        frozenset()
        """
        return relations.allen_relations(self._cuts, self._coerce_or_raise(other)._cuts)

    # INTERVAL ORDERS (bool, on the ends; ieee 1788's less and strictLess)

    def weakly_less(self, other: Any) -> bool:
        """
        `inf <= other.inf` and `sup <= other.sup`: 1788's `less`, on the ends, so the hull's. two
        empty sets are weakly less than each other, an empty and a non-empty one are not. `<=` is
        pointwise and says something else

        >>> A, B = MultiInterval(1, 3), MultiInterval(2, 4)
        >>> A.weakly_less(B), B.weakly_less(A), A <= B
        (True, False, TruthSet.BOTH)
        >>> MultiInterval.parse('[0, 1] | [5, 6]').weakly_less(MultiInterval(2, 6))
        True
        >>> MultiInterval().weakly_less(MultiInterval()), MultiInterval().weakly_less(A)
        (True, False)
        """
        return relations.weakly_less(self._cuts, self._coerce_or_raise(other)._cuts)

    def strictly_less(self, other: Any) -> bool:
        """
        `inf < other.inf` and `sup < other.sup`: 1788's `strictLess`, on the ends, so the hull's.
        as in 1788, two starts at -inf and two ends at inf count as less, so `(-inf, inf)` is
        strictly less than itself; open or closed does not matter. empty sets as `weakly_less`

        >>> A = MultiInterval(1, 3)
        >>> A.strictly_less(MultiInterval(2, 4)), A.strictly_less(MultiInterval(1, 4)), A.strictly_less(A)
        (True, False, False)
        >>> MultiInterval.parse('(-inf, 1]').strictly_less(MultiInterval.parse('(-inf, 2)'))
        True
        """
        return relations.strictly_less(self._cuts, self._coerce_or_raise(other)._cuts)

    # EQUALITY, HASHING, CONTAINER PROTOCOL

    def __eq__(self, other: object) -> bool:
        """`==`: the same set, never pointwise, and no number equals a set (`MultiInterval(1) != 1`)"""
        if not isinstance(other, MultiInterval):
            return NotImplemented
        return self._cuts == other._cuts

    def __ne__(self, other: object) -> bool:
        """`!=`: not the same set"""
        if not isinstance(other, MultiInterval):
            return NotImplemented
        return self._cuts != other._cuts

    def __hash__(self) -> int:
        return hash(self._cuts)

    @property
    def sort_key(self) -> Cuts:
        """structural order, for `sorted(xs, key=lambda x: x.sort_key)`"""
        return self._cuts

    def __bool__(self) -> bool:
        """false for the empty set only"""
        return bool(self._cuts)

    def __len__(self) -> int:
        """the number of pieces"""
        return len(self._cuts) // 2

    def __iter__(self) -> Iterator[Self]:
        """the pieces, each a contiguous MultiInterval"""
        for start, end in kernel.pairs(self._cuts):
            yield self._wrap((start, end))

    @property
    def pieces(self) -> Tuple[Self, ...]:
        """the pieces in order, each a one-piece set; `for p in self` gives the same"""
        return tuple(self)  # type: ignore[arg-type]  # mypy does not see that Self iterates as Self

    # FORMATTING

    def __repr__(self) -> str:
        """`MultiInterval.parse('...')`, which evaluates back"""
        return f'{type(self).__name__}.parse({fmt.format_cuts(self._cuts)!r})'

    def __str__(self) -> str:
        """
        `[1, 2)` or `{ [1] , [3, 4] }`, the text `parse` reads; it takes no format spec, so format
        `inf` and `sup` (of the set or of each piece) to choose the digits
        """
        return fmt.format_cuts(self._cuts)

    # PROPERTIES

    @property
    def is_empty(self) -> bool:
        """whether there are no points"""
        return not self._cuts

    @property
    def is_contiguous(self) -> bool:
        """exactly one piece (a degenerate point counts)"""
        return len(self._cuts) == 2

    @property
    def is_degenerate(self) -> bool:
        """non-empty, and every piece is a single point"""
        return bool(self._cuts) and all(lo == hi for lo, _, hi, _ in kernel.pieces(self._cuts))

    @property
    def is_finite(self) -> bool:
        """no point at, and no piece reaching, ±inf (the empty set is finite)"""
        # compared, never converted: math.isfinite overflows on an exact end past the doubles (10**400)
        return not self._cuts or (-math.inf < self._cuts[0].value and self._cuts[-1].value < math.inf)

    @property
    def is_integral(self) -> bool:
        """a non-empty set of finite integer points"""
        return self.is_degenerate and self.is_finite and all(
            lo % 1 == 0 for lo, _, _, _ in kernel.pieces(self._cuts))

    @property
    def is_positive(self) -> bool:
        """whether non-empty with every point above 0"""
        return bool(self._cuts) and self._cuts[0] >= above(0)

    @property
    def is_negative(self) -> bool:
        """whether non-empty with every point below 0"""
        return bool(self._cuts) and self._cuts[-1] <= below(0)

    @property
    def is_non_negative(self) -> bool:
        """whether no point is below 0 (true of the empty set)"""
        return not self._cuts or self._cuts[0] >= below(0)

    @property
    def is_non_positive(self) -> bool:
        """whether no point is above 0 (true of the empty set)"""
        return not self._cuts or self._cuts[-1] <= above(0)

    @property
    def finite(self) -> Self:
        """the pieces that neither touch nor reach ±inf (as v1: a piece `[5, inf]` is dropped whole)"""
        return self._wrap(tuple(cut for start, end in kernel.pairs(self._cuts)
                                if -math.inf < start.value and end.value < math.inf
                                for cut in (start, end)))

    @property
    def positive(self) -> Self:
        """the points > 0, including inf"""
        return self._wrap(kernel.intersection(self._cuts, (above(0), above(math.inf))))

    @property
    def negative(self) -> Self:
        """the points < 0, including -inf"""
        return self._wrap(kernel.intersection(self._cuts, (below(-math.inf), below(0))))

    @property
    def inf(self) -> Value:
        """the infimum; ValueError when empty, like `min([])`"""
        return as_start(self._first_cut())[0]

    @property
    def inf_closed(self) -> bool:
        """whether `inf` is a point of the set; ValueError when empty"""
        return as_start(self._first_cut())[1]

    @property
    def sup(self) -> Value:
        """the supremum: the upper end of the last piece; ValueError when empty"""
        return as_end(self._last_cut())[0]

    @property
    def sup_closed(self) -> bool:
        """whether `sup` is a point of the set; ValueError when empty"""
        return as_end(self._last_cut())[1]

    def _first_cut(self) -> Cut:
        if not self._cuts:
            raise ValueError('the empty set has no infimum or supremum')
        return self._cuts[0]

    def _last_cut(self) -> Cut:
        if not self._cuts:
            raise ValueError('the empty set has no infimum or supremum')
        return self._cuts[-1]

    @property
    def degenerate_points(self) -> FrozenSet[Value]:
        """the values of the single-point pieces, as an immutable (hashable) set"""
        return frozenset(lo for lo, _, hi, _ in kernel.pieces(self._cuts) if lo == hi)

    @property
    def hull(self) -> Self:
        """the smallest contiguous superset (endpoint flags kept)"""
        return self._wrap(kernel.hull(self._cuts))

    @property
    def closed_hull(self) -> Self:
        """the closure of the hull: both endpoints closed, including at ±inf"""
        if not self._cuts:
            return self
        return self._wrap((below(self._cuts[0].value), above(self._cuts[-1].value)))

    @property
    def interior(self) -> Self:
        """
        every end opened, the infinite ones too: the interior in the topology of the reals. a
        degenerate piece drops out, and so does a closed end at ±inf, a point with no neighbourhood
        of reals. 1788's `interior(A, B)` is `A.within(B.interior)`

        >>> MultiInterval.parse('[0, 1] | [2] | [3, inf]').interior
        MultiInterval.parse('{ (0, 1) , (3, inf) }')
        >>> B = MultiInterval(0, 4)
        >>> MultiInterval(1, 2).within(B.interior), B.within(B.interior), MultiInterval(math.inf).interior
        (True, False, MultiInterval.parse('{}'))
        """
        return self._wrap(kernel.interior(self._cuts))

    @property
    def size(self) -> Size:
        """
        `Size(rays, length, points)`: infinite rays, total length without the gaps, extra endpoints
        (see `Size`)
        """
        return kernel.size(self._cuts)

    def expand(self, distance: Any) -> Self:
        """
        widen every piece by a finite `distance >= 0` on both sides, keeping its endpoint flags. an end is
        the exact value, rounded once to nearest if it or the distance is a float, and an open one is closed when that
        double is in the exact result (D-175). with floats and exact numbers mixed it is
        `self + MultiInterval(-distance, distance)`, so what a closed end alone expands to lies in the result

        >>> MultiInterval(Fraction(5, 3)).expand(2.0)
        MultiInterval.parse('[-0.3333333333333333, 3.6666666666666665]')
        """
        distance = normalize_value(distance)
        if not (0 <= distance < math.inf):
            raise ValueError('expand() needs a finite, non-negative distance')
        is_float = isinstance(distance, float)
        out = []
        for lo, lo_closed, hi, hi_closed in kernel.pieces(self._cuts):
            if isinstance(lo, float) is is_float is isinstance(hi, float):
                new_lo, new_hi = lo - distance, hi + distance
                if is_float:  # D-175: an open end is closed where its double is inside the exact piece
                    d = Fraction(distance)
                    below, above = (lo if ops.is_infinite(lo) else Fraction(lo) - d,
                                    hi if ops.is_infinite(hi) else Fraction(hi) + d)
                    lo_closed, hi_closed = lo_closed or below < new_lo < above, hi_closed or below < new_hi < above
                out.append(kernel.piece(new_lo, new_hi, lo_closed, hi_closed))
                continue
            if any(isinstance(end, float) is not is_float and not ops.is_infinite(end) for end in (lo, hi)):
                return self._wrap(ops.mixed_sum(ops.ADD, self._cuts, kernel.piece(-distance, distance)))
            new_lo, new_hi = ops._sub(lo, distance), ops._add(hi, distance)  # python's own `inf + 10 ** 400` raises
            assert new_lo is not None and new_hi is not None  # only inf - inf has no value
            out.append(kernel.piece(new_lo, new_hi, lo_closed, hi_closed))
        result = kernel.normalize(out)
        if is_float and ops.touching(result):  # two rounded ends can leave a gap the exact ones do not (IV-72)
            result = ops.fill_expanded(result, out, self._cuts, distance)
        return self._wrap(result)

    # NUMERIC FUNCTIONS (ieee 1788's mid, rad, wid, mag, mig, midRad; see multiinterval.numeric)

    def mid(self) -> Value:
        """
        the midpoint of the hull, exact for an exact operand and rounded to nearest for a float one.
        the midpoint of `(-inf, inf)` is 0, of a half-bounded set ±max float, as in ieee 1788;
        ValueError when empty, like `inf`

        >>> MultiInterval.parse('[0, 1] | [9, 10]').mid()  # outside the set, still a bisection point
        5
        >>> MultiInterval(1, 2).mid(), MultiInterval(0.1, 0.2).mid()
        (Fraction(3, 2), 0.15000000000000002)
        >>> MultiInterval.parse('[0, inf)').mid()
        1.7976931348623157e+308
        """
        return numeric.mid(self._cuts)

    def rad(self) -> Value:
        """
        the radius of the hull, measured from `mid()`: the smallest `r` with `[mid - r, mid + r]`
        holding the hull, rounded up for a float operand; inf when unbounded

        >>> MultiInterval(1, 2).rad(), MultiInterval.parse('[1, inf)').rad()
        (Fraction(1, 2), inf)
        >>> MultiInterval(1.0, 1.0000000000000007).rad()  # from the rounded midpoint 1.0000000000000004
        4.440892098500626e-16
        """
        return numeric.rad(self._cuts)

    def mid_rad(self) -> Tuple[Value, Value]:
        """
        `(mid(), rad())`: the hull is inside `[mid - rad, mid + rad]`

        >>> MultiInterval.parse('[-2, 0] | [3, 4]').mid_rad()
        (1, 3)
        """
        return numeric.mid_rad(self._cuts)

    def wid(self) -> Value:
        """
        the width of the hull, `sup - inf`, rounded up for a float operand; inf when unbounded.
        `size.length` is the length without the gaps

        >>> A = MultiInterval.parse('[0, 1] | [9, 10]')
        >>> A.wid(), A.size.length
        (10, 2)
        >>> MultiInterval(0.1, 0.3).wid()
        0.19999999999999998
        """
        return numeric.wid(self._cuts)

    def mag(self) -> Value:
        """
        the magnitude, `sup {abs(x) : x in self}`, rounded up for a float operand

        >>> MultiInterval.parse('[-3, -2] | [2, 3)').mag()
        3
        """
        return numeric.mag(self._cuts)

    def mig(self) -> Value:
        """
        the mignitude, `inf {abs(x) : x in self}`, of the set rather than the hull, rounded down for a
        float operand

        >>> A = MultiInterval.parse('[-3, -2] | [2, 3]')
        >>> A.mig(), A.hull.mig()
        (2, 0)
        >>> MultiInterval().mig()
        Traceback (most recent call last):
        ValueError: the empty set has no mignitude
        """
        return numeric.mig(self._cuts)

    # CONVERSIONS (single points only)

    def _point(self) -> Value:
        if not (self.is_degenerate and self.is_contiguous):
            raise ValueError(f'{self} is not a single point')
        return self._cuts[0].value

    def __float__(self) -> float:
        """`float(self)` for a single point, else ValueError"""
        return float(self._point())

    def __int__(self) -> int:
        """`int(self)` for a single point, else ValueError"""
        return int(self._point())

    def __complex__(self) -> complex:
        """`complex(self)` for a single point, else ValueError"""
        return complex(self._point())


def _piece_args(item: Any) -> Tuple[Any, ...]:
    """
    an item of `from_pieces` as `kernel.checked_piece`'s arguments. three fields are taken too, the third as
    `lo_closed`: kept for callers, and left out of what is documented (IV-99)
    """
    if isinstance(item, Iterable) and not isinstance(item, MultiInterval):  # a set would unpack into its pieces
        args = tuple(item)
        if 2 <= len(args) <= 4:
            return args
    try:
        got = shortened(repr(item))
    except ValueError:  # an int past python's digit limit
        got = f'a {type(item).__name__}'
    raise TypeError(f'a piece is (lo, hi) or (lo, hi, lo_closed, hi_closed), got {got}')


def _is_integral(v: Real) -> bool:
    """a real number with an integer value (±inf and nan have none; a numpy timedelta64 is no number)"""
    if isinstance(v, Integral):
        return not is_numpy_time(v)
    try:
        return v == int(v)  # type: ignore[call-overload]  # a foreign real is accepted by value (D-71)
    except (OverflowError, ValueError):
        return False


class OutwardMultiInterval(MultiInterval):
    """
    a MultiInterval whose float results round outward: a low end down and a high end up, from the
    exact value, so every result holds the exact result of its operands (the tightest such floats).
    exact operands give the same results as in MultiInterval. mixed with a MultiInterval, the result
    is an OutwardMultiInterval, whichever side it is on: of an operator, or of a method taking
    another set (`M.hypot(O)`, `M.union(O)`)

    inclusion: for an f that works point by point (the ops and functions, not `finite`, the
    complement, `^`, or the set that `difference`, `cancel_minus` or `cancel_plus` takes away), `A ⊆ B` gives f(A) within the tightest double cover of f(B) (`f(B).rounded()`), and
    within f(B) itself when every finite end of every operand is a float (`rounded()` makes them so,
    outward; an exact constant is an operand too), or when no end of f(A) was rounded (an overflow to
    `inf` is a rounding, and a rounded end counts also where it does not show, because two parts of the
    image met over it and closed a gap). otherwise it may not be: f(B) can keep an exact end where f(A) has a rounded
    one, an ulp past it, also with every end of A and B exact, as in the last example (a square root is
    irrational at A's end and rational at B's). a result with a `HullWarning` or a
    `PrecisionLimitWarning` is wider than its tightest, and can stick out further

    an end that rounding moved is open, because nothing attains it: the exact sum below lies strictly
    between the two neighbouring doubles

    >>> OutwardMultiInterval(0.1) + 0.2
    OutwardMultiInterval.parse('(0.3, 0.30000000000000004)')
    >>> MultiInterval(0.1) + 0.2
    MultiInterval.parse('[0.30000000000000004]')
    >>> from fractions import Fraction
    >>> A = OutwardMultiInterval(Fraction(1, 9) + Fraction(1, 10 ** 30), 1)
    >>> B = OutwardMultiInterval(Fraction(1, 9), 1)
    >>> A.issubset(B), A.sqrt().issubset(B.sqrt()), A.sqrt().issubset(B.sqrt().rounded())
    (True, False, True)
    >>> A.sqrt(), B.sqrt()
    (OutwardMultiInterval.parse('(0.3333333333333333, 1]'), OutwardMultiInterval.parse('[1/3, 1]'))
    """
    __slots__ = ()
    _outward = True

    def expand(self, distance: Any) -> Self:
        """
        widen every piece by `distance` on both sides: the set plus `[-distance, distance]`, so a moved
        float end rounds outward like any sum (`MultiInterval.expand` rounds it to nearest)

        >>> OutwardMultiInterval(0.1, 0.2).expand(1)
        OutwardMultiInterval.parse('(-0.9, 1.2000000000000002)')
        """
        distance = normalize_value(distance)
        if not (0 <= distance < math.inf):
            raise ValueError('expand() needs a finite, non-negative distance')
        if not self or distance == 0:
            return self
        return self + MultiInterval(-distance, distance)

    def rounded(self) -> Self:
        """
        the same set with every finite end on the double grid, outward: a low end down and a high end
        up to a double, an end that moved open, so the tightest set with double ends holding this one
        (an exact end past the doubles goes to `inf`, open, as an overflow does). the class keeps an
        exact end exact, so f(A) may lie only within `f(B).rounded()` (the class docstring): round the inputs
        first, and an op's results on them are on the grid too, where `A ⊆ B` gives `f(A) ⊆ f(B)`

        >>> from fractions import Fraction
        >>> OutwardMultiInterval(Fraction(1, 3), 1).rounded()
        OutwardMultiInterval.parse('(0.3333333333333333, 1.0]')
        """
        return self._wrap(rounding.float_cuts(self._cuts, outward=True))

    # python tries the right operand's reflected method first only if a subclass overrides it. (the checkers read a
    # method taken from the class as the base's, not as
    # Self's, and mypy `MultiInterval.__ror__`, which is `__or__`, as type.__ror__)
    def __radd__(self, other: Any) -> Self:
        return MultiInterval.__radd__(self, other)  # pyrefly: ignore[bad-return]

    def __rsub__(self, other: Any) -> Self:
        return MultiInterval.__rsub__(self, other)  # pyrefly: ignore[bad-return]

    def __rmul__(self, other: Any) -> Self:
        return MultiInterval.__rmul__(self, other)  # pyrefly: ignore[bad-return]

    def __rtruediv__(self, other: Any) -> Self:
        return MultiInterval.__rtruediv__(self, other)  # pyrefly: ignore[bad-return]

    def __rmod__(self, other: Any) -> Self:
        return MultiInterval.__rmod__(self, other)  # pyrefly: ignore[bad-return]

    def __rfloordiv__(self, other: Any) -> Self:
        return MultiInterval.__rfloordiv__(self, other)  # pyrefly: ignore[bad-return]

    def __rdivmod__(self, other: Any) -> Tuple[Self, Self]:
        return MultiInterval.__rdivmod__(self, other)  # pyrefly: ignore[bad-return]

    def __rpow__(self, other: Any) -> Self:
        """`b ** self` for a number b: 1788's pow, rounded outward"""
        return MultiInterval.__rpow__(self, other)  # pyrefly: ignore[bad-return]

    def __ror__(self, other: Any) -> Self:
        return MultiInterval.__ror__(self, other)  # type: ignore[call-arg,return-value]  # pyrefly: ignore[bad-return]

    def __rand__(self, other: Any) -> Self:
        return MultiInterval.__rand__(self, other)  # type: ignore[misc,return-value]  # pyrefly: ignore[bad-return]

    def __rxor__(self, other: Any) -> Self:
        return MultiInterval.__rxor__(self, other)  # type: ignore[misc,return-value]  # pyrefly: ignore[bad-return]
