"""
forward-mode automatic differentiation over sets (H3, the solver stack's first part): `Dual`, a value
and its derivative, each a set

`Dual.variable(x)` seeds the derivative with `[1]`; then every op on a `Dual` computes the op's set on
the value and the chain rule's set on the derivative, with the library's own arithmetic. so for `f`
written with `+ - * / **`, `abs` and the elementary functions, `f(Dual.variable(X)).derivative`
encloses `{f'(x) : x ∈ X, every op of f differentiable at its argument there}`: every piece of every
sub-expression is evaluated as a set, and the sets enclose, exactly for int and Fraction and outward in
an `OutwardMultiInterval` (to nearest in a `MultiInterval` with float ends, which is not an enclosure).
at a point where an op inside f has a kink, a pole or a vertical tangent, `f'(x)` can be missing even if
f itself is differentiable there: `x.cbrt() * x` at 0 gives the empty set, though its derivative is 0, and
`abs(abs(x) + x) - (abs(x) + x)`, which is 0 everywhere, gives -1 there. and it is the derivative's
*values*, not a proof that f is differentiable: `abs` at 0 gives `sign(0) = 0`, a value that is not a
derivative. the parts may be `DecoratedInterval`s, and then the two decorations are that proof: a
value and a derivative both decorated dac or better say that every op, and every op of the chain
rule's formula, was defined and continuous on the input, so `f` is C¹ there and no derivative is
missing (`multiinterval.solver` relies on it). an isolated point of the input is the exception: every
function is continuous on it, so `abs` over `[0]` alone has a dac derivative, and proves nothing. a derivative
formula is undefined, or not continuous, where its op is not differentiable (`sqrt` at 0 divides by 0; `abs` at 0
gives `sign`), so on a set around it that is trv or def. points outside an op's domain give no derivative, as they
give no value: `log` over `[-2, 1]` has the derivative `[1, inf]`, trv, though `1 / u` has values below 0 too

derivatives do not nest: a `derivative` (or `gradient`, `jacobian`, `newton`, `solve`) inside the function of another
one may not use that one's `Dual` in its own function, unless it only returns it, or multiplies it by 0 first. in `derivative(lambda x: x * derivative(lambda y: x + y, 1), 1)`
the outer x, whose derivative is by x, meets y, whose derivative is by y, and that raises `NestedDerivativeError`, a
`TypeError` (an inner `solve` of several variables raises a plain one; up to 2.1.1 the two were added, and the answer was wrong). an inner function without the outer `Dual` is
fine: `x * derivative(lambda y: y ** 3, 1)`. two uses are still wrong and not seen, since a bare set does not say
where it came from: `x.value` in the inner function gives the right inner derivative, but its dependence on x is lost
(`x * derivative(lambda y: x.value * y, 1)` is x * x, and its derivative at 1 comes out as `[1]`, not 2), so `newton`
or `solve` over such a function can lose zeros; and a `Dual` made by hand (`Dual.variable(x)`, or
`Dual(value, x.derivative)`, as an own chain rule has it), used as the outer one, belongs to no derivative, so its own
still counts as the inner's; so does one that was pickled, or that such a rule of your own returns inside the inner
function after the two have met. made of the inner variable alone it is right by itself, and an error where it meets
the outer `Dual` (unless its own derivative is zero there)

a derivative that underflows to 0.0 counts as zero: in a `MultiInterval`, times a factor that has overflowed it stays 0,
with no warning. `(1000 + x * 1e-200 * 1e-200).exp()` at 1.0 has the derivative `[0.0]`, though it is 1e-400 times a
number past the doubles, about 2e34. an `OutwardMultiInterval` still encloses it

a number or a bare interval in an op is a constant, with derivative `[0]`; a decorated `Dual` takes
numbers as constants (a `DecoratedInterval` refuses a bare `MultiInterval`, and so does this)

>>> from multiinterval import MultiInterval as M
>>> x = Dual.variable(M(1, 2))
>>> y = x ** 2 - 3 * x                 # each set evaluated once: the value is not tight
>>> print(y.value, y.derivative)
[-5, 1] [-1, 1]
>>> print(derivative(lambda t: 1 / t, M(-1, 1)))   # -1/t**2 over both sides of the pole
[-inf, -1]
"""
import math
from fractions import Fraction
from functools import lru_cache
from itertools import count
from numbers import Real
from typing import Any
from typing import Callable
from typing import List
from typing import Tuple

from multiinterval import numpy_compat
from multiinterval.applicator import silenced
from multiinterval.decorated import DecoratedInterval
from multiinterval.decorated import Decoration
from multiinterval.errors import DomainClippedWarning
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IntervalWarning
from multiinterval.errors import NestedDerivativeError
from multiinterval.errors import PowerLimitWarning
from multiinterval.multi_interval import MultiInterval
from multiinterval.multi_interval import _is_integral
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import is_float
from multiinterval.rounding import is_infinite

_PART = (MultiInterval, DecoratedInterval)
_ZERO = MultiInterval(0).cuts
_SQUARE = 2.0 ** 500  # up to it `1 + u ** 2` stays in the doubles, and at it `u ** 2` is that sum to rounding
_SMALL, _LARGE = 2.0 ** -1021, 2.0 ** 1022  # a product between them has all its bits, and a sum of two is finite


def _constant(like: Any, value: Any) -> Any:
    """`value` as a point of the same kind as `like`: its class, and decorated if it is"""
    if isinstance(like, DecoratedInterval):
        return DecoratedInterval(type(like.interval)(value))
    return type(like)(value)


_clock = count(1)  # numbers the runs, and the ops that `_pair` marks, in the order they came (`next` is atomic)


class _OnePassRefused(TypeError):
    """a derivative of a running one-pass jacobian was looked at: the pass is void, and its caller, which finds the
    pass's flag set whatever became of this exception, runs the n plain passes instead"""

    def __init__(self, owner: '_Pass') -> None:
        super().__init__('a derivative of a gradient or a jacobian that is still running')
        self.owner = owner


class _Pass:
    """one run of `F`, with one derivative or n at once: the tag that tells its Duals from another run's. `refused`
    once `F` did what only n plain passes answer right (it is a flag, not just an exception, since `F` may swallow
    that); `done` when the run is over; `began`, its place in the order of `_clock`"""
    __slots__ = ('refused', 'done', 'began')

    def __init__(self) -> None:
        self.began = next(_clock)
        self.refused = False
        self.done = False


