"""
forward-mode automatic differentiation over sets (H3, the solver stack's first part): `Dual`, a value
and its derivative, each a set

`Dual.variable(x)` seeds the derivative with `[1]`; then every op on a `Dual` computes the op's set on
the value and the chain rule's set on the derivative, with the library's own arithmetic. so for `f`
written with `+ - * / **`, `abs` and the elementary functions of one argument (no `atan2` or `hypot`), `f(Dual.variable(X)).derivative`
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

derivatives nest, to any depth: the function of a `derivative` (or `gradient`, `jacobian`) may use the `Dual` of an
outer one that is still running, and may be taken at it. `derivative(lambda x: x * derivative(lambda y: x + y, 1), 1)` is
`[1]`, and `derivative(lambda x: derivative(lambda y: y ** 3, x), 2)` the second derivative `[12]`. each run has its own
variable: an op on Duals of two runs is one of the run that began last, to which the other `Dual` is a constant whose
own derivative is carried along. so an inner derivative that used the outer `Dual`, or was taken at one, is itself a
`Dual` of the outer run, and its variable's `value` is one; where every op, and every op of the chain rules' formulas
(of the inner derivative's own chain rule too, for the outer one), is differentiable, it encloses, and the decorations
prove, as above. an op whose derivative has a kink has none there for the outer one: the second derivative of `abs` at 0
is the empty set, trv. where the inner function is undefined its derivative is trv, whatever it names.

an inner derivative at a number is at a point of the kind of what it runs in (class, and decorated or not), whether it uses
that `Dual` or not: in the function of a derivative over an `OutwardMultiInterval`, or of `newton` or `solve`, it encloses,
and over a `DecoratedInterval` it is decorated. by itself it is at a `MultiInterval`, which computes floats to nearest. so
it is in a thread that the function starts, if it does not use the outer `Dual`, unless the thread runs in a copy of the
context (`contextvars.copy_context().run`), and so is one at a `MultiInterval` that is named: `derivative(g, MultiInterval(1))`

a function may be memoised (`functools.lru_cache`): while a derivative runs, its `Dual`s equal no others, so one is not
answered with another's. (but a cache takes a set of a `MultiInterval` for the same `OutwardMultiInterval`, which are equal,
and a number for itself wherever the function is called, so what was computed to nearest for the one is not enclosed for
the other: do not call one memoised function with both. `lru_cache(None, typed=True)` keeps the two classes apart, but
not plain numbers used with both.) it computes again in each derivative: the results of one are no use to the next.
a memoised function that makes its `Dual` by hand (an own chain rule) and is called with a constant `Dual` gives a constant
if its derivative is `[0]` (outside the domain it is not) and nothing of the `Dual`s of that derivative, or of those
outside it, was read before. else it can not be told from an own `x ** 3` at 0, whose derivative is `[0]` too, and used
again in a later derivative, or in the same `gradient`, `jacobian`, `newton` or `solve` (they can call the function more
than once), it raises: do not memoise such a rule, or take the `.value` of what it gives for a constant

a process or an `asyncio` task that is started inside a derivative keeps its kind: an inner derivative at a number there is
at a point of the outer one's class, also once that one is over (when a kept `Dual` may be used in the task again, if no
other derivative runs in it)

what does not nest raises `NestedDerivativeError`, a `TypeError`:

* `newton` or `solve` whose function uses an outer `Dual`: its zeros move with that variable, and a `Root` does not say
  how. their functions may have derivatives inside, which may use their arguments
* a `Dual(value, derivative)` made by hand in an inner function where a derivative of an outer `Dual` has been read
  too, so that it may be of either. (an own chain rule on the inner variable alone is right. one that knows no Duals of
  Duals, as it takes `float(x.value.inf)`, fails at an outer `Dual`)
* returning the `Dual` of a derivative that is still running in another thread
* a `Dual` kept from a derivative that is over (an inner one's too, while the outer one runs), in the function of a later
  one or of `newton` or `solve`, or as the point of one: it varies with a variable that is no more. a cache keyed by
  `x.value` that stores `Dual`s gives such ones. use its `.value` where a constant is meant. where no derivative runs it
  may be read and computed with

one use is wrong and not seen, since a bare set does not say where it came from: an outer `x.value` in the inner function
gives the right inner derivative, but its dependence on x is lost (`x * derivative(lambda y: x.value * y, 1)` is x * x,
and its derivative at 1 comes out as `[1]`, not 2), so `newton` or `solve` over such a function can lose zeros. so does an
outer `x.derivative` that is not made into a `Dual`. nor is a cache of `Dual`s keyed by `x.value` seen within one `gradient`,
`jacobian` or `solve`, where a variable is answered with the `Dual` of another one that has the same value: the gradient is
wrong, and `solve` can lose a zero. and a `Dual` that was pickled in one derivative and is loaded in another counts as made
by hand there, so as one of its variable

a `Dual` made by hand outside (`Dual.variable(x)`) is a constant to a later derivative, and `Dual`s made by hand where no
derivative runs count as of one variable

to nearest, a step that leaves the doubles can make a derivative wrong (D-154); an `OutwardMultiInterval` encloses it.
a derivative that underflows to 0.0 counts as zero, also times a factor that has overflowed:
`(1000 + x * 1e-200 * 1e-200).exp()` at 1.0 has the derivative `[0.0]`, though it is 1e-400 times a number past the
doubles, about 2e34. a first derivative can come out infinite where the true one is a double: `t * (t * 1e200).log()` at
1e200 gives `[inf]`, the true value about 923. in nested derivatives (the second, third and so on) with factors above
about 1e154, one can come out empty, infinite or of the wrong sign where the true value is a double.

`derivative`, `gradient` and `jacobian` may warn `IndeterminateResultWarning`, once per outermost call, in two cases: a
float 0.0 derivative was kept beside an overflowed factor (also where the 0.0 was exact all along, as that of
`x * 1.0 - x`), and a nested derivative came out infinite after an overflow (also where the true value is past the
doubles). the known misses: an overflow in an op with a pole, on an operand that holds 0; a power with a set or a `Dual`
as its exponent that itself overflows (`1e200 ** (2 + x * 1e-200 * 1e-200)` at 1.0 is `[0.0]`, truly about 460); some
zeros kept inside nested derivatives; an infinite first derivative; an empty one, which often has the warning of the op
that emptied it but not always (the second derivative of `(1 / t).atan()` at 1e-200 is `{}` with none); ops on a `Dual`
by hand; and results too small for the doubles, which lose digits or are 0.0

a number or a bare interval in an op is a constant, with derivative `[0]`; a decorated `Dual` takes
numbers as constants (a `DecoratedInterval` refuses a bare `MultiInterval`, and so does this). `Dual.constant`
takes a set or a number. the function given to `newton` or `solve` writes a number bare: its own arithmetic with a
`Dual.constant` can raise a TypeError

>>> from multiinterval import MultiInterval as M
>>> x = Dual.variable(M(1, 2))
>>> y = x ** 2 - 3 * x                 # each set evaluated once: the value is not tight
>>> print(y.value, y.derivative)
[-5, 1] [-1, 1]
>>> print(derivative(lambda t: 1 / t, M(-1, 1)))   # -1/t**2 over both sides of the pole
[-inf, -1]
"""
import math
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from fractions import Fraction
from functools import lru_cache
from itertools import count
from itertools import repeat
from numbers import Real
from typing import Any
from typing import Callable
from typing import ContextManager
from typing import Iterator
from typing import List
from typing import Optional
from typing import Tuple

from multiinterval import numpy_compat
from multiinterval.applicator import WATCH
from multiinterval.applicator import naming
from multiinterval.applicator import silenced
from multiinterval.applicator import warn
from multiinterval.decorated import DecoratedInterval
from multiinterval.decorated import Decoration
from multiinterval.errors import DomainClippedWarning
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.errors import IntervalWarning
from multiinterval.errors import NestedDerivativeError
from multiinterval.errors import PowerLimitWarning
from multiinterval.multi_interval import MultiInterval
from multiinterval.multi_interval import OutwardMultiInterval
from multiinterval.multi_interval import _is_integral
from multiinterval.rounding import exact_cuts
from multiinterval.rounding import is_float
from multiinterval.rounding import is_infinite

_PART = (MultiInterval, DecoratedInterval)
_ZERO = MultiInterval(0).cuts
_SQUARE = 2.0 ** 500  # up to it `1 + u ** 2` stays in the doubles, and at it `u ** 2` is that sum to rounding
_SMALL, _LARGE = 2.0 ** -1021, 2.0 ** 1022  # a product between them has all its bits, and a sum of two is finite
_NORMAL, _MAX = 2.0 ** -1022, math.ldexp(1 - 2.0 ** -53, 1024)  # the least and the largest normal double


def _constant(like: Any, value: Any) -> Any:
    """`value` as a point of the same kind as `like`: its class, and decorated if it is (of a Dual, its sets' kind)"""
    while isinstance(like, Dual):
        like = like._value
    if isinstance(like, DecoratedInterval):
        return DecoratedInterval(type(like.interval)(value))
    return type(like)(value)


_clock = count(1)  # numbers the runs in the order they began, an outer one before those inside it (`next` is atomic)


class _OnePassRefused(TypeError):
    """a derivative of a running one-pass jacobian was looked at: the pass is void, and its caller, which finds the
    pass's flag set whatever became of this exception, runs the n plain passes instead"""

    def __init__(self, owner: '_Pass') -> None:
        super().__init__('a derivative of a gradient or a jacobian that is still running')
        self.owner = owner


class _OfNumbers:
    """
    of a derivative at numbers. they are points of the kind of what it runs in (`_NUMBERS`), and where its function meets
    an outer `Dual` of another kind all the same, as in a helper thread, which does not know what it runs in, `kind`
    is set to that one's set, the call is void whatever became of the `_KindRefused`, and it is made anew at points of
    that kind
    """
    __slots__ = ('kind',)

    def __init__(self) -> None:
        self.kind: Any = None


class _KindRefused(TypeError):
    """see `_OfNumbers`"""

    def __init__(self) -> None:
        super().__init__('a derivative at a number met an outer Dual of another kind')