class _Tangent:
    """
    the derivatives of one value, each a set of one kind, and the pass they belong to: what a running pass's `Dual`
    carries, one part in a plain pass, n in a gradient's or a jacobian's single one (IV-65). `+ - * /` and unary minus act on each part,
    with a set or a number (the same for every part) or with another tangent of the same pass, part by part: exactly
    the ops of n passes with one seeded variable each, so exactly their sets and decorations, with the value computed
    once. never handed out: only this module's chain rules meet one (as `Dual._derivative`). the public
    `Dual.derivative` refuses n parts while the pass runs. a tangent of another pass, an outer derivative's `x` used
    inside an inner one's function, never meets this one: it is by another variable, an error (`_pair`, IV-90). `mixed`
    is when, by `_clock`, a derivative with no owner was last added in (0: never): it may be any running pass's
    """
    __slots__ = ('parts', 'owner', 'mixed')
    __array_ufunc__ = None  # a numpy scalar on the left defers to the reflected op, which gives each part its turn

    def __init__(self, parts: Any, owner: _Pass, mixed: int = 0) -> None:
        self.parts: Tuple[Any, ...] = tuple(parts)
        self.owner = owner
        self.mixed = mixed

    def _made(self, parts: Any, other: Any = None) -> '_Tangent':
        """the tangent an op makes of this one, and of `other`"""
        return _Tangent(parts, self.owner, max(self.mixed, other.mixed) if isinstance(other, _Tangent) else self.mixed)

    def _with(self, other: Any) -> Tuple[Any, ...]:
        """`other`'s operand for each part"""
        return other.parts if isinstance(other, _Tangent) else (other,) * len(self.parts)

    def __add__(self, other: Any) -> '_Tangent':
        return self._made((a + b for a, b in zip(self.parts, self._with(other))), other)

    def __radd__(self, other: Any) -> '_Tangent':
        return self._made((b + a for a, b in zip(self.parts, self._with(other))), other)

    def __sub__(self, other: Any) -> '_Tangent':
        return self._made((a - b for a, b in zip(self.parts, self._with(other))), other)

    def __rsub__(self, other: Any) -> '_Tangent':
        return self._made((b - a for a, b in zip(self.parts, self._with(other))), other)

    def __mul__(self, other: Any) -> '_Tangent':
        return self._made((a * b for a, b in zip(self.parts, self._with(other))), other)

    def __rmul__(self, other: Any) -> '_Tangent':
        return self._made((b * a for a, b in zip(self.parts, self._with(other))), other)

    def __truediv__(self, other: Any) -> '_Tangent':
        return self._made((a / b for a, b in zip(self.parts, self._with(other))), other)

    def __rtruediv__(self, other: Any) -> '_Tangent':
        return self._made((b / a for a, b in zip(self.parts, self._with(other))), other)

    def __neg__(self) -> '_Tangent':
        return self._made(-a for a in self.parts)


def _refuse(owner: _Pass) -> _OnePassRefused:
    """flags the pass and gives the exception to raise"""
    owner.refused = True
    return _OnePassRefused(owner)


def _nested() -> NestedDerivativeError:
    return NestedDerivativeError(
        'a Dual of one derivative met a Dual of another that is still running: derivatives do not nest, so the function '
        'given to an inner derivative, gradient, jacobian or newton cannot use the outer Dual')


def _pair(u: 'Dual', v: 'Dual') -> Tuple[Any, Any]:
    """
    what the chain rule of an op on two Duals reads, or the error if they are of two running passes. a derivative with
    no owner, of a Dual made by hand, marks the tangent it meets, unless it is zero: the two may be of different passes
    """
    du, dv = u._carried(), v._carried()
    if isinstance(du, _Tangent):
        if isinstance(dv, _Tangent):
            if du.owner is not dv.owner:
                raise _nested()
        elif _set(dv).cuts != _ZERO:
            du = _Tangent(du.parts, du.owner, next(_clock))
    elif isinstance(dv, _Tangent) and _set(du).cuts != _ZERO:
        dv = _Tangent(dv.parts, dv.owner, next(_clock))
    return du, dv


def _times_zero(d: Any) -> Any:
    """the derivative of a Dual times the constant 0: a constant's, with no owner, where it is the same zero in each
    part. (a derivative that is zero otherwise, as `x ** 3` has at 0, keeps its owner: the function varies)"""
    if isinstance(d, _Tangent) and all(_set(part).cuts == _ZERO for part in d.parts):
        if len({(getattr(part, 'decoration', None), *(type(cut.value) for cut in _set(part).cuts)) for part in d.parts}) == 1:
            return d.parts[0]
    return d


def _by_another(d: _Tangent, run: _Pass) -> Any:
    """
    the derivative by `run`'s variable of a Dual of another running pass that `run`'s function returned: `[0]`, with the
    worst decoration of its parts, since no Dual of `run` can have met it. one made by hand may have, if that was after
    `run` began: an error
    """
    if d.mixed > run.began:
        raise _nested()
    zero = _constant(d.parts[0], 0)
    if isinstance(zero, DecoratedInterval):
        return DecoratedInterval(zero.interval, min(part.decoration for part in d.parts))
    return zero