class _Pass:
    """
    one run of `F`, with one derivative or n at once: the tag that tells its Duals from another run's. `began`, its
    place in the order of `_clock`; `outer`, the run it was started in (None: none in this thread or task); `done` when
    it is over. `refused` once `F` did what only n plain passes answer right (it is a flag, not just an exception, since
    `F` may swallow that). `closed`, a solver's: its function may not use an outer Dual. `mixed` once it met one, or if
    it runs at one. `read` once a derivative of its Duals was read as a bare set, `foreign` once one of another running
    pass was, inside this one: a Dual made by hand may be of either. `loose` for the tag of a Dual made by hand
    where no pass runs, which is one of its own, done from the start. `numbers`, see `_OfNumbers`: None unless it runs at
    numbers. `like` and `derived`, see `_NUMBERS`. `inside` if it runs in another function's call, or at a Dual.
    `dropped` once a Dual of it became a constant, see `_called`. `seen` once a part of one of its Duals was handed
    out, or in it one of a pass of another thread, see `_may_vary`
    """
    __slots__ = ('began', 'outer', 'refused', 'done', 'closed', 'mixed', 'read', 'foreign', 'loose', 'numbers', 'like', 'derived',
                 'inside', 'dropped', 'seen')

    def __init__(self, outer: Optional['_Pass'] = None, closed: bool = False, mixed: bool = False,
                 loose: bool = False, numbers: Optional[_OfNumbers] = None, like: Any = None) -> None:
        self.began = next(_clock)
        self.outer = outer
        self.closed = closed
        self.mixed = mixed
        self.numbers = numbers
        self.like = like
        self.done = self.loose = loose
        self.refused = self.read = self.foreign = self.derived = self.inside = self.dropped = self.seen = False


# the innermost pass running in this thread or task
_CURRENT: ContextVar[Optional[_Pass]] = ContextVar('multiinterval_derivative_pass', default=None)


class _Points:
    """a solver's call of its function at bare sets (`_at_points`)"""
    __slots__ = ('like', 'derived')

    def __init__(self, like: Any) -> None:
        self.like = like
        self.derived = False


# what the function running in this thread or task was called with: a pass, or a solver's points. a derivative at a number
# in it is at a point of the kind of `like`: decorated sets do not mix with bare ones, and what a `MultiInterval` computes to
# nearest is not enclosed for an `OutwardMultiInterval` outside. `derived` once a derivative has run in it
_NUMBERS: ContextVar[Any] = ContextVar('multiinterval_derivative_numbers', default=None)


class _Strays:
    """`last`, a new number for each pass that ran in nothing this module knows of: by itself, or in a helper thread of a
    solver's function, which is why the solver looks"""
    last = 0


def _kind(box: Any) -> Any:
    """the entry of the box whose kind a number beside them has: the first that is not to nearest"""
    for c in box:
        like = c
        while isinstance(like, Dual):
            like = like._value
        if type(like) is not MultiInterval and type(getattr(like, 'interval', None)) is not MultiInterval:
            return like
    return box[0]


def _point(x: Any) -> Any:
    """the number x as a point, for a derivative at it"""
    inside = _NUMBERS.get()
    return MultiInterval(x) if inside is None else _constant(inside.like, x)


def _set_or_point(x: Any, point: Callable[[Any], Any]) -> Any:
    """the argument of `Dual.variable` and `Dual.constant`: a set as it is, a number (no bool) as `point` of it"""
    if isinstance(x, Real) and not isinstance(x, bool):
        return point(x)
    if not isinstance(x, _PART):
        raise TypeError(f'expected a MultiInterval, a DecoratedInterval or a number, got {type(x).__name__}')
    return x


class _Helper(threading.local):
    """of a thread with no pass of its own: the running passes it has read a derivative of (`_owner_by_hand`)"""

    def __init__(self) -> None:
        self.read: List[_Pass] = []


_HELPER = _Helper()


@contextmanager
def _running(box: Any, closed: bool = False, numbers: Optional[_OfNumbers] = None) -> Iterator[_Pass]:
    """a new pass at the box, the current one inside the block and over after it"""
    inside = _NUMBERS.get()
    if any(isinstance(c, Dual) and c._is_left_over() for c in box):
        raise _left_over()
    run = _Pass(_CURRENT.get(), closed, any(isinstance(c, Dual) for c in box), numbers=numbers, like=_kind(box))
    if inside is None:
        _Strays.last = run.began
    else:
        inside.derived = True
    run.inside = run.mixed or inside is not None
    token, points = _CURRENT.set(run), _NUMBERS.set(run)
    try:
        yield run
    finally:
        run.done = True
        _CURRENT.reset(token)
        _NUMBERS.reset(points)


def _at_points(F: Callable[..., Any], box: Any) -> Tuple[Any, bool]:
    """
    what a solver's `F` gives at a box of bare sets, and whether it took a derivative. one in a helper thread of F's own is
    not known to be the solver's, and at a number would be to nearest: if one ran by itself anywhere in the process
    meanwhile, F's values are computed again as those of a pass, whose Duals it meets
    """
    points = _Points(box[0])
    token = _NUMBERS.set(points)
    strays = _Strays.last
    try:
        ys = F(*box)
    finally:
        _NUMBERS.reset(token)
    if _Strays.last != strays:
        ys = _values_by_duals(F, box)
        return ([_bare(y) for y in ys] if isinstance(ys, list) else _bare(ys)), True
    return ys, points.derived


def _bare(y: Any) -> Any:
    return y.interval if isinstance(y, DecoratedInterval) else y


def _values_by_duals(F: Callable[..., Any], box: Any) -> Any:
    """the decorated values of a solver's `F`, one or a sequence of them, at a box of bare sets: those of one pass"""
    box = tuple([DecoratedInterval(c) for c in box])
    with _running(box, closed=True) as run:
        ys = _called(F, _seeds(box, run, [(1,)] * len(box)), run)

    def value(y: Any) -> Any:
        return _parts(y, run)[0] if isinstance(y, Dual) else y
    return [value(y) for y in ys] if isinstance(ys, (list, tuple)) else value(ys)


def _is_defined(F: Callable[..., Any], box: Any) -> bool:
    """whether a solver's `F` is defined all over a box of bare sets, by its decorated values. where it takes derivatives
    its bare ones do not show it: the derivative of `x * y + x.sqrt()` by y is x, also below 0"""
    ys = _values_by_duals(F, box)
    return all(y.decoration >= Decoration.DEF for y in (ys if isinstance(ys, list) else [ys])
               if isinstance(y, DecoratedInterval))


class _Tangent:
    """
    the derivatives of one value, each a set of one kind (or a `Dual` of an outer pass, over such sets), and the pass
    they belong to: what a `Dual` that varies carries, one part in a plain pass, n in a gradient's or a jacobian's
    single one (IV-65). `+ - * /` and unary minus act on each part, with a set, a number or an outer `Dual` (the same for
    every part) or with another tangent of the same pass, part by part: exactly the ops of n passes with one seeded
    variable each, so exactly their sets and decorations, with the value computed once. one part beside n (a Dual made
    by hand in the pass) is the same for each. never handed out: only this module's chain rules meet one (as
    `Dual._derivative`). the public `Dual.derivative` refuses n parts while the pass runs. a tangent of another pass
    never meets this one (`_pair`). bit i of `live`: part i involves its variable, so is no 0 seed's (IV-92)
    """
    __slots__ = ('parts', 'owner', 'live')
    __array_ufunc__ = None  # a numpy scalar on the left defers to the reflected op, which gives each part its turn

    def __init__(self, parts: Any, owner: _Pass, live: int = -1) -> None:
        self.parts: Tuple[Any, ...] = tuple(parts)
        self.owner = owner
        self.live = live

    def _made(self, parts: Any, other: Any = None) -> '_Tangent':
        """the tangent an op makes of this one, and of `other` where that is a tangent too"""
        return _Tangent(parts, self.owner, self.live | other.live if isinstance(other, _Tangent) else self.live)

    def _beside(self, other: Any) -> Any:
        """the pairs of a part and `other`'s operand for it"""
        if not isinstance(other, _Tangent):
            return zip(self.parts, repeat(other))
        a, b = self.parts, other.parts
        if len(a) != len(b):
            a, b = a * len(b) if len(a) == 1 else a, b * len(a) if len(b) == 1 else b
        return zip(a, b)

    def __add__(self, other: Any) -> '_Tangent':
        return self._made([a + b for a, b in self._beside(other)], other)

    def __radd__(self, other: Any) -> '_Tangent':
        return self._made([b + a for a, b in self._beside(other)])

    def __sub__(self, other: Any) -> '_Tangent':
        return self._made([a - b for a, b in self._beside(other)], other)

    def __rsub__(self, other: Any) -> '_Tangent':
        return self._made([b - a for a, b in self._beside(other)])

    def __mul__(self, other: Any) -> '_Tangent':
        return self._made([a * b for a, b in self._beside(other)], other)

    def __rmul__(self, other: Any) -> '_Tangent':
        return self._made([b * a for a, b in self._beside(other)])

    def __truediv__(self, other: Any) -> '_Tangent':
        return self._made([a / b for a, b in self._beside(other)], other)

    def __rtruediv__(self, other: Any) -> '_Tangent':
        return self._made([b / a for a, b in self._beside(other)])

    def __neg__(self) -> '_Tangent':
        return self._made([-a for a in self.parts])


def _refuse(owner: _Pass) -> _OnePassRefused:
    """flags the pass and gives the exception to raise"""
    owner.refused = True
    return _OnePassRefused(owner)


def _pair(u: 'Dual', v: 'Dual') -> Tuple[Any, Any, Any, Any]:
    """the values and the derivatives `(u, u', v, v')` that the chain rule of an op on two Duals reads, both of one pass
    or a constant's (`_levels` for two passes)"""
    du, dv = u._derivative, v._derivative
    if isinstance(du, _Tangent) and isinstance(dv, _Tangent) and du.owner is not dv.owner:
        return _levels(u, du, v, dv)
    return u._value, du, v._value, dv


def _levels(u: 'Dual', du: _Tangent, v: 'Dual', dv: _Tangent) -> Tuple[Any, Any, Any, Any]:
    """
    `_pair` for Duals of two passes: the op is one of the inner pass, the one that began last, to which the other Dual,
    whole, is a constant. so the op's value, and its derivative by the inner variable, are Duals of the outer pass, or
    have such parts, and the library ops that the chain rule is made of carry the outer derivative along, at any depth
    """
    a, b = du.owner, dv.owner
    if (_is_over(a) or _is_over(b)) and (not a.done or not b.done or _is_running()):
        raise _left_over()
    if a.done and b.done and not _apart(a, b) and not _is_deep(u) and not _is_deep(v):
        # two that belong to no running pass: they count as of one variable, as Duals made by hand always have
        owner = b if b.loose or not a.loose else a
        return u._value, _Tangent(du.parts[:1], owner), v._value, _Tangent(dv.parts[:1], owner)
    if a.loose and not b.done and _is_of(a, b):
        return u._value, _Tangent(du.parts, b), v._value, dv
    if b.loose and not a.done and _is_of(b, a):
        return u._value, du, v._value, _Tangent(dv.parts, a)
    inner = a if a.began > b.began else b
    if inner.closed and not inner.done:
        raise _closed()
    _meets(inner, v if inner is a else u)
    if inner is a:
        return u._value, du, v, _constant(v, 0)
    return u, _constant(u, 0), v._value, dv


def _meets(inner: _Pass, other: 'Dual') -> None:
    """notes that a Dual of `inner` meets the outer `other`; raises where a pass at numbers has to take its kind"""
    owner = other._derivative.owner
    inner.mixed = True
    kind: Any = other
    while isinstance(kind, Dual):
        kind = kind._value
    if type(kind) is MultiInterval:
        return
    run: Optional[_Pass] = inner
    outermost = None
    while run is not None and run is not owner:
        if run.numbers is not None and _class_of(run.like) != _class_of(kind):
            outermost = run.numbers
        run = run.outer
    if outermost is not None:
        outermost.kind = kind
        raise _KindRefused


def _class_of(x: Any) -> Tuple[Any, Any]:
    """the class of a set, or a decorated one's and that of its interval"""
    return type(x), type(_bare(x))


def _apart(a: _Pass, b: _Pass) -> bool:
    """whether a pass running here began between those two"""
    first, last = sorted((a.began, b.began))
    run = _CURRENT.get()
    while run is not None:
        if first < run.began < last:
            return True
        run = run.outer
    return False


def _is_deep(u: 'Dual') -> bool:
    """whether a part of u is itself a Dual"""
    d = u._derivative
    return isinstance(u._value, Dual) or any(isinstance(p, Dual) for p in (d.parts if isinstance(d, _Tangent) else (d,)))


def _is_of(loose: _Pass, run: _Pass) -> bool:
    """whether a Dual made by hand where no pass runs is one of the running `run`: if it was made after `run` began, so in
    a helper thread, and `run` is the only one it can be of"""
    if loose.began < run.began:
        return False
    if run.outer is not None:
        raise _by_hand()
    return True


def _is_over(owner: _Pass) -> bool:
    """whether a Dual of `owner` is a leftover: of a derivative that is over, not one made by hand where none ran"""
    return owner.done and not owner.loose


def _is_running() -> bool:
    """whether a derivative or a solver runs here. a task started inside a derivative may outlive it"""
    run = _NUMBERS.get()
    while isinstance(run, _Pass) and run.done:
        run = run.outer
    return run is not None


def _running_here() -> Optional[_Pass]:
    """the innermost pass that runs in this thread or task"""
    run = _CURRENT.get()
    while run is not None and run.done:
        run = run.outer
    return run


def _left_over() -> NestedDerivativeError:
    return NestedDerivativeError(
        'a Dual kept from a derivative that is over was used in one that is running (or in newton or solve). it varies with '
        'the variable of the one that is over, and says nothing of this one: compute it again from the Dual that the function '
        'is given here (a cache keyed by `x.value` must not store Duals), or take its `.value` if a constant is meant')


def _closed() -> NestedDerivativeError:
    return NestedDerivativeError(
        'the function given to newton or solve used a Dual that is not one of its arguments (of a derivative outside, or '
        'made by hand): its zeros move with that variable, and a Root does not say how')


def _by_hand() -> NestedDerivativeError:
    return NestedDerivativeError(
        'a Dual made by hand inside an inner derivative, where a derivative of the outer Dual has been read too: it '
        'does not say which of the two it is of')


def _owner_by_hand(variable: bool = False) -> _Pass:
    """
    the pass that a Dual made by hand belongs to: the innermost one running here. its derivative is a bare set, made
    of a `Dual.derivative` that was read, so where one of an outer pass was read as well, inside this one or with
    none of this one's read, it can be that one's: an error. (a new `variable` is none's.) in a thread with no pass of
    its own, the one running pass whose derivative it has read; else a tag of its own
    """
    run = _running_here()
    if run is None:
        read = [owner for owner in _HELPER.read if not owner.done]
        return read[0] if len(read) == 1 else _Pass(loose=True)
    if not variable:
        if run.foreign:
            raise _by_hand()
        outer = run.outer
        while outer is not None and not run.read:
            if outer.read:
                raise _by_hand()
            outer = outer.outer
    return run


def _has_been_seen(d: Any) -> None:
    """notes that the parts of a Dual with the derivative `d` were handed out, if it varies with the variable of a running
    pass: a Dual made by hand from then on may be made of them, and vary too (`_may_vary`)"""
    if isinstance(d, _Tangent) and not d.owner.done:
        d.owner.seen = True
        run = _CURRENT.get()
        while run is not None and run is not d.owner:
            run = run.outer
        if run is None:  # of another thread: what is made of it here may be used there
            run = _CURRENT.get()
            while run is not None:
                run.seen = True
                run = run.outer


def _may_vary(run: Optional[_Pass]) -> bool:
    """whether a Dual made by hand in `run` with the derivative 0 may vary. an own rule for `x ** 3` gives that at 0; but
    where nothing of a Dual that varies was handed out yet, in `run` or those outside it, it is made of constants"""
    while run is not None:
        if run.seen:
            return True
        run = run.outer
    return False


def _has_been_read(owner: _Pass) -> None:
    """notes that a derivative of the running pass `owner` was handed out as a bare set"""
    owner.read = True
    run = _CURRENT.get()
    if run is None:
        _HELPER.read = [r for r in _HELPER.read if not r.done and r is not owner] + [owner]
    while run is not None and run is not owner:
        run.foreign = True
        run = run.outer


def _new(value: Any, derivative: Any) -> 'Dual':
    """a Dual of an op's results. a derivative that is no `_Tangent` is that of a constant, whose value is a set"""
    if isinstance(value, Dual) and not isinstance(value._derivative, _Tangent):
        value = _settled(value)
    if isinstance(derivative, _Tangent) and _is_over(derivative.owner) and _is_running():
        raise _left_over()
    y = object.__new__(Dual)
    object.__setattr__(y, '_value', value)
    object.__setattr__(y, '_derivative', derivative)
    return y


def _settled(d: Any) -> Any:
    """a constant Dual as its set, with the worse decoration of its two; anything else as it is"""
    if not isinstance(d, Dual) or isinstance(d._derivative, _Tangent):
        return d
    if isinstance(d._value, DecoratedInterval):
        return DecoratedInterval(d._value.interval, min(d._value.decoration, d._derivative.decoration))
    return d._value


def _times_zero(d: Any) -> Any:
    """the derivative of a Dual times the constant 0: a constant's, with no owner, where it is the same zero in each
    part. (a derivative that is zero otherwise, as `x ** 3` has at 0, keeps its owner: the function varies)"""
    if isinstance(d, _Tangent):
        parts = [_settled(part) for part in d.parts]
        if all(_is_zero(part) for part in parts) and len({
                (getattr(part, 'decoration', None), *(type(cut.value) for cut in _set(part).cuts)) for part in parts}) == 1:
            if _is_over(d.owner) and _is_running():
                raise _left_over()
            d.owner.dropped = True
            return parts[0]
    return d


def _worst(d: Any) -> Decoration:
    """the worst decoration in a decorated derivative, over all the parts of a Dual"""
    if isinstance(d, Dual):
        of = d._derivative
        return min(map(_worst, (d._value, *(of.parts if isinstance(of, _Tangent) else (of,)))))
    return d.decoration


def _derivative_of(name: str) -> ContextManager[None]:
    """the warnings of the arithmetic of a derivative rule are about `name`'s derivative (IV-102)"""
    return naming(f"{name}'s derivative")