class Dual:
    """
    a value and its derivative, each a `MultiInterval` (either class) or a `DecoratedInterval`, the
    two of one kind. immutable; the ops are the arithmetic dunders, `abs`, `**` and the elementary
    functions of `MultiInterval`, each with its chain rule (see the module docstring)
    """
    __slots__ = ('_value', '_derivative')
    _value: Any
    _derivative: Any
    __array_ufunc__: Callable[..., Any] = numpy_compat.array_ufunc  # numpy interop, as for MultiInterval (M16d)

    def __init__(self, value: Any, derivative: Any) -> None:
        part = derivative.parts[0] if isinstance(derivative, _Tangent) else derivative
        if not isinstance(value, _PART) or not isinstance(part, _PART):
            raise TypeError('a Dual is two MultiIntervals or two DecoratedIntervals')
        if isinstance(value, DecoratedInterval) != isinstance(part, DecoratedInterval):
            raise TypeError('a Dual is two MultiIntervals or two DecoratedIntervals, not one of each')
        object.__setattr__(self, '_value', value)
        object.__setattr__(self, '_derivative', derivative)

    @classmethod
    def variable(cls, x: Any) -> 'Dual':
        """the independent variable at `x` (a set, or a number as its point): derivative `[1]`"""
        if isinstance(x, Real) and not isinstance(x, bool):
            x = MultiInterval(x)
        if not isinstance(x, _PART):
            raise TypeError(f'expected a MultiInterval, a DecoratedInterval or a number, got {type(x).__name__}')
        return cls(x, _constant(x, 1))

    @classmethod
    def constant(cls, x: Any) -> 'Dual':
        """a constant at `x` (a set): derivative `[0]`"""
        if not isinstance(x, _PART):
            raise TypeError(f'expected a MultiInterval or a DecoratedInterval, got {type(x).__name__}')
        return cls(x, _constant(x, 0))

    @property
    def value(self) -> Any:
        return self._value

    @property
    def derivative(self) -> Any:
        d = self._derivative
        if isinstance(d, _Tangent):
            if not d.owner.done and len(d.parts) > 1:
                raise _refuse(d.owner)
            return d.parts[0]  # a plain pass's one, or of a Dual kept past its gradient x_1's, the first of n passes'
        return d

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f'{type(self).__name__} is immutable')

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f'{type(self).__name__} is immutable')

    def __reduce__(self) -> Tuple[Any, ...]:  # pickle: the immutability guard refuses the default state restore
        return type(self), (self._value, self.derivative)

    def __copy__(self) -> 'Dual':
        return self  # immutable; a new one would have no owner

    def __deepcopy__(self, memo: Any) -> 'Dual':
        return self

    def __eq__(self, other: object) -> bool:
        """equal parts, equal Duals (a MultiInterval and an OutwardMultiInterval part compare as they do alone)"""
        if not isinstance(other, Dual):
            return NotImplemented
        return self._value == other._value and self.derivative == other.derivative

    def __hash__(self) -> int:
        return hash((self._value, self.derivative))

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._value!r}, {self.derivative!r})'

    def __str__(self) -> str:
        return f'{self._value} d {self.derivative}'

    def _carried(self) -> Any:
        """what this module's chain rules read: a running pass's tangent, or, for a Dual kept past its pass, the one
        derivative the public `derivative` gives (so Duals kept from two finished passes combine)"""
        d = self._derivative
        return d.parts[0] if isinstance(d, _Tangent) and d.owner.done else d

    def _coerce(self, other: Any) -> 'Dual':
        """a Dual as it is; a number or a bare set as a constant; else NotImplemented"""
        if isinstance(other, Dual):
            return other
        if isinstance(other, Real) and not isinstance(other, bool):
            return Dual(_constant(self._value, other), _constant(self._value, 0))
        if isinstance(other, _PART):
            return Dual.constant(other)
        return NotImplemented

    def _chain(self, value: Any, factor: Any) -> 'Dual':
        """a function of self: `value`, and the derivative `factor * self'`"""
        return Dual(value, _times(factor, self._carried(), self._value))

    # ARITHMETIC

    def __add__(self, other: Any) -> 'Dual':
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        du, dv = _pair(self, other)
        return Dual(self._value + other._value, du + dv)

    __radd__ = __add__

    def __sub__(self, other: Any) -> 'Dual':
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        du, dv = _pair(self, other)
        return Dual(self._value - other._value, du - dv)

    def __rsub__(self, other: Any) -> 'Dual':
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        return other - self

    def __mul__(self, other: Any) -> 'Dual':
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        du, dv = _pair(self, other)
        d = du * other._value + self._value * dv
        if any(_set(v).cuts == _ZERO and not isinstance(dv, _Tangent) and _set(dv).cuts == _ZERO
               for v, dv in ((self._value, du), (other._value, dv))):
            d = _times_zero(d)
        return Dual(self._value * other._value, d)

    __rmul__ = __mul__

    def __truediv__(self, other: Any) -> 'Dual':
        """`(u / v)' = (u' v - u v') / v ** 2`, the square a pown, so `1 / x` gives `-1 / x ** 2`,
        never positive (the form `(u' - (u / v) v') / v` loses the sign across a pole). by a constant it is
        `u' / v`, and where the square or a product leaves the doubles, the other form on each side of 0 by
        itself (`_quotient_rule`)"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        du, dv = _pair(self, other)
        q = self._value / other._value
        return Dual(q, _quotient_rule(self._value, other._value, q, du, dv))

    def __rtruediv__(self, other: Any) -> 'Dual':
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        return other / self

    def reciprocal(self) -> 'Dual':
        """`(1 / u)' = -u' / u ** 2`; where the square leaves the doubles, `-u' / u / u` on each side of 0"""
        u, r = self._value, self._value.reciprocal()
        if _in_range((u, u)):
            return self._chain(r, -1 / u ** 2)
        du = self._carried()
        return Dual(r, _by_sides(u, lambda u: -du / u / u))

    def __neg__(self) -> 'Dual':
        return Dual(-self._value, -self._carried())

    def __pos__(self) -> 'Dual':
        return self

    def __abs__(self) -> 'Dual':
        """`abs(u)' = sign(u) u'`: at `u = 0` the value 0, which is no derivative (see the module)"""
        return self._chain(abs(self._value), self._value.sign())

    def __pow__(self, exponent: Any, modulo: Any = None) -> 'Dual':
        """
        a number exponent `r`: `r u ** (r - 1) u'`, the power as `MultiInterval.__pow__` reads it
        (pown for an integral `r`, else pow, whose domain drops `u < 0`); `u ** 0` is the constant 1.
        `r - 1` is never computed in r's own arithmetic, which rounds to nearest (`2.0 ** 60 - 1` is
        `2.0 ** 60`, and a rounded `0.1 - 1` let an outward derivative miss its true value, M15): an
        integral `r` is the int `n`, so `n - 1` is exact, and any other `r` is a point set `e` of
        u's kind, so `e - 1` is the library's own subtraction, exact or outward (M16d, 2026-09-28).
        a `Dual` or set exponent `v`: `u ** v (v' log u + v u' / u)`, pow over `u > 0` (see `_pow`)
        """
        if modulo is not None or isinstance(exponent, bool):
            return NotImplemented
        if isinstance(exponent, Real):
            value = self._value ** exponent
            if _is_integral(exponent):
                n = int(exponent)  # type: ignore[call-overload]  # a foreign real, integral by `_is_integral`
                if n == 0:
                    return Dual(value, _constant(self._value, 0))
                return self._chain(value, _power_slope(self._value, n))
            return self._chain(value, _power_slope(self._value, _constant(self._value, exponent)))
        exponent = self._coerce(exponent)
        if exponent is NotImplemented:
            return NotImplemented
        return _pow(self, exponent)

    def __rpow__(self, base: Any) -> 'Dual':
        base = self._coerce(base)
        if base is NotImplemented:
            return NotImplemented
        return _pow(base, self)

    # ELEMENTARY FUNCTIONS: each is `_chain(f(u), f'(u))`, f' written with f(u) where that is shorter

    def sqrt(self) -> 'Dual':
        r = self._value.sqrt()
        return self._chain(r, 1 / (2 * r))

    def cbrt(self) -> 'Dual':
        r = self._value.cbrt()
        return self._chain(r, 1 / (3 * r ** 2))

    def rootn(self, n: int) -> 'Dual':
        u, r = self._value, self._value.rootn(n)  # the core checks n: any Integral but bool
        n = int(n)  # so `n - 1` is exact, never an int64 that wraps (M16d)
        if n < 0:
            # `r u' / (n u)`: `r ** (n - 1)` is out of the doubles for a tiny or huge u (at n = -1 it is `u ** 2`).
            # an even root has no value below 0, so a side `u <= 0` has no derivative, not one of the wrong sign at 0
            du = self._carried()

            def slope(u: Any) -> Any:
                return _times(u.rootn(n), du, u) / n / (0 if n % 2 == 0 and _set(u) and _set(u).sup <= 0 else u)
            return Dual(r, _by_sides(u, slope))
        if n <= 3:
            return self._chain(r, 1 / (n * r ** (n - 1)))
        if n % 2:
            return self._chain(r, _root_slope(abs(u), abs(r), n))
        return self._chain(r, _within(u, 0, math.inf, lambda u: _root_slope(u, r, n)))

    def exp(self) -> 'Dual':
        r = self._value.exp()
        return self._chain(r, r)

    def expm1(self) -> 'Dual':
        return self._chain(self._value.expm1(), self._value.exp())

    def exp2(self) -> 'Dual':
        """`2 ** u log 2`; past 1000 as `2 ** (u / 2) log 2 * 2 ** (u / 2)`, since `2 ** u` overflows first"""
        r, log2 = self._value.exp2(), _constant(self._value, 2).log()

        def near(u: Any) -> Any:
            return (r if u is self._value else u.exp2()) * log2

        def far(u: Any) -> Any:
            half = (u / 2).exp2()
            return half * log2 * half
        return self._chain(r, _by_magnitude(self._value, 1000.0, near, far, exact=True))

    def exp10(self) -> 'Dual':
        r = self._value.exp10()
        return self._chain(r, r * _constant(self._value, 10).log())

    def log(self, base: Any = None) -> 'Dual':
        """the natural log, or to a number `base`: `u' / (u log base)`"""
        u = self._value
        if base is None:
            return self._chain(u.log(), _within(u, 0, math.inf, lambda u: 1 / u))
        return self._chain(u.log(base), _within(u, 0, math.inf, lambda u: _over_log(u, base)))

    def log2(self) -> 'Dual':
        u = self._value
        return self._chain(u.log2(), _within(u, 0, math.inf, lambda u: 1 / (u * _constant(u, 2).log())))

    def log10(self) -> 'Dual':
        u = self._value
        return self._chain(u.log10(), _within(u, 0, math.inf, lambda u: _over_log(u, 10)))

    def log1p(self) -> 'Dual':
        return self._chain(self._value.log1p(), _within(self._value, -1, math.inf, lambda u: 1 / (1 + u)))

    def sin(self) -> 'Dual':
        return self._chain(self._value.sin(), self._value.cos())

    def cos(self) -> 'Dual':
        return self._chain(self._value.cos(), -self._value.sin())

    def tan(self) -> 'Dual':
        r = self._value.tan()
        return self._chain(r, 1 + r ** 2)

    def cot(self) -> 'Dual':
        r = self._value.cot()
        return self._chain(r, -(1 + r ** 2))

    def sec(self) -> 'Dual':
        r = self._value.sec()
        return self._chain(r, r * self._value.tan())

    def csc(self) -> 'Dual':
        r = self._value.csc()
        return self._chain(r, -(r * self._value.cot()))

    def asin(self) -> 'Dual':
        return self._chain(self._value.asin(), 1 / _one_minus_square(self._value).sqrt())

    def acos(self) -> 'Dual':
        return self._chain(self._value.acos(), -1 / _one_minus_square(self._value).sqrt())

    def atan(self) -> 'Dual':
        return self._chain(self._value.atan(), _reciprocal_one_plus_square(self._value))

    def acot(self) -> 'Dual':
        return self._chain(self._value.acot(), -_reciprocal_one_plus_square(self._value))

    def sinh(self) -> 'Dual':
        return self._chain(self._value.sinh(), self._value.cosh())

    def cosh(self) -> 'Dual':
        return self._chain(self._value.cosh(), self._value.sinh())

    def tanh(self) -> 'Dual':
        """`sech(u) ** 2`: `1 - tanh(u) ** 2` cancels, to 0 from about 19 on"""
        return self._chain(self._value.tanh(), self._value.sech() ** 2)

    def coth(self) -> 'Dual':
        """`-csch(u) ** 2`: `1 - coth(u) ** 2` cancels, as tanh's"""
        return self._chain(self._value.coth(), -self._value.csch() ** 2)

    def sech(self) -> 'Dual':
        r = self._value.sech()
        return self._chain(r, -(r * self._value.tanh()))

    def csch(self) -> 'Dual':
        r = self._value.csch()
        return self._chain(r, -(r * self._value.coth()))

    def asinh(self) -> 'Dual':
        """`1 / sqrt(u ** 2 + 1)`; where the square leaves the doubles, `1 / hypot(u, 1)`"""
        return self._chain(self._value.asinh(), _by_magnitude(self._value, _SQUARE, lambda u: 1 / (u ** 2 + 1).sqrt(),
                                                              lambda u: 1 / u.hypot(_constant(u, 1))))

    def acosh(self) -> 'Dual':
        """`1 / sqrt(u ** 2 - 1)`; where the square leaves the doubles, `1 / sqrt(u - 1) / sqrt(u + 1)`"""
        def factor(u: Any) -> Any:
            return _by_magnitude(u, _SQUARE, lambda u: 1 / (-_one_minus_square(u)).sqrt(),
                                 lambda u: 1 / (u - 1).sqrt() / (u + 1).sqrt())
        return self._chain(self._value.acosh(), _within(self._value, 1, math.inf, factor))

    def atanh(self) -> 'Dual':
        return self._chain(self._value.atanh(), _within(self._value, -1, 1, lambda u: 1 / _one_minus_square(u)))

    def acoth(self) -> 'Dual':
        """`1 / (1 - u ** 2)`; where the square leaves the doubles, `1 / (1 - u) / (1 + u)`"""
        def factor(u: Any) -> Any:
            return _by_magnitude(u, _SQUARE, lambda u: 1 / _one_minus_square(u), lambda u: 1 / (1 - u) / (1 + u))
        return self._chain(self._value.acoth(), _within(self._value, 1, -1, factor))