class Dual:
    """
    a value and its derivative, each a `MultiInterval` (either class) or a `DecoratedInterval`, the
    two of one kind. immutable; the ops are `+ - * / **`, `abs`, `reciprocal` and the elementary functions of
    one argument (`log(base)` and `rootn(n)` too), each with its chain rule (see the module docstring). it has no
    `atan2`, `hypot`, `fma`, `minimum`, `maximum`, `%`, `//`, `sign` or rounding (`floor`, `round`, ...)
    """
    __slots__ = ('_value', '_derivative')
    _value: Any
    _derivative: Any
    __array_ufunc__: Callable[..., Any] = numpy_compat.array_ufunc  # numpy interop, as for MultiInterval (M16d)

    def __init__(self, value: Any, derivative: Any) -> None:
        self._set_parts(value, derivative, None)

    def _set_parts(self, value: Any, derivative: Any, owner: Optional[_Pass]) -> None:
        """a Dual made by hand; `owner`, its pass, or None for the one its derivative can be of (`_owner_by_hand`)"""
        sets = []
        for part in (value, derivative):
            while isinstance(part, Dual):
                part = part._value
            sets.append(part)
        if not isinstance(sets[0], _PART) or not isinstance(sets[1], _PART):
            raise TypeError('a Dual is two MultiIntervals or two DecoratedIntervals')
        if isinstance(sets[0], DecoratedInterval) != isinstance(sets[1], DecoratedInterval):
            raise TypeError('a Dual is two MultiIntervals or two DecoratedIntervals, not one of each')
        if owner is None:
            owner = _owner_by_hand()
        for part in (value, derivative):
            if isinstance(part, Dual) and not owner.loose and part._is_left_over():
                raise _left_over()
            # of an outer derivative it may be a Dual, as its parts are then
            if isinstance(part, Dual) and isinstance(part._derivative, _Tangent) and (
                    owner.loose or part._derivative.owner.began >= owner.began):
                raise NestedDerivativeError('a Dual is two MultiIntervals or two DecoratedIntervals, or Duals of a '
                                            'derivative outside the one it is made in')
        value, derivative = _settled(value), _settled(derivative)
        object.__setattr__(self, '_value', value)
        # where no pass runs one with the derivative 0 is a constant
        constant = _is_zero(derivative) and not isinstance(value, Dual) and (owner.loose or not _may_vary(owner))
        object.__setattr__(self, '_derivative', derivative if constant else _Tangent((derivative,), owner))

    @classmethod
    def variable(cls, x: Any) -> 'Dual':
        """the independent variable at `x` (a set, or a number as its point): derivative `[1]`"""
        x = _set_or_point(x, MultiInterval)
        y = object.__new__(cls)
        y._set_parts(x, _constant(x, 1), _owner_by_hand(variable=True))
        return y

    @classmethod
    def constant(cls, x: Any) -> 'Dual':
        """
        a constant at `x` (a set, or a number as its point): derivative `[0]`. inside a running derivative a
        number's point is of the kind of what that runs in (class, and decorated or not); by itself it is a
        `MultiInterval`, which a decorated `Dual` refuses. as an exponent it is a set, so pow, not pown (IV-99)
        """
        x = _set_or_point(x, _point)
        return _new(x, _constant(x, 0))

    @property
    def value(self) -> Any:
        """the value, a set"""
        _has_been_seen(self._derivative)
        return self._value

    @property
    def derivative(self) -> Any:
        """the derivative beside it, a set"""
        d = self._look()
        _has_been_seen(self._derivative)
        if isinstance(self._derivative, _Tangent) and not self._derivative.owner.done:
            _has_been_read(self._derivative.owner)
        return d

    def _look(self) -> Any:
        """the derivative, for what makes no Dual of it"""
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
        if self._is_left_over() and _is_running():  # the copy would be one of the running derivative
            raise _left_over()
        return type(self), (self._value, self.derivative)

    def __copy__(self) -> 'Dual':
        return self  # immutable, and it keeps its pass

    def __deepcopy__(self, memo: Any) -> 'Dual':
        return self

    def __eq__(self, other: object) -> bool:
        """equal parts, equal Duals (a MultiInterval and an OutwardMultiInterval part compare as they do alone). while a
        derivative runs, its Duals equal no others: a memoised function (`lru_cache`) would give one of another derivative"""
        if not isinstance(other, Dual):
            return NotImplemented
        if self._runs_in() is not other._runs_in():
            return False
        if self._is_left_over() is not other._is_left_over() and _is_running():
            return False  # a cache would give a leftover for a constant
        if self is not other:
            _has_been_seen(self._derivative)
        return self._value == other._value and self._look() == other._look()

    def _runs_in(self) -> Optional[_Pass]:
        """the running pass whose variable it varies with, or None"""
        d = self._derivative
        return d.owner if isinstance(d, _Tangent) and not d.owner.done else None

    def _is_left_over(self) -> bool:
        """whether it varies with the variable of a derivative that is over. a derivative of 0 does not say it is constant
        (`x ** 3` at 0): a constant is one that has no pass"""
        d = self._derivative
        return isinstance(d, _Tangent) and _is_over(d.owner)

    def __hash__(self) -> int:
        return hash((self._value, self._look()))

    def __repr__(self) -> str:
        """`Dual(value, derivative)`"""
        _has_been_seen(self._derivative)
        return f'{type(self).__name__}({self._value!r}, {self._look()!r})'

    def __str__(self) -> str:
        """`value d derivative`"""
        _has_been_seen(self._derivative)
        return f'{self._value} d {self._look()}'

    def _coerce(self, other: Any) -> 'Dual':
        """a Dual as it is; a number or a bare set as a constant; else NotImplemented"""
        if isinstance(other, Dual):
            return other
        if isinstance(other, Real) and not isinstance(other, bool):
            return _new(_constant(self._value, other), _constant(self._value, 0))
        if isinstance(other, _PART):
            return Dual.constant(other)
        return NotImplemented

    def _chain(self, name: str, value: Any, factor: Callable[[], Any]) -> 'Dual':
        """a function of self: `value`, and the derivative `factor() * self'`, its warnings about `name`'s derivative"""
        with _derivative_of(name):
            return _new(value, _times(factor(), self._derivative, self._value))

    # ARITHMETIC

    def __add__(self, other: Any) -> 'Dual':
        """`u + v`, with derivative `u' + v'`"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        u, du, v, dv = _pair(self, other)
        value = u + v
        with _derivative_of('+'):
            return _new(value, du + dv)

    __radd__ = __add__

    def __sub__(self, other: Any) -> 'Dual':
        """`u - v`, with derivative `u' - v'`"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        u, du, v, dv = _pair(self, other)
        value = u - v
        with _derivative_of('-'):
            return _new(value, du - dv)

    def __rsub__(self, other: Any) -> 'Dual':
        """`number - u`"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        return other - self

    def __mul__(self, other: Any) -> 'Dual':
        """`u * v`, with derivative `u' v + u v'`"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        u, du, v, dv = _pair(self, other)
        value = u * v
        with _derivative_of('*'):
            d = du * v + u * dv
            if (_is_zero(du) and _is_zero(u)) or (_is_zero(dv) and _is_zero(v)):
                value = _settled(value)
                if not isinstance(value, Dual):
                    d = _times_zero(d)
        return _new(value, d)

    __rmul__ = __mul__

    def __truediv__(self, other: Any) -> 'Dual':
        """`(u / v)' = (u' v - u v') / v ** 2`, the square a pown, so `1 / x` gives `-1 / x ** 2`,
        never positive (the form `(u' - (u / v) v') / v` loses the sign across a pole). by a constant it is
        `u' / v`, and where the square or a product leaves the doubles, the other form on each side of 0 by
        itself (`_quotient_rule`)"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        u, du, v, dv = _pair(self, other)
        q = u / v
        with _derivative_of('/'):
            return _new(q, _quotient_rule(u, v, q, du, dv))

    def __rtruediv__(self, other: Any) -> 'Dual':
        """`number / u`"""
        other = self._coerce(other)
        if other is NotImplemented:
            return NotImplemented
        return other / self

    def reciprocal(self) -> 'Dual':
        """`(1 / u)' = -u' / u ** 2`; where the square leaves the doubles, `-u' / u / u` on each side of 0"""
        u, r = self._value, self._value.reciprocal()
        if _in_range((u, u)):
            return self._chain('reciprocal', r, lambda: -1 / u ** 2)
        du = self._derivative
        with _derivative_of('reciprocal'):
            return _new(r, _by_sides(u, lambda u: -du / u / u))

    def __neg__(self) -> 'Dual':
        """`-u`, with derivative `-u'`"""
        value = -self._value
        with _derivative_of('-'):
            return _new(value, -self._derivative)

    def __pos__(self) -> 'Dual':
        """`+u`: u itself"""
        return self

    def __abs__(self) -> 'Dual':
        """`abs(u)' = sign(u) u'`: at `u = 0` the value 0, which is no derivative (see the module)"""
        return self._chain('abs', abs(self._value), lambda: _sign(self._value))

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
                    return _new(value, _constant(self._value, 0))
                return self._chain('**', value, lambda: _power_slope(self._value, n))
            return self._chain('**', value, lambda: _power_slope(self._value, _constant(self._value, exponent)))
        exponent = self._coerce(exponent)
        if exponent is NotImplemented:
            return NotImplemented
        return _pow(self, exponent)

    def __rpow__(self, base: Any) -> 'Dual':
        """`number ** u`"""
        base = self._coerce(base)
        if base is NotImplemented:
            return NotImplemented
        return _pow(base, self)

    # ELEMENTARY FUNCTIONS: each is `_chain(f(u), f'(u))`, f' written with f(u) where that is shorter

    def sqrt(self) -> 'Dual':
        """the square root, with its derivative by the chain rule"""
        r = self._value.sqrt()
        return self._chain('sqrt', r, lambda: 1 / (2 * r))

    def cbrt(self) -> 'Dual':
        """the cube root, with its derivative"""
        r = self._value.cbrt()
        return self._chain('cbrt', r, lambda: 1 / (3 * r ** 2))

    def rootn(self, n: int) -> 'Dual':
        """the n-th root (see `MultiInterval.rootn`), with its derivative"""
        u, r = self._value, self._value.rootn(n)  # the core checks n: any Integral but bool
        n = int(n)  # so `n - 1` is exact, never an int64 that wraps (M16d)
        if n < 0:
            # `r u' / (n u)`: `r ** (n - 1)` is out of the doubles for a tiny or huge u (at n = -1 it is `u ** 2`).
            # an even root has no value below 0, so a side `u <= 0` has no derivative, not one of the wrong sign at 0
            du = self._derivative

            def slope(u: Any) -> Any:
                return _times(u.rootn(n), du, u) / n / (0 if n % 2 == 0 and _set(u) and _set(u).sup <= 0 else u)
            with _derivative_of('rootn'):
                return _new(r, _by_sides(u, slope))
        if n <= 3:
            return self._chain('rootn', r, lambda: 1 / (n * r ** (n - 1)))
        if n % 2:
            return self._chain('rootn', r, lambda: _root_slope(abs(u), abs(r), n))
        return self._chain('rootn', r, lambda: _within(u, 0, math.inf, lambda u: _root_slope(u, r, n)))

    def exp(self) -> 'Dual':
        """`e ** u`, with its derivative"""
        r = self._value.exp()
        return self._chain('exp', r, lambda: r)

    def expm1(self) -> 'Dual':
        """`exp(u) - 1`, with its derivative"""
        return self._chain('expm1', self._value.expm1(), self._value.exp)

    def exp2(self) -> 'Dual':
        """`2 ** u log 2`; past 1000 as `2 ** (u / 2) log 2 * 2 ** (u / 2)`, since `2 ** u` overflows first"""
        r, log2 = self._value.exp2(), _constant(self._value, 2).log()

        def near(u: Any) -> Any:
            return (r if u is self._value else u.exp2()) * log2

        def far(u: Any) -> Any:
            half = (u / 2).exp2()
            return half * log2 * half
        return self._chain('exp2', r, lambda: _by_magnitude(self._value, 1000.0, near, far, exact=True))

    def exp10(self) -> 'Dual':
        """`10 ** u`, with its derivative"""
        r = self._value.exp10()
        return self._chain('exp10', r, lambda: r * _constant(self._value, 10).log())

    def log(self, base: Any = None) -> 'Dual':
        """the natural log, or to a number `base`: `u' / (u log base)`"""
        u = self._value
        if base is None:
            return self._chain('log', u.log(), lambda: _within(u, 0, math.inf, lambda u: 1 / u))
        return self._chain('log', u.log(base), lambda: _within(u, 0, math.inf, lambda u: _over_log(u, base)))

    def log2(self) -> 'Dual':
        """the base 2 logarithm, with its derivative"""
        u = self._value
        return self._chain('log2', u.log2(), lambda: _within(u, 0, math.inf, lambda u: 1 / (u * _constant(u, 2).log())))

    def log10(self) -> 'Dual':
        """the base 10 logarithm, with its derivative"""
        u = self._value
        return self._chain('log10', u.log10(), lambda: _within(u, 0, math.inf, lambda u: _over_log(u, 10)))

    def log1p(self) -> 'Dual':
        """`log(1 + u)`, with its derivative"""
        return self._chain('log1p', self._value.log1p(),
                           lambda: _within(self._value, -1, math.inf, lambda u: 1 / (1 + u)))

    def sin(self) -> 'Dual':
        """the sine, with its derivative"""
        return self._chain('sin', self._value.sin(), self._value.cos)

    def cos(self) -> 'Dual':
        """the cosine, with its derivative"""
        return self._chain('cos', self._value.cos(), lambda: -self._value.sin())

    def tan(self) -> 'Dual':
        """the tangent, with its derivative"""
        r = self._value.tan()
        return self._chain('tan', r, lambda: 1 + r ** 2)

    def cot(self) -> 'Dual':
        """the cotangent, with its derivative"""
        r = self._value.cot()
        return self._chain('cot', r, lambda: -(1 + r ** 2))

    def sec(self) -> 'Dual':
        """the secant, with its derivative"""
        r = self._value.sec()
        return self._chain('sec', r, lambda: r * self._value.tan())

    def csc(self) -> 'Dual':
        """the cosecant, with its derivative"""
        r = self._value.csc()
        return self._chain('csc', r, lambda: -(r * self._value.cot()))

    def asin(self) -> 'Dual':
        """the arc sine, with its derivative"""
        return self._chain('asin', self._value.asin(), lambda: 1 / _one_minus_square(self._value).sqrt())

    def acos(self) -> 'Dual':
        """the arc cosine, with its derivative"""
        return self._chain('acos', self._value.acos(), lambda: -1 / _one_minus_square(self._value).sqrt())

    def atan(self) -> 'Dual':
        """`u' / (1 + u ** 2)`; where that factor leaves the doubles, `1 / hypot(u, 1)` on each side of `u'`"""
        u = self._value
        value = u.atan()
        with _derivative_of('atan'):
            return _new(value, _times_far(_reciprocal_one_plus_square, _over_hypot_twice, self._derivative, u))

    def acot(self) -> 'Dual':
        """the arc cotangent, with its derivative"""
        u = self._value
        value = u.acot()
        with _derivative_of('acot'):
            return _new(value, _times_far(lambda u: -_reciprocal_one_plus_square(u),
                                          lambda du, u: -_over_hypot_twice(du, u), self._derivative, u))

    def sinh(self) -> 'Dual':
        """the hyperbolic sine, with its derivative"""
        return self._chain('sinh', self._value.sinh(), self._value.cosh)

    def cosh(self) -> 'Dual':
        """the hyperbolic cosine, with its derivative"""
        return self._chain('cosh', self._value.cosh(), self._value.sinh)

    def tanh(self) -> 'Dual':
        """`sech(u) ** 2`: `1 - tanh(u) ** 2` cancels, to 0 from about 19 on"""
        return self._chain('tanh', self._value.tanh(), lambda: self._value.sech() ** 2)

    def coth(self) -> 'Dual':
        """`-csch(u) ** 2`: `1 - coth(u) ** 2` cancels, as tanh's"""
        return self._chain('coth', self._value.coth(), lambda: -self._value.csch() ** 2)

    def sech(self) -> 'Dual':
        """the hyperbolic secant, with its derivative"""
        r = self._value.sech()
        return self._chain('sech', r, lambda: -(r * self._value.tanh()))

    def csch(self) -> 'Dual':
        """the hyperbolic cosecant, with its derivative"""
        r = self._value.csch()
        return self._chain('csch', r, lambda: -(r * self._value.coth()))

    def asinh(self) -> 'Dual':
        """`1 / sqrt(u ** 2 + 1)`; where the square leaves the doubles, `1 / hypot(u, 1)`"""
        return self._chain('asinh', self._value.asinh(), lambda: _by_magnitude(
            self._value, _SQUARE, lambda u: 1 / (u ** 2 + 1).sqrt(), lambda u: 1 / _hypot_one(u)))

    def acosh(self) -> 'Dual':
        """`1 / sqrt(u ** 2 - 1)`; where the square leaves the doubles, `1 / sqrt(u - 1) / sqrt(u + 1)`"""
        def factor(u: Any) -> Any:
            return _by_magnitude(u, _SQUARE, lambda u: 1 / (-_one_minus_square(u)).sqrt(),
                                 lambda u: 1 / (u - 1).sqrt() / (u + 1).sqrt())
        return self._chain('acosh', self._value.acosh(), lambda: _within(self._value, 1, math.inf, factor))

    def atanh(self) -> 'Dual':
        """the inverse hyperbolic tangent, with its derivative"""
        return self._chain('atanh', self._value.atanh(),
                           lambda: _within(self._value, -1, 1, lambda u: 1 / _one_minus_square(u)))

    def acoth(self) -> 'Dual':
        """`1 / (1 - u ** 2)`; where the square leaves the doubles, `1 / (1 - u) / (1 + u)`, and `u'` between the two
        where that does too"""
        def factor(u: Any) -> Any:
            return _by_magnitude(u, _SQUARE, lambda u: 1 / _one_minus_square(u), lambda u: 1 / (1 - u) / (1 + u))
        u = self._value
        value = u.acoth()
        with _derivative_of('acoth'):
            return _new(value, _times_far(lambda u: _within(u, 1, -1, factor),
                                          lambda du, u: 1 / (1 - u) * du * (1 / (1 + u)), self._derivative, u))