def _set(part: Any) -> Any:
    """a part's bare set"""
    return part.interval if isinstance(part, DecoratedInterval) else part


def _within(u: Any, lo: Any, hi: Any, factor: Callable[[Any], Any]) -> Any:
    """
    `factor(u)` for u's points in the closed domain `[lo, hi]` of an op, or off `(hi, lo)` where `hi < lo` (acoth's),
    trv if any was cut off (the op's value is trv there too): a formula such as `1 / u` for log has values past it
    """
    s = _set(u)
    if not s or (lo <= s.inf and s.sup <= hi):
        return factor(u)
    cls = type(s)
    inside = s & (cls(lo, hi) if lo <= hi else cls(-math.inf, hi) | cls(lo, math.inf))
    if inside == s:
        return factor(u)
    with silenced(IntervalWarning):  # the op's value over all of u has warned
        return factor(DecoratedInterval(inside, Decoration.TRV) if isinstance(u, DecoratedInterval) else inside)


def _one_minus_square(u: Any) -> Any:
    """
    `1 - u ** 2`. where a float end is near ±1 the rounded square would cancel, so there it is computed on the exact
    values of the ends and rounded once; what comes from an exact end stays exact
    """
    s = _set(u)
    if not any(is_float(cut.value) and 0.5 < abs(cut.value) < 2 for cut in s.cuts):
        return 1 - u ** 2
    if len(s.cuts) > 2:  # each piece by itself: an exact end of another one may be past the doubles
        return _join([_one_minus_square(_like(u, piece)) for piece in s.pieces])
    exact = 1 - type(s).from_cuts(exact_cuts(s.cuts)) ** 2
    rounded = exact + 0.0
    kept = {1 - cut.value ** 2 for cut in s.cuts if not is_float(cut.value)}
    if s.inf < 0 < s.sup:
        kept.add(1)  # at 0, inside
    if kept and len(exact.cuts) == len(rounded.cuts):
        cuts = [e if e.value in kept else r for e, r in zip(exact.cuts, rounded.cuts)]
        if all(a < b for a, b in zip(cuts, cuts[1:])):
            rounded = type(s).from_cuts(cuts)
    return DecoratedInterval(rounded, (1 - u ** 2).decoration) if isinstance(u, DecoratedInterval) else rounded


def _root_slope(u: Any, r: Any, n: int) -> Any:
    """
    `1 / (n u ** ((n - 1) / n))`, the derivative of the root `r` of `u >= 0`: `r ** (n - 1)` would have n - 1 times
    r's rounding error, one power of u has its own alone. where that power, or n times it, leaves the normal doubles,
    `1 / h / n / h` with h the power of half the exponent, on each piece by itself
    """
    e = Fraction(n - 1, n)
    power = u ** _constant(u, e)
    s, root = _set(power), _set(r)
    if any(cut.value and _exact(cut.value) for cut in root.cuts) and any(is_float(cut.value) for cut in s.cuts):
        # an exact end of the root beside a float one: the power of the two has rounded it
        exact = root ** (n - 1)
        if len(exact.cuts) == len(s.cuts) == len(root.cuts):
            cuts = [b if _exact(of.value) else a for of, a, b in zip(root.cuts, s.cuts, exact.cuts)]
            if all(a < b for a, b in zip(cuts, cuts[1:])):
                power = _like(power, type(s).from_cuts(cuts))
    product = n * power

    def kept(s: Any, small: float, large: float) -> bool:
        return all(cut.value == 0 or _exact(cut.value) or small <= cut.value <= large for cut in s.cuts)

    if kept(s, _SMALL, math.inf) and (kept(_set(product), 0, _LARGE) or is_infinite(_set(u).sup)):
        return 1 / product

    def halves(u: Any) -> Any:
        half = u ** _constant(u, e / 2)
        return 1 / half / n / half
    return _by_sides(u, halves)


def _over_log(u: Any, base: Any) -> Any:
    """
    `1 / (u log base)`, the derivative of the log to a base; `1 / u / log base` where that product leaves the doubles,
    for a u near the largest one or an exact u past it, and by a log below 1 for a small u
    """
    log = _constant(u, base).log()

    def product(u: Any) -> Any:
        return 1 / (u * log)

    def quotients(u: Any) -> Any:
        return 1 / u / log

    def large(u: Any) -> Any:
        return _by_magnitude(u, 2.0 ** 1000, product, quotients, exact=True)
    return _by_magnitude(u, 1.0, quotients, large, exact=True) if _magnitude(_set(log).sup) < 1 else large(u)


def _reciprocal_one_plus_square(u: Any) -> Any:
    """`1 / (1 + u ** 2)`; where the square leaves the doubles, `(1 / hypot(u, 1)) ** 2`"""
    return _by_magnitude(u, _SQUARE, lambda u: 1 / (1 + u ** 2), lambda u: (1 / u.hypot(_constant(u, 1))) ** 2)


def _by_magnitude(u: Any, bound: float, near: Callable[[Any], Any], far: Callable[[Any], Any],
                  exact: bool = False) -> Any:
    """
    `near(u)`, but `far` on the part of a piece past ±bound where the piece has a finite end there, which `near` would
    take out of the doubles: a float one, or any if `exact`. the two agree at `bound`, so they join there
    """
    def beyond(s: Any) -> bool:
        return any(abs(cut.value) > bound and not is_infinite(cut.value) and (exact or is_float(cut.value))
                   for cut in s.cuts)

    s = _set(u)
    if not beyond(s):
        return near(u)
    cls = type(s)
    parts = []
    for piece in s.pieces:
        if beyond(piece):
            parts += [(far, piece & cls(-math.inf, -bound)), (near, piece & cls(-bound, bound)),
                      (far, piece & cls(bound, math.inf))]
        else:
            parts.append((near, piece))
    return _join([f(_like(u, part)) for f, part in parts if part])