def _set(part: Any) -> Any:
    """a part's bare set (of a Dual, its value's)"""
    while not isinstance(part, MultiInterval):
        part = part.interval if isinstance(part, DecoratedInterval) else part._value
    return part


def _is_zero(d: Any) -> bool:
    """whether a derivative, or a value, is `[0]` whatever an outer variable does: a Dual whose value is 0 is not"""
    return isinstance(d, _PART) and _set(d).cuts == _ZERO


# A SET THAT IS A DUAL: a chain rule in a derivative inside another one reads values that are Duals of the outer one, and
# what it does with them must be right by the outer variable too. library ops are; a formula that is not made of them
# has its derivative here. a rule may choose between two formulas of one function by the set alone (a derivative of
# either is one of the function), but not by a derivative that is 0, except one that is 0 whatever the outer variable
# does (`_is_zero`)

def _part(v: Any, part: Any, trivial: bool = False) -> Any:
    """a part of v's set as v's kind, with v's decoration, or trv; a Dual's derivatives stay: they hold those there"""
    if isinstance(v, Dual):
        d = v._derivative
        if trivial and isinstance(_constant(v, 0), DecoratedInterval):
            d = _Tangent(map(_trivial, d.parts), d.owner) if isinstance(d, _Tangent) else _trivial(d)
        return _new(_part(v._value, part, trivial), d)
    if isinstance(v, DecoratedInterval):
        return DecoratedInterval(part, Decoration.TRV if trivial else v.decoration)
    return part


def _trivial(d: Any) -> Any:
    """a decorated derivative as trv"""
    return _part(d, _set(d), trivial=True)


def _sign(u: Any) -> Any:
    """`sign(u)`, the derivative of abs; its own is 0, and has no value at `u = 0`: trv there"""
    if not isinstance(u, Dual):
        return u.sign()
    s, zero = _set(u), _constant(u, 0)
    if 0 in s:
        zero = _part(zero, _set(zero) if s.cuts != _ZERO else type(s)(), trivial=True)
    return _new(_sign(u._value), _times(zero, u._derivative, u._value))


def _hypot_one(u: Any) -> Any:
    """`hypot(u, 1)`; its derivative is `u / hypot(u, 1)`"""
    if not isinstance(u, Dual):
        return u.hypot(_constant(u, 1))
    r = _hypot_one(u._value)
    return _new(r, _times(u._value / r, u._derivative, u._value))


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
        return factor(_part(u, inside, trivial=True))


def _one_minus_square(u: Any) -> Any:
    """
    `1 - u ** 2`. where a float end is near ±1 the rounded square would cancel, so there it is computed on the exact
    values of the ends and rounded once; what comes from an exact end stays exact
    """
    if isinstance(u, Dual):
        return _new(_one_minus_square(u._value), _times(-2 * u._value, u._derivative, u._value))
    s = _set(u)
    if not any(is_float(cut.value) and 0.5 < abs(cut.value) < 2 for cut in s.cuts):
        return 1 - u ** 2
    if len(s.cuts) > 2:  # each piece by itself: an exact end of another one may be past the doubles
        return _join([_one_minus_square(_part(u, piece)) for piece in s.pieces])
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
    if isinstance(u, Dual):  # its own derivative is `(1 - n) / n` times it over u
        v = u._value
        slope = _root_slope(v, r._value, n)
        scaled = slope * Fraction(1 - n, n)
        factor = scaled / v
        away = _leaves(v, Fraction(1 - 2 * n, n), Fraction(n - 1, n * n)) if _is_lost(factor) else (False, False)
        third = isinstance(v, Dual)

        def rule(du: Any) -> Any:
            if _brings_back(du, v, *away) and not (third and any(p.inf <= 0 <= p.sup for p in _set(v).pieces)):
                # in a third derivative the quotient rule's square may overflow, and `1 / v` of a subnormal does
                apart = third and all(_magnitude(cut.value) >= _SMALL for cut in _set(v).cuts)
                return _times(scaled, du * (1 / v) if apart else du / v, v)
            return _times(factor, du, v)
        return _new(slope, _by_parts(u._derivative, rule))
    e = Fraction(n - 1, n)
    power = u ** _constant(u, e)
    s, root = _set(power), _set(r)
    if any(cut.value and _exact(cut.value) for cut in root.cuts) and any(is_float(cut.value) for cut in s.cuts):
        # an exact end of the root beside a float one: the power of the two has rounded it
        exact = root ** (n - 1)
        if len(exact.cuts) == len(s.cuts) == len(root.cuts):
            cuts = [b if _exact(of.value) else a for of, a, b in zip(root.cuts, s.cuts, exact.cuts)]
            if all(a < b for a, b in zip(cuts, cuts[1:])):
                power = _part(power, type(s).from_cuts(cuts))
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
    return _by_magnitude(u, _SQUARE, lambda u: 1 / (1 + u ** 2), lambda u: (1 / _hypot_one(u)) ** 2)


def _over_hypot_twice(du: Any, u: Any) -> Any:
    """`du / (1 + u ** 2)` for a u whose square leaves the doubles, by sides of 0"""
    r = 1 / _hypot_one(u)
    return r * du * r


def _times_far(factor: Callable[[Any], Any], apart: Callable[[Any, Any], Any], du: Any, u: Any) -> Any:
    """
    `factor(u) * du` for a factor that falls as `1 / u ** 2`; `apart(du, u)`, which has du between two factors as `1 / u`, for
    the part of u where the factor is below the normal doubles and a du above 1 may bring the product back
    """
    f = factor(u)

    def checked(product: Any, du: Any) -> Any:
        if not (isinstance(u, Dual) and isinstance(u._value, Dual)) or not _overflows(product):
            return product
        # in a third derivative du meets the factors' own second derivatives, too large, before it meets the small factor
        return _third_or(product, _times(f, du, u))

    def part(du: Any) -> Any:
        s = _set(u)
        far = [_magnitude(cut.value) for cut in s.cuts if not is_infinite(cut.value)]
        if max(far, default=0.0) < _FAR_SLOPE or any(piece.inf == piece.sup and is_infinite(piece.inf) for piece in s.pieces) \
                or not any(_magnitude(cut.value) > 1 for cut in _set(du).cuts):
            return _times(f, du, u)
        with silenced(IntervalWarning):  # the value over all of u has warned
            if any(is_float(cut.value) and _FAR < abs(cut.value) < math.inf for cut in s.cuts) \
                    and _is_lost(_set(f), large=False):
                return checked(_by_magnitude(u, _FAR, lambda u: _times_far(factor, apart, du, u), lambda u: apart(du, u)), du)
            # in a derivative inside another one, the factor's own derivative falls as `1 / u ** 3`
            if isinstance(f, Dual) and _is_lost(f, large=False) and all(_magnitude(cut.value) >= _FAR_SLOPE for cut in s.cuts) \
                    and not any(piece.inf < 0 < piece.sup for piece in s.pieces):
                return checked(_by_sides(u, lambda u: apart(du, u)), du)
        return _times(f, du, u)
    return _by_parts(du, part)


def _overflows(d: Any) -> bool:
    """whether a set (or, of a Dual, one of its derivatives too) has an infinite end, or is empty"""
    if isinstance(d, Dual):
        t = d._derivative
        return any(map(_overflows, (d._value, *(t.parts if isinstance(t, _Tangent) else (t,)))))
    s = _set(d)
    return not s or any(is_infinite(cut.value) for cut in s.cuts)


def _third_or(a: Any, b: Any, order: int = 1) -> Any:
    """
    a, a product that holds a derivative of `order`, with its third derivatives and those past them that overflow replaced
    by b's, the same product taken otherwise. outward, both hold the true values, so what the two share does
    """
    if isinstance(a, _Tangent) and isinstance(b, _Tangent):
        return a._made([_third_or(p, q, order) for p, q in _both(a, b)])
    if isinstance(a, Dual) and isinstance(b, Dual):
        return _new(_third_or(a._value, b._value, order), _third_or(a._derivative, b._derivative, order + 1))
    if order < 3 or any(isinstance(p, (Dual, _Tangent)) for p in (a, b)) or not _overflows(a) or not _set(b):
        return a
    if isinstance(_set(a), OutwardMultiInterval) and _set(a):
        return _part(b, _set(a) & _set(b))
    return _join([a, b]) if _overflows(b) else b


_FAR, _FAR_SLOPE = 2.0 ** 510, 2.0 ** 340  # below them `1 / u ** 2`, and `1 / u ** 3`, are normal doubles


def _by_parts(du: Any, rule: Callable[[Any], Any]) -> Any:
    """`rule(du)`, of each part of a tangent"""
    return du._made(map(rule, du.parts)) if isinstance(du, _Tangent) else rule(du)


def _is_lost(d: Any, large: bool = True) -> bool:
    """whether an end of a set (or, of a Dual, of its derivative too) is not exact and lies below the normal doubles, or if
    `large` past them"""
    if isinstance(d, Dual):
        t = d._derivative
        return any(_is_lost(part, large) for part in (d._value, *(t.parts if isinstance(t, _Tangent) else (t,))))
    return any(not _exact(cut.value) and (abs(cut.value) < _NORMAL or (large and abs(cut.value) >= _MAX))
               for cut in _set(d).cuts)


def _leaves(u: Any, exponent: Any, factor: Any) -> Tuple[bool, bool]:
    """whether `factor * u ** exponent` is past the largest double, and whether below the normal ones, at an end of u that
    is neither 0 nor infinite. to a hair, so `_is_lost` has the last word"""
    logs = [float(exponent) * _log2(cut.value) + _log2(factor) for cut in _set(u).cuts
            if cut.value != 0 and not is_infinite(cut.value)]
    return max(logs, default=0.0) > 1023.99, min(logs, default=0.0) < -1021.99


def _brings_back(du: Any, u: Any, large: bool, small: bool) -> bool:
    """whether the product of du and a slope at u that leaves the doubles (`_leaves`) may be back in them"""
    if not large and not small:
        return False
    s = _set(du)
    if any(piece.inf == 0 == piece.sup for piece in _set(u).pieces):
        return False  # the slope at 0 itself is infinite, and `u' / 0` is nothing
    if any(cut.value == 0 for cut in _set(u).cuts) and s and s.inf <= 0 <= s.sup:
        return False  # 0 / 0
    sizes = [_magnitude(cut.value) for cut in s.cuts]
    return (large and any(0 < size < 1 for size in sizes)) or (small and any(size > 1 for size in sizes))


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
    return _join([f(_part(u, part)) for f, part in parts if part])


def _times(factor: Any, du: Any, *of: Any, varies: bool = False) -> Any:
    """
    `factor * du`, for the factor of an op at `of`. a zero du stays zero where the factor has overflowed: to nearest
    that is `[inf]`, and `inf * 0` has no value. where an operand is itself infinite it has none here either.
    `varies`: du is a live part of a tangent, so its float 0.0 may have underflowed (IV-92)
    """
    if isinstance(du, _Tangent):
        return du._made([_times(factor, d, *of, varies=bool(du.live >> i & 1)) for i, d in enumerate(du.parts)])
    if isinstance(factor, Dual) or isinstance(du, Dual):
        # the product rule, a zero du' of du staying zero too
        f, df, d, dd = _pair(*(p if isinstance(p, Dual) else Dual.constant(p) for p in (factor, du)))
        by_factor = df._made([_times(p, d, *of) for p in df.parts]) if isinstance(df, _Tangent) else _times(df, d, *of)
        return _new(_times(f, d, *of, varies=varies), by_factor + _times(f, dd, *of))
    if _set(du).cuts == _ZERO and any(is_infinite(cut.value) for cut in _set(factor).cuts) \
            and not any(is_infinite(cut.value) for u in of for cut in _set(u).cuts):
        notes = WATCH.get()
        if varies and notes is not None and any(is_float(cut.value) for cut in _set(du).cuts):
            notes.zeroed = True  # an exact 0 cannot have underflowed
        if isinstance(du, DecoratedInterval):
            return DecoratedInterval(du.interval, min(du.decoration, factor.decoration))
        return du
    return factor * du


# WARNINGS (IV-92, IV-98; D-154): a result to nearest may be wrong where a step leaves the doubles. no value, type or flag
# depends on them; each is issued once per outermost call, and never for an `OutwardMultiInterval`

_ZEROED = ('a derivative that is 0.0 met a factor that has overflowed and was kept as 0; if it had underflowed, the true '
           'derivative is not 0. an OutwardMultiInterval gives an enclosure')
_BLOWN = ('a nested derivative came out infinite after a step overflowed the doubles; the true derivative may be finite. '
          'an OutwardMultiInterval gives an enclosure')


class _Notes:
    """what one outermost `derivative`, `gradient` or `jacobian` call has met: `nested`, a derivative inside it;
    `overflowed`, see `applicator.note_overflow`; `zeroed`, a float 0.0 kept beside an infinite factor (`_times`).
    `done` once the call is over (a task started in it keeps the object)"""
    __slots__ = ('nested', 'overflowed', 'zeroed', 'done')

    def __init__(self) -> None:
        self.nested = self.overflowed = self.zeroed = self.done = False


def _told(go: Callable[[], Any], sets: Callable[[Any], Any]) -> Any:
    """`go()`, and if this is the outermost call its warnings; `sets` reads the derivatives of what it gave"""
    notes = WATCH.get()
    if notes is not None and not notes.done:
        notes.nested = True
        return go()
    notes = _Notes()
    token = WATCH.set(notes)
    try:
        out = go()
    finally:
        notes.done = True
        WATCH.reset(token)
    if notes.overflowed:  # without it an infinite factor is at a singularity
        nearest = [s for s in map(_set, sets(out)) if not isinstance(s, OutwardMultiInterval)]
        if notes.zeroed and nearest:
            warn(IndeterminateResultWarning, _ZEROED)
        if notes.nested and any(is_infinite(c.value) for s in nearest for c in s.cuts):
            warn(IndeterminateResultWarning, _BLOWN)
    return out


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
    parts = [_part(v, p) for piece in s.pieces for p in
             ((piece & cls(-math.inf, 0), piece & cls(0, math.inf)) if piece.inf < 0 < piece.sup else (piece,))]
    with silenced(IntervalWarning):  # the value over all of v has warned
        slopes = [slope(p) for p in parts]
    if isinstance(slopes[0], _Tangent):
        return slopes[0]._made([_join(ds) for ds in zip(*(d.parts for d in slopes))])
    return _join(slopes)