def _times(factor: Any, du: Any, *of: Any) -> Any:
    """
    `factor * du`, for the factor of an op at `of`. a zero du stays zero where the factor has overflowed: to nearest
    that is `[inf]`, and `inf * 0` has no value. where an operand is itself infinite it has none here either
    """
    if isinstance(du, _Tangent):
        return du._made(_times(factor, d, *of) for d in du.parts)
    if _set(du).cuts == _ZERO and any(is_infinite(cut.value) for cut in _set(factor).cuts) \
            and not any(is_infinite(cut.value) for u in of for cut in _set(u).cuts):
        if isinstance(du, DecoratedInterval):
            return DecoratedInterval(du.interval, min(du.decoration, factor.decoration))
        return du
    return factor * du


def _like(v: Any, part: Any) -> Any:
    """a part of v's set as v's kind, with v's decoration"""
    return DecoratedInterval(part, v.decoration) if isinstance(v, DecoratedInterval) else part


def _by_sides(v: Any, slope: Callable[[Any], Any]) -> Any:
    """
    `slope(v)`, taken on each piece of v, and on each side of 0, by itself and joined, for a slope that names v
    twice, as `(1 / v) / v`: over `[-1, 1]` at once the two would take opposite signs, and over `{ [1] , [3] }`
    different pieces. a piece across 0 is split into two that both hold it, so 0 gives each side its own limit,
    and its decoration trv
    """
    s = _set(v)
    if len(s.cuts) <= 2 and not (s and s.inf < 0 < s.sup):
        return slope(v)
    cls = type(s)
    parts = [_like(v, p) for piece in s.pieces for p in
             ((piece & cls(-math.inf, 0), piece & cls(0, math.inf)) if piece.inf < 0 < piece.sup else (piece,))]
    with silenced(IntervalWarning):  # the value over all of v has warned
        slopes = [slope(p) for p in parts]
    if isinstance(slopes[0], _Tangent):
        return slopes[0]._made(_join(ds) for ds in zip(*(d.parts for d in slopes)))
    return _join(slopes)


def _join(sets: Any) -> Any:
    """the union of the sets; of decorated ones, with the worst decoration"""
    if isinstance(sets[0], DecoratedInterval):
        return DecoratedInterval(_join([s.interval for s in sets]), min(s.decoration for s in sets))
    return sets[0].union(*sets[1:])


def _quotient_rule(u: Any, v: Any, q: Any, du: Any, dv: Any) -> Any:
    """
    the derivative of `q = u / v`: `(du v - u dv) / v ** 2`, or `(du - q dv) / v` by sides of 0 (`_by_sides`)
    where a product or the square may leave the doubles. there the second is a subset of the first, but has more
    rounding error where the difference cancels (`(x + 1) / x` at a large x), so it is not used everywhere. for a
    constant v it is `du / v`, with v named once, so on all of v at once
    """
    if isinstance(du, _Tangent) or isinstance(dv, _Tangent):
        like = du if isinstance(du, _Tangent) else dv
        return like._made((_quotient_rule(u, v, q, a, b) for a, b in zip(like._with(du), like._with(dv))), dv)

    if _set(dv).cuts == _ZERO:
        return (du - u * dv) / v  # `u dv` is 0, but empty or trv where u is infinite, as in `u * v`
    if _in_range((v, v), (du, v), (u, dv)):
        return (du * v - u * dv) / v ** 2

    def slope(v: Any) -> Any:
        q = u / v
        # an end of q that is infinite, 0.0 or subnormal may be lost to the range: `u dv / v` is the same set
        kept = all(not isinstance(cut.value, float) or _SMALL <= abs(cut.value) < math.inf for cut in _set(q).cuts)
        return (du - (q * dv if kept else u * dv / v)) / v
    return _by_sides(v, slope)


def _in_range(*products: Tuple[Any, ...], over: Any = None) -> bool:
    """whether the ends of each product of sets, nonzero and finite ones, stay well inside the normal doubles, and
    those of each product divided by the set `over`. by the factors' ends: a 0.0 or inf in the product itself may be
    exact or lost to the range"""
    ends = [] if over is None else [max(_magnitude(cut.value), 5e-324) for cut in _set(over).cuts
                                    if cut.value != 0 and not is_infinite(cut.value)]
    small, large = min(ends, default=1.0), max(ends, default=1.0)
    for factors in products:
        least = most = 1.0
        for s in factors:
            ends = [_magnitude(cut.value) for cut in _set(s).cuts if cut.value != 0 and not is_infinite(cut.value)]
            if ends:
                least, most = least * min(ends), most * max(ends)
        if min(least, least / large) < _SMALL or max(most, most / small) > _LARGE:
            return False
    return True


def _exact(v: Any) -> bool:
    """whether an end is a finite int or Fraction (an inf may be a float lost to the range)"""
    return not is_float(v) and not is_infinite(v)


def _magnitude(v: Any) -> float:
    """`abs(v)` as a float, inf past the doubles"""
    try:
        return abs(float(v))
    except OverflowError:
        return math.inf


def _log2(v: Any) -> float:
    """`abs(log2 abs(v))`, roughly, of a number of any size; 0 for 0 and ±inf"""
    if v == 0 or is_infinite(v):
        return 0.0
    if is_float(v):
        return abs(math.log2(abs(v)))
    return abs(math.log2(abs(v.numerator)) - math.log2(v.denominator))


def _load(u: Any, v: Any, exact: bool = True) -> float:
    """about the most `abs(log2(u ** v))` is at the ends of u and v (v a number too): past 1000 the power may leave
    the doubles. without `exact`, only u's float ends count"""
    exponents = [_magnitude(cut.value) for cut in _set(v).cuts if not is_infinite(cut.value)] \
        if isinstance(v, _PART) else [_magnitude(v)]
    return max((_log2(cut.value) for cut in _set(u).cuts if exact or is_float(cut.value)), default=0.0) \
        * max(exponents, default=0.0)


def _normal(power: Any) -> bool:
    """whether every end of a power is exact or well inside the normal doubles, so none was lost to the range"""
    return all(_SMALL <= _magnitude(cut.value) <= _LARGE or (cut.value != 0 and _exact(cut.value))
               for cut in _set(power).cuts)