def _join(sets: Any) -> Any:
    """the union of the sets; of decorated ones, with the worst decoration; of Duals, of the values and of the derivatives"""
    if any(isinstance(s, Dual) for s in sets):
        return _join_duals([s if isinstance(s, Dual) else Dual.constant(s) for s in sets])
    if isinstance(sets[0], DecoratedInterval):
        return DecoratedInterval(_join([s.interval for s in sets]), min(s.decoration for s in sets))
    return sets[0].union(*sets[1:])


def _join_duals(duals: List[Any]) -> Any:
    """`_join`: a Dual of the innermost pass among them, to which the others are constants"""
    owners = [d._derivative.owner for d in duals if isinstance(d._derivative, _Tangent)]
    if not owners:
        return _new(_join([d._value for d in duals]), _join([d._derivative for d in duals]))
    owner = max(owners, key=lambda run: run.began)
    values, tangents = [], []
    for d in duals:
        t = d._derivative
        below = isinstance(t, _Tangent) and t.owner is not owner
        values.append(d if below else d._value)
        tangents.append((_constant(d, 0),) if below else t.parts if isinstance(t, _Tangent) else (t,))
    n = max(map(len, tangents))
    return _new(_join(values), _Tangent([_join(ds) for ds in zip(*(t * n if len(t) == 1 else t for t in tangents))], owner))


def _quotient_rule(u: Any, v: Any, q: Any, du: Any, dv: Any) -> Any:
    """
    the derivative of `q = u / v`: `(du v - u dv) / v ** 2`, or `(du - q dv) / v` by sides of 0 (`_by_sides`)
    where a product or the square may leave the doubles. there the second is a subset of the first, but has more
    rounding error where the difference cancels (`(x + 1) / x` at a large x), so it is not used everywhere. for a
    constant v it is `du / v`, with v named once, so on all of v at once
    """
    if isinstance(du, _Tangent) or isinstance(dv, _Tangent):
        like = du if isinstance(du, _Tangent) else dv
        return like._made([_quotient_rule(u, v, q, a, b) for a, b in _both(du, dv)], dv if like is du else du)

    v = _in_class_of(q, v)  # `v ** 2` names v alone
    if _is_zero(dv):
        return (du - u * dv) / v  # `u dv` is 0, but empty or trv where u is infinite, as in `u * v`
    if _in_range((v, v), (du, v), (u, dv)):
        return (du * v - u * dv) / v ** 2

    def slope(v: Any) -> Any:
        q = u / v
        # an end of q that is infinite, 0.0 or subnormal may be lost to the range: `u dv / v` is the same set
        kept = all(not isinstance(cut.value, float) or _SMALL <= abs(cut.value) < math.inf for cut in _set(q).cuts)
        return (du - (q * dv if kept else u * dv / v)) / v
    return _by_sides(v, slope)


def _both(du: Any, dv: Any) -> Any:
    """the pairs of derivatives, part by part, of two tangents, or of one and a constant's derivative"""
    return du._beside(dv) if isinstance(du, _Tangent) else zip(repeat(du), dv.parts)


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
    """`log2 abs(v)`, roughly, of a number of any size; 0 for 0 and ±inf"""
    if v == 0 or is_infinite(v):
        return 0.0
    if is_float(v):
        return math.log2(abs(v))
    return math.log2(abs(v.numerator)) - math.log2(v.denominator)


def _load(u: Any, v: Any, exact: bool = True) -> float:
    """about the most `abs(log2(u ** v))` is at the ends of u and v (v a number too): past 1000 the power may leave
    the doubles. without `exact`, only u's float ends count"""
    exponents = [_magnitude(cut.value) for cut in _set(v).cuts if not is_infinite(cut.value)] \
        if not isinstance(v, int) else [_magnitude(v)]
    return max((abs(_log2(cut.value)) for cut in _set(u).cuts if exact or is_float(cut.value)), default=0.0) \
        * max(exponents, default=0.0)


def _normal(power: Any) -> bool:
    """whether every end of a power is exact or well inside the normal doubles, so none was lost to the range"""
    return all(_SMALL <= _magnitude(cut.value) <= _LARGE or (cut.value != 0 and _exact(cut.value))
               for cut in _set(power).cuts)


def _less_one(u: Any, v: Any) -> Any:
    """`v - 1` for an exponent of u: exact where its rounding, times `log u`, would be some ulps of the power"""
    if isinstance(v, Dual):
        return _new(_less_one(u, v._value), v._derivative)
    w = v - 1
    if all(0.5 <= cut.value <= 2 ** 53 for cut in _set(v).cuts) or _load(u, w) <= 4:  # in floats `v - 1` is exact there
        return w
    exact = _part(v, type(_set(v)).from_cuts(exact_cuts(_set(v).cuts))) - 1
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
    if not line:
        return _with_slope(slope, u, v) if isinstance(u, Dual) and not isinstance(v, Dual) else slope
    one = _constant(u, 1)
    if isinstance(v, Dual):  # `v 0 ** (v - 1)` jumps at 1: no derivative by v there
        none = _part(one, type(_set(one))(), trivial=True)
        one = _new(one, _Tangent((none,), v._derivative.owner)) if isinstance(v._derivative, _Tangent) else one
    return _join([slope, one])


def _with_slope(slope: Any, u: Any, v: Any) -> Any:
    """
    `slope`, `v u ** (v - 1)` for a Dual u, with its derivative `v (v - 1) u ** (v - 2) u'` taken as two powers of half
    the exponent with `u'` between them, where that power leaves the doubles and `u'` may bring it back (as `rootn`'s)
    """
    x, t = u._value, slope._derivative
    ends = [w - 1 for w in (Fraction(cut.value) for cut in _set(v).cuts if not is_infinite(cut.value)) if w != 1]
    away = [_leaves(x, w - 1, w) for w in ends]
    large, small = any(a for a, _ in away), any(b for _, b in away)
    if not (large or small) or not isinstance(t, _Tangent):
        return slope
    with silenced(IntervalWarning):  # the slope has warned
        less = _less_one(x, v)
        if not _is_lost(less * x ** _less_one(x, less)):
            return slope

        def halves(du: Any, x: Any, v: Any) -> Any:
            less = _less_one(x, v)
            half = x ** (_less_one(x, less) / 2)
            return half * du * (v * less) * half

        def part(du: Any, old: Any, x: Any) -> Any:
            if not _brings_back(du, x, large, small):
                return old
            if isinstance(x, Dual):  # a third derivative: the halves' own slopes may leave the doubles, so it stays
                if not isinstance(old, Dual):
                    return old
                return _new(part(du._value if isinstance(du, Dual) else du, old._value, x._value), old._derivative)
            return _by_sides(x, lambda x: _by_sides(v, lambda v: halves(du, x, v)))
        parts = [part(du, old, x) for du, old in zip(u._derivative.parts, t.parts)]
    return _new(slope._value, t._made(parts))


def _exponent_slope(u: Any, v: Any, value: Any) -> Any:
    """`u ** v log u`, the derivative of `value = u ** v` by v"""
    return _scaled_power(u, v, value, lambda v: v, lambda u, v: u.log())


def _in_class_of(value: Any, part: Any) -> Any:
    """
    `part`, an operand of `/` or pow, in `value`'s class where `value` is an `OutwardMultiInterval` and `part` is not:
    a chain rule takes `v ** 2`, `log u` and `v - 1` of one operand alone, which a nearest one would round to nearest
    (IV-99, IV-105). an outward part keeps its class, a user's subclass too; of a Dual, its value changes
    """
    while isinstance(value, Dual):
        value = value._value
    if not isinstance(_set(value), OutwardMultiInterval) or isinstance(_set(part), OutwardMultiInterval):
        return part
    if isinstance(part, Dual):
        return _new(_in_class_of(value, part._value), part._derivative)
    outward = type(_set(value)).from_cuts(_set(part).cuts)
    return DecoratedInterval(outward, part.decoration) if isinstance(part, DecoratedInterval) else outward


def _pow(base: Dual, exponent: Dual) -> Dual:
    """
    `u ** v`, pow: `(u ** v)' = u ** v (v' log u + v u' / u)`, or the simpler `v u ** (v - 1) u'` for a constant v and
    `u ** v log u v'` for a constant u, and the sum of those two where `v u' / u` may leave the doubles
    """
    u, du, v, dv = _pair(base, exponent)
    value = u ** v
    u, v = _in_class_of(value, u), _in_class_of(value, v)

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
        if _is_zero(dv):
            return _times(by_base(), du, u, v)
        if _is_zero(du):
            return _times(by_exponent(), dv, u, v)
        if not _in_range((v, du), over=u):
            return by_exponent() * dv + by_base() * du
        return _scaled_power(u, v, value, lambda v: v,
                             lambda x, v: dv * (log() if x is u else x.log()) + v * du / x)

    with _derivative_of('**'):
        if not isinstance(du, _Tangent) and not isinstance(dv, _Tangent):
            return _new(value, rule(du, dv))
        like = du if isinstance(du, _Tangent) else dv
        return _new(value, like._made([rule(a, b) for a, b in _both(du, dv)], dv if like is du else du))


def _seeds(box: Tuple[Any, ...], run: _Pass, seeds: Any) -> List[Dual]:
    """the arguments of a pass: `x_k` with the derivatives `seeds[k]`. (the pass's own also where they are 0, so that a
    derivative inside that uses one is a `Dual`, as in the one pass, and the `value` of one at an outer `Dual` is that)"""
    return [_new(c, _Tangent([_constant(c, s) for s in seed], run, sum(1 << i for i, s in enumerate(seed) if s)))
            for c, seed in zip(box, seeds)]


def _at_a_kind(go: Callable[[Tuple[Any, ...], Optional[_OfNumbers]], Any], box: Tuple[Any, ...], numbers: bool) -> Any:
    """`go(box, None)`, or for a box of `numbers` `go(box, of)`, and again at points of the kind it asked for"""
    if not numbers:
        return go(box, None)
    of = _OfNumbers()
    try:
        out = go(box, of)
        if of.kind is None:
            return out
    except Exception:
        if of.kind is None:
            raise
    return go(tuple([_constant(of.kind, _bare(c).cuts[0].value) for c in box]), None)