def _less_one(u: Any, v: Any) -> Any:
    """`v - 1` for an exponent of u: exact where its rounding, times `log u`, would be some ulps of the power"""
    w = v - 1
    if all(0.5 <= cut.value <= 2 ** 53 for cut in _set(v).cuts) or _load(u, w) <= 4:  # in floats `v - 1` is exact there
        return w
    exact = _like(v, type(_set(v)).from_cuts(exact_cuts(_set(v).cuts))) - 1
    return w if w == exact else exact


def _scaled_power(u: Any, v: Any, power: Any, exponent: Callable[[Any], Any], factor: Callable[[Any, Any], Any],
                  exact: bool = True) -> Any:
    """
    `factor(u, v) * power` for `power = u ** exponent(v)`. where the power leaves the doubles, though times the factor
    it may not, it is taken as two powers of half the exponent with the factor between them, on each piece and side of
    0 by itself. without `exact`, an exact end's power is exact, whatever its size
    """
    def fits(u: Any, v: Any, power: Any) -> bool:
        return _load(u, exponent(v), exact) <= 1000 or _normal(power)

    def part(u: Any, v: Any) -> Any:
        w = exponent(v)
        power = u ** w
        if fits(u, v, power):
            return factor(u, v) * power
        half, rest = (w // 2, w - w // 2) if isinstance(w, int) else (w / 2, w / 2)
        return u ** half * factor(u, v) * u ** rest

    if fits(u, v, power):
        return factor(u, v) * power
    return _by_sides(u, lambda u: part(u, v) if isinstance(v, int) else _by_sides(v, lambda v: part(u, v)))


def _power_slope(u: Any, v: Any) -> Any:
    """`v u ** (v - 1)`, the derivative of `u ** v` by u: v an int (pown) or a set of u's kind (pow)"""
    if isinstance(v, int):
        return _scaled_power(u, v, u ** (v - 1), lambda v: v - 1, lambda u, v: v, exact=False)
    line = 1 in _set(v) and 0 in _set(u)  # `0 ** 0` has no value, so the slope at 0 lacks the 1 of `u ** 1`
    # a float v's exact `v - 1` can pass the exact-result limit, which is no news of a float result
    quiet = [PowerLimitWarning] if any(is_float(cut.value) for cut in _set(v).cuts) else []
    with silenced(*quiet, *[EmptySetPropagationWarning] if line else []):
        slope = _scaled_power(u, v, u ** _less_one(u, v), lambda v: _less_one(u, v), lambda u, v: v)
    return _join([slope, _constant(u, 1)]) if line else slope


def _exponent_slope(u: Any, v: Any, value: Any) -> Any:
    """`u ** v log u`, the derivative of `value = u ** v` by v"""
    return _scaled_power(u, v, value, lambda v: v, lambda u, v: u.log())


def _pow(base: Dual, exponent: Dual) -> Dual:
    """
    `u ** v`, pow: `(u ** v)' = u ** v (v' log u + v u' / u)`, or the simpler `v u ** (v - 1) u'` for a constant v and
    `u ** v log u v'` for a constant u, and the sum of those two where `v u' / u` may leave the doubles
    """
    du, dv = _pair(base, exponent)
    u, v = base._value, exponent._value
    value = u ** v

    @lru_cache(None)  # each once, for all the parts of a tangent
    def by_base() -> Any:
        with silenced(DomainClippedWarning):  # u = 0, in the domain of the value, not of its derivative
            return _power_slope(u, v)

    @lru_cache(None)
    def by_exponent() -> Any:
        return _exponent_slope(u, v, value)

    @lru_cache(None)
    def log() -> Any:
        return u.log()

    def rule(du: Any, dv: Any) -> Any:
        if _set(dv).cuts == _ZERO:
            return _times(by_base(), du, u, v)
        if _set(du).cuts == _ZERO:
            return _times(by_exponent(), dv, u, v)
        if not _in_range((v, du), over=u):
            return by_exponent() * dv + by_base() * du
        return _scaled_power(u, v, value, lambda v: v,
                             lambda x, v: dv * (log() if x is u else x.log()) + v * du / x)

    if not isinstance(du, _Tangent) and not isinstance(dv, _Tangent):
        return Dual(value, rule(du, dv))
    like = du if isinstance(du, _Tangent) else dv
    return Dual(value, like._made((rule(a, b) for a, b in zip(like._with(du), like._with(dv))), dv))


def _plain_pass(F: Callable[..., Any], box: Tuple[Any, ...], j: int) -> Tuple[Any, _Pass]:
    """`F(c_1, ..., Dual.variable(x_j), ..., c_n)` with `c_k = Dual.constant(x_k)`, and the pass, now over, that the
    variable's derivative belonged to"""
    run = _Pass()
    try:
        return F(*(Dual(c, _Tangent((_constant(c, 1),), run)) if k == j else Dual.constant(c)
                   for k, c in enumerate(box))), run
    finally:
        run.done = True


def _result(y: Dual, run: _Pass) -> Any:
    """the derivative of an output of the plain pass `run`, now over"""
    d = y._carried()
    return _by_another(d, run) if isinstance(d, _Tangent) else d


def derivative(f: Callable[..., Any], x: Any) -> Any:
    """
    `f'` over `x` (a set or a number): `f(Dual.variable(x)).derivative`, the set that encloses the
    derivative's values where every op of f is differentiable (see the module docstring); `[0]` if `f` returns a number.
    inside another derivative's `f`, its own `f` may not use that one's `Dual`: a `NestedDerivativeError`
    ("derivatives do not nest", there)
    """
    variable = Dual.variable(x)
    y, run = _plain_pass(f, (variable.value,), 0)
    if isinstance(y, Real) and not isinstance(y, bool):
        return _constant(variable.value, 0)
    if not isinstance(y, Dual):
        raise TypeError(f'f returned {type(y).__name__}, not a Dual or a number')
    return _result(y, run)


# SEVERAL VARIABLES (M16): a gradient or a jacobian is one pass, its Duals carrying the n derivatives side by side
# (IV-65), or n passes, pass j with x_j the variable, where F looks at a derivative

def _box(xs: Any) -> Tuple[Any, ...]:
    """xs as n sets of one kind: a number is a point of the first set's kind (a `MultiInterval` if
    every entry is a number); a bare set beside a decorated one is refused here, up front, since `f`
    need not combine the two (a `lambda x, y: x` would never meet the bare `y`)"""
    if not isinstance(xs, (list, tuple)):
        raise TypeError(f'xs is a list or a tuple of sets or numbers, got {type(xs).__name__}')
    if not xs:
        raise ValueError('xs needs at least one variable')
    for x in xs:
        if not isinstance(x, _PART) and not (isinstance(x, Real) and not isinstance(x, bool)):
            raise TypeError(f'expected a MultiInterval, a DecoratedInterval or a number, got {type(x).__name__}')
    sets = [x for x in xs if isinstance(x, _PART)]
    if len({isinstance(x, DecoratedInterval) for x in sets}) > 1:
        raise TypeError('xs is MultiIntervals or DecoratedIntervals, not one of each')
    like = sets[0] if sets else MultiInterval(0)
    return tuple(x if isinstance(x, _PART) else _constant(like, x) for x in xs)


def _rows(F: Callable[..., Any], box: Any, outputs: Callable[[Any], Any]) -> Tuple[List[Tuple[Any, ...]], List[Any]]:
    """
    F's outputs over the box (n sets of one kind), each as the tuple of its n partials, and every value
    computed for them. `outputs(ys)` reads what F returned as a sequence, each a `Dual` or a number, or raises;
    a number's partials are None. one pass for n > 1, and the n plain passes where that one was refused:
    decided by the pass's flag alone, so an exception of F's own is raised as it is, from the one call
    """
    n = len(box)
    if n > 1:
        run = _Pass()
        try:
            ys = outputs(F(*(Dual(c, _Tangent((_constant(c, int(j == k)) for j in range(n)), run))
                             for k, c in enumerate(box))))
            rows = [_partials(y, n, run) for y in ys]
            if not run.refused:  # F may have looked and gone on
                return rows, _values(ys)
        except Exception as e:
            if not run.refused:
                raise
            if isinstance(e, _OnePassRefused) and e.owner is not run and not e.owner.done:
                raise  # an outer pass is void too: no use to answer this one for it
        finally:
            run.done = True
    columns: List[List[Any]] = []
    values: List[Any] = []
    for j in range(n):
        out, run = _plain_pass(F, box, j)
        ys = outputs(out)
        columns.append([_result(y, run) if isinstance(y, Dual) else None for y in ys])
        values.extend(_values(ys))
    if len({len(column) for column in columns}) > 1:
        raise ValueError('F returned sequences of different lengths')
    return list(zip(*columns)), values


def _partials(y: Any, n: int, run: _Pass) -> Tuple[Any, ...]:
    """an output of the one pass `run` as its n partials: a constant Dual's one set (`_by_another`'s for a Dual of
    an outer pass), or a number's None, n times"""
    d = y._carried() if isinstance(y, Dual) else None
    if not isinstance(d, _Tangent):
        return (d,) * n
    return d.parts if d.owner is run else (_by_another(d, run),) * n


def _values(ys: Any) -> List[Any]:
    return [y.value for y in ys if isinstance(y, Dual)]


def _checked(ys: Any) -> Any:
    """F's outputs, each a Dual or a number"""
    for y in ys:
        if not isinstance(y, Dual) and (isinstance(y, bool) or not isinstance(y, Real)):
            raise TypeError(f'f returned {type(y).__name__}, not a Dual or a number')
    return ys


def _partial_rows(F: Callable[..., Any], xs: Any, outputs: Callable[[Any], Any]) -> Tuple[Tuple[Any, ...], ...]:
    """the jacobian's rows over the box xs, a number's partials `[0]`"""
    box = _box(xs)
    rows, _ = _rows(F, box, lambda ys: _checked(outputs(ys)))
    return tuple(tuple(_constant(x, 0) if d is None else d for x, d in zip(box, row)) for row in rows)


def _sequence(ys: Any) -> Any:
    if not isinstance(ys, (list, tuple)):
        raise TypeError(f'F returned {type(ys).__name__}, not a list or a tuple of Duals or numbers')
    return ys


def gradient(f: Callable[..., Any], xs: Any) -> Tuple[Any, ...]:
    """
    `(∂f/∂x_1, ..., ∂f/∂x_n)` over the box `xs` (a list or a tuple of n sets or numbers, every set
    bare or every set decorated): one pass of `f`, on Duals that carry the n derivatives side by side,
    each computed as if alone: partial j is the derivative of `f(c_1, ..., Dual.variable(x_j), ...,
    c_n)` with `c_k = Dual.constant(x_k)`. an `f` that looks at a Dual's derivative (reads
    `.derivative`, prints, hashes, pickles or compares the Dual) gets those n calls instead, after a first
    one that is thrown away; one that uses the Dual inside another gradient's function raises
    `NestedDerivativeError` ("derivatives do not nest" in the module docstring). `f` takes n
    positional arguments and returns a `Dual` or a number (a constant, whose partials are `[0]`). at
    n == 1 it is `(derivative(f, x),)`, the same pass

    decorated, the entries carry the C¹ proof of `derivative`, now in n variables and relative to
    the box: a value and every partial dac or better say every op, and every op of its chain rule's
    formula, was defined and continuous on the box, so `f` is C¹ on the box relative to the box (the
    multivariate chain rule is the same products). that is what the mean value theorem on the box
    needs, one-sided at its faces; it says nothing outside the box (`x ** 1.5` over `[0, 1]` is com,
    with no point below 0 in its domain, and `abs` over the point `[0]` has a dac derivative)

    >>> from multiinterval import MultiInterval as M
    >>> [str(d) for d in gradient(lambda x, y: x * y.sin(), [M(1, 2), 0])]
    ['[0]', '[1, 2]']
    """
    return _partial_rows(f, xs, lambda y: (y,))[0]


def jacobian(F: Callable[..., Any], xs: Any) -> Tuple[Any, ...]:
    """
    the jacobian of `F` over the box `xs`, as rows: `jacobian(F, xs)[i][j]` is `∂F_i/∂x_j` (see
    `gradient`; the same one pass, giving every column of every row). `F` takes n positional
    arguments and returns a list or a tuple of m `Dual`s or numbers; the jacobian is m x n

    >>> from multiinterval import MultiInterval as M
    >>> for row in jacobian(lambda x, y: (x * y, x - y ** 2), [2, 3]):
    ...     print(*row)
    [3] [2]
    [1] [-6]
    """
    return _partial_rows(F, xs, _sequence)