def _plain_pass(F: Callable[..., Any], box: Tuple[Any, ...], j: int, closed: bool = False,
                numbers: Optional[_OfNumbers] = None) -> Tuple[Any, _Pass]:
    """`F(c_1, ..., Dual.variable(x_j), ..., c_n)` with the derivative 0 for each `c_k`, and the pass, now over, that they
    belonged to; `closed` for a solver's"""
    with _running(box, closed, numbers) as run:
        return _called(F, _seeds(box, run, [(int(k == j),) for k in range(len(box))]), run), run


def _called(F: Callable[..., Any], duals: List[Dual], run: _Pass) -> Any:
    """
    what F gives at the Duals of `run`. `0 * x` is a constant, so where all that a derivative inside used of `run`'s was that,
    what it gives is a set (`derivative(lambda y: x * w * y, 1)` at x = 0, x a set and w `run`'s), and it stands for a constant
    """
    ys = F(*duals)
    if not (run.dropped and run.derived):
        return ys
    if isinstance(ys, (list, tuple)):
        return [Dual.constant(y) if isinstance(y, _PART) else y for y in ys]
    return Dual.constant(ys) if isinstance(ys, _PART) else ys


def _parts(y: Dual, run: _Pass) -> Tuple[Any, Tuple[Any, ...]]:
    """
    an output of the pass `run`, now over, as its value and its derivatives by `run`'s variables (one, if they are the
    same for each). a Dual of an outer pass is a constant, `[0]` with the worst decoration of its parts; one of another
    pass that is over is refused
    """
    d = y._derivative
    if not isinstance(d, _Tangent):
        return y._value, (_lifted(d, run),)
    owner = d.owner
    if owner is run or (owner.loose and _is_of(owner, run)):
        return y._value, tuple([_lifted(part, run) for part in d.parts])
    if _is_over(owner):
        raise _left_over()
    if owner.began > run.began:
        raise NestedDerivativeError('the function returned a Dual of a derivative that is still running elsewhere')
    if run.closed:
        raise _closed()
    run.mixed = True
    zero = _constant(y, 0)
    if isinstance(zero, DecoratedInterval):
        zero = DecoratedInterval(zero.interval, min(map(_worst, d.parts)))
    return y, (_lifted(zero, run),)


def _lifted(d: Any, run: _Pass) -> Any:
    """a derivative that `run` gives to an outer pass: where Duals of the two have met it is a Dual, a constant if it does
    not vary with the outer variable (so that a function may return it as it is); else a set"""
    d = _settled(d)
    return Dual.constant(d) if run.mixed and not isinstance(d, Dual) else d


def _given(ds: Any, box: Tuple[Any, ...], y: Any, run: _Pass) -> Tuple[Any, ...]:
    """
    the derivatives of the output y that `run` gives, where something outside goes on with them: all trv if `y`'s value or
    the box is. they are derivatives only where y is defined, which they need not show (of `x * y + x.sqrt()` by y it
    is x), and the outer function's value is made of them alone. (by itself a derivative goes with a value that says so)
    """
    if (run.inside or run.mixed) and isinstance(_constant(box[0], 0), DecoratedInterval) and any(
            _innermost(v).decoration < Decoration.DEF for v in (*box, y) if isinstance(v, (Dual, DecoratedInterval))):
        return tuple(map(_undefined, ds))
    return tuple(ds)


def _innermost(d: Any) -> Any:
    """a Dual's value as a set"""
    while isinstance(d, Dual):
        d = d._value
    return d


def _undefined(d: Any) -> Any:
    """a decorated derivative with all its parts trv"""
    if isinstance(d, Dual):
        of = d._derivative
        return _new(_undefined(d._value), of._made(map(_undefined, of.parts)) if isinstance(of, _Tangent) else _undefined(of))
    return DecoratedInterval(d.interval, Decoration.TRV)


def derivative(f: Callable[..., Any], x: Any) -> Any:
    """
    `f'` over `x` (a set or a number): `f(Dual.variable(x)).derivative`, the set that encloses the
    derivative's values where every op of f is differentiable (see the module docstring); `[0]` if `f` returns a number.
    inside another derivative's `f`, its own may use that one's `Dual`, and `x` may be it: the result is then a `Dual`
    of the outer derivative ("derivatives nest", there)

    >>> print(derivative(lambda x: x * derivative(lambda y: x * y, 1), 3))
    [6]
    >>> print(derivative(lambda x: derivative(lambda y: y ** 3, x), 2))
    [12]
    """
    number = isinstance(x, Real) and not isinstance(x, bool)
    if number:
        x = _point(x)
    if not isinstance(x, (Dual, *_PART)):
        raise TypeError(f'expected a MultiInterval, a DecoratedInterval or a number, got {type(x).__name__}')

    def go(box: Tuple[Any, ...], numbers: Optional[_OfNumbers]) -> Any:
        y, run = _plain_pass(f, box, 0, numbers=numbers)
        if isinstance(y, Real) and not isinstance(y, bool):
            return _given((_lifted(_constant(box[0], 0), run),), box, y, run)[0]
        if not isinstance(y, Dual):
            raise TypeError(f'f returned {type(y).__name__}, not a Dual or a number')
        return _given(_parts(y, run)[1], box, y, run)[0]
    return _told(lambda: _at_a_kind(go, (x,), number), lambda d: (d,))


# SEVERAL VARIABLES (M16): a gradient or a jacobian is one pass, its Duals carrying the n derivatives side by side
# (IV-65), or n passes, pass j with x_j the variable, where F looks at a derivative

def _box(xs: Any) -> Tuple[Any, ...]:
    """xs as n sets of one kind: a number is a point of the first set's kind (if every entry is a number, of what
    this runs in, or a `MultiInterval`: `_point`); a bare set beside a decorated one is refused here, up front, since `f`
    need not combine the two (a `lambda x, y: x` would never meet the bare `y`)"""
    if not isinstance(xs, (list, tuple)):
        raise TypeError(f'xs is a list or a tuple of sets or numbers, got {type(xs).__name__}')
    if not xs:
        raise ValueError('xs needs at least one variable')
    for x in xs:
        if not isinstance(x, (Dual, *_PART)) and not (isinstance(x, Real) and not isinstance(x, bool)):
            raise TypeError(f'expected a MultiInterval, a DecoratedInterval or a number, got {type(x).__name__}')
    sets = [x for x in xs if isinstance(x, (Dual, *_PART))]
    if len({isinstance(_constant(x, 0), DecoratedInterval) for x in sets}) > 1:
        raise TypeError('xs is MultiIntervals or DecoratedIntervals, not one of each')
    if not sets:
        return tuple([_point(x) for x in xs])
    like = sets[0]
    return tuple(x if isinstance(x, (Dual, *_PART)) else _constant(like, x) for x in xs)


def _rows(F: Callable[..., Any], box: Any, outputs: Callable[[Any], Any],
          closed: bool = False, numbers: Optional[_OfNumbers] = None) -> Tuple[List[Tuple[Any, ...]], List[Any]]:
    """
    F's outputs over the box (n sets of one kind), each as the tuple of its n partials, and every value
    computed for them. `outputs(ys)` reads what F returned as a sequence, each a `Dual` or a number, or raises;
    a number's partials are `[0]`. one pass for n > 1, and the n plain passes where that one was refused:
    decided by the pass's flag alone, so an exception of F's own is raised as it is, from the one call.
    `closed` for a solver's; `numbers`, see `_OfNumbers`
    """
    n = len(box)
    if n > 1:
        with _running(box, closed, numbers) as run:
            try:
                ys = outputs(_called(F, _seeds(box, run, [[int(j == k) for j in range(n)] for k in range(n)]), run))
                rows, values = _read(ys, box, box, run)
                if not run.refused:  # F may have looked and gone on
                    return [row * n if len(row) == 1 else row for row in rows], values
            except Exception as e:
                if not run.refused:
                    raise
                if isinstance(e, _OnePassRefused) and e.owner is not run and not e.owner.done:
                    raise  # an outer pass is void too: no use to answer this one for it
    columns: List[List[Any]] = []
    values = []
    for j in range(n):
        out, run = _plain_pass(F, box, j, closed, numbers)
        ys = outputs(out)
        rows, more = _read(ys, box[j:j + 1], box, run)
        columns.append([row[0] for row in rows])
        values.extend(more)
    if len({len(column) for column in columns}) > 1:
        raise ValueError('F returned sequences of different lengths')
    return list(zip(*columns)), values


def _read(ys: Any, xs: Any, box: Any, run: _Pass) -> Tuple[List[Tuple[Any, ...]], List[Any]]:
    """the partials by xs of each output of `run` (one, if they are the same), and the values of those that are Duals"""
    rows, values = [], []
    for y in ys:
        if isinstance(y, Dual):
            value, row = _parts(y, run)
            values.append(value)
        else:
            row = tuple([_lifted(_constant(x, 0), run) for x in xs])
        rows.append(row if run.closed else _given(row, box, y, run))
    return rows, values


def _checked(ys: Any) -> Any:
    """F's outputs, each a Dual or a number"""
    for y in ys:
        if not isinstance(y, Dual) and (isinstance(y, bool) or not isinstance(y, Real)):
            raise TypeError(f'f returned {type(y).__name__}, not a Dual or a number')
    return ys


def _partial_rows(F: Callable[..., Any], xs: Any, outputs: Callable[[Any], Any]) -> Tuple[Tuple[Any, ...], ...]:
    """the jacobian's rows over the box xs, a number's partials `[0]`"""
    def go(box: Tuple[Any, ...], numbers: Optional[_OfNumbers]) -> Any:
        return tuple(_rows(F, box, lambda ys: _checked(outputs(ys)), numbers=numbers)[0])
    return _told(lambda: _at_a_kind(go, _box(xs), not any(isinstance(x, (Dual, *_PART)) for x in xs)),
                 lambda rows: [d for row in rows for d in row])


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
    one that is thrown away. inside the function of another derivative it may use that one's `Dual`s
    ("derivatives nest" in the module docstring). `f` takes n positional arguments and returns a `Dual` or a number (a
    constant, whose partials are `[0]`). at n == 1 it is `(derivative(f, x),)`, the same pass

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
