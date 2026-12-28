# How-to

[Guide](../guide.md) · [Concepts](concepts.md) · [Tutorial](tutorial.md) · **How-to** ·
[Reference](reference.md) · [IEEE 1788](ieee-1788.md) ·
[API reference](https://averykhoo.github.io/multiinterval/multiinterval.html)

Short recipes for the Python package `multiinterval`, one per task. Each shows its own imports. The full rules are
in the [reference](reference.md). New to multi-intervals? Read [concepts](concepts.md), then the
[tutorial](tutorial.md).

* [get a result that is sure to hold the true value](#get-a-guaranteed-enclosure)
* [keep numbers exact, or turn them into floats](#choose-exact-or-float-numbers)
* [enter decimals and tolerances](#enter-decimals-and-tolerances)
* [tighten the bounds of a formula](#tighten-the-bounds-of-a-formula)
* [remove one set from another](#remove-one-set-from-another)
* [test a condition that may be true only in part](#test-a-condition-on-two-sets)
* [sort sets, or take the larger one](#sort-sets-or-take-the-larger-one)
* [show rounded ends](#format-ends-for-display)
* [save a set and load it again](#save-and-reload-a-set)
* [find which inputs give a value](#invert-a-function)
* [solve an equation or a system](#solve-an-equation)
* [differentiate](#differentiate-a-function)
* [work with dates, times and durations](#work-with-dates-and-times)
* [use numpy](#use-numpy)
* [use pandas](#use-pandas)
* [make it faster](#use-the-faster-backend)
* [handle warnings and errors](#handle-warnings-and-errors)

## Get a guaranteed enclosure

An **enclosure** is a result that is sure to hold the true value. Use `OutwardMultiInterval`: it rounds the ends of
every set it returns outward. `MultiInterval` rounds to nearest, and does not promise that. A single number taken from
a set keeps its own rounding in both classes: `mid()` rounds to nearest.

```python
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval, OutwardMultiInterval
>>> exact = Fraction(0.1) * 3                             # the true value of the double 0.1, times 3
>>> exact in MultiInterval(0.1) * 3, exact in OutwardMultiInterval(0.1) * 3
(False, True)
>>> print(OutwardMultiInterval(0.1) * 3)
(0.3, 0.30000000000000004)

```

If a number is known only as decimal text, do not write it as a float. Pass it as a `Fraction`, which is exact:

```python
>>> from fractions import Fraction
>>> from multiinterval import OutwardMultiInterval
>>> print(OutwardMultiInterval(Fraction('0.1')) * 3)
[3/10]

```

## Choose exact or float numbers

`int` and `Fraction` operands stay exact. An end computed from a float is usually a float; an end that is known
exactly stays exact.

```python
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval as MI
>>> print(MI(1) / MI(3))           # int and Fraction stay exact
[1/3]
>>> print(MI(1.0) / 3)             # computed from a float, so a float
[0.3333333333333333]
>>> print(MI(1, 2.0) + 1, MI(0.0).cos())     # 2 and 1 are known exactly
[2, 3.0] [1]
>>> print(MI(Fraction(1, 3), Fraction(2, 3)) + 0.0)   # to get floats back from exact ends, add 0.0
[0.3333333333333333, 0.6666666666666666]
>>> print(MI(0, 10) // 4)          # floor of the exact quotient, enumerated
{ [0] , [1] , [2] }

```

## Enter decimals and tolerances

A float such as `9.95` is not exactly 9.95. To mean the decimal you wrote, pass a `Fraction` made from text:

```python
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval
>>> length = MultiInterval(Fraction('9.95'), Fraction('10.05'))        # 10 mm, give or take 0.05
>>> print(length)
[199/20, 201/20]
>>> print(length + MultiInterval(Fraction('-0.02'), Fraction('0.02')))
[993/100, 1007/100]

```

`OutwardMultiInterval` does not widen an input: it takes the float as the exact number it holds. Text is read two
ways. `MultiInterval.parse` reads `0.1` as a float, and `text_to_interval` reads it as exactly 1/10. In `parse`, write
`1/10` for the exact number. A `Decimal` is refused with a `TypeError`: pass `Fraction(d)`.

```python
>>> from decimal import Decimal
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval, OutwardMultiInterval, text_to_interval
>>> Fraction('0.1') in OutwardMultiInterval(0.1)          # the float 0.1 is above 1/10
False
>>> print(MultiInterval.parse('[0.1]'), MultiInterval.parse('[1/10]'), text_to_interval('[0.1]'))
[0.1] [1/10] [1/10]
>>> MultiInterval(Decimal('0.1'))
Traceback (most recent call last):
    ...
TypeError: expected a real number, got Decimal: Decimal('0.1')
>>> print(MultiInterval(Fraction(Decimal('0.1'))))
[1/10]

```

## Tighten the bounds of a formula

A variable that appears twice is treated as two
([the dependency problem](concepts.md#the-dependency-problem)), so the result can be far too wide. First try to
rewrite the formula so the variable appears once:

```python
>>> from multiinterval import MultiInterval
>>> x = MultiInterval(0, 4)
>>> print(x * x - 4 * x)           # too wide
[-16, 16]
>>> print((x - 2) ** 2 - 4)        # the same function, x once: exact
[-4, 0]

```

If you cannot, cut the input into small pieces, calculate on each, and unite the results. Smaller pieces give tighter
bounds, and the true values stay inside. Here `t * exp(-t)` on `[0, 3]` has largest value `1/e`, about 0.368:

```python
>>> from fractions import Fraction
>>> from multiinterval import OutwardMultiInterval
>>> def bound(n):
...     result = OutwardMultiInterval()
...     for i in range(n):
...         t = OutwardMultiInterval(Fraction(3 * i, n), Fraction(3 * (i + 1), n))
...         result |= t * (-t).exp()
...     return result
>>> [round(float(bound(n).sup), 3) for n in (1, 4, 16, 256)]
[3.0, 0.75, 0.443, 0.372]

```

## Remove one set from another

Use `difference()`. There is no set `-`: `-` subtracts values.

```python
>>> from multiinterval import MultiInterval
>>> day = MultiInterval(0, 24)
>>> busy = MultiInterval(9, 17)
>>> print(day.difference(busy))
{ [0, 9) , (17, 24] }
>>> print(day - busy)                  # not the same thing: every a - b
[-17, 15]

```

## Test a condition on two sets

A comparison returns a `TruthSet`. Say which question you mean.

```python
>>> from multiinterval import MultiInterval
>>> load, limit = MultiInterval(70, 110), MultiInterval(100)
>>> (load < limit).certainly           # under the limit for every value?
False
>>> (load < limit).possibly            # under it for at least one?
True
>>> print(load & MultiInterval(100, float('inf')))   # which values are not under it
[100, 110]

```

To ask about the sets as wholes, use `==`, `issubset()`, `before()`, `overlaps()` and the like. They return a `bool`.

## Sort sets, or take the larger one

`<` compares the values, so `sorted()` and `max()` can raise `ValueError` when two sets overlap: neither is smaller.

```python
>>> from multiinterval import MultiInterval
>>> a, b = MultiInterval(0, 2), MultiInterval(1, 3)
>>> max(a, b)
Traceback (most recent call last):
    ...
ValueError: the comparison is true for some points and false for others; use .certainly or .possibly

```

To put sets in a fixed order, sort by `sort_key`. It looks at the lowest end first (a closed end before an open one at
the same number), then that piece's upper end, then the next pieces. The empty set comes first.

```python
>>> from multiinterval import MultiInterval
>>> sets = [MultiInterval(1, 3), MultiInterval(0, 2), MultiInterval(0, 1) | MultiInterval(5), MultiInterval()]
>>> for s in sorted(sets, key=lambda s: s.sort_key):
...     print(s)
{}
{ [0, 1] , [5] }
[0, 2]
[1, 3]

```

For the larger of two unknown values, use `maximum()`: every `max(x, y)`. A comparison with a plain number works too.
`x in A` asks whether the number `x` is in `A`, and `B in A` whether the set `B` is a subset of `A`.

```python
>>> from multiinterval import MultiInterval
>>> a, b = MultiInterval(0, 2), MultiInterval(1, 3)
>>> print(a.maximum(b), a.minimum(b))
[1, 3] [0, 2]
>>> print(a < 5, 1 in a, MultiInterval(1, 2) in a, a in MultiInterval(1, 2))
TRUE True True False

```

## Format ends for display

A set takes no format spec: `f'{x:.3f}'` is a `TypeError`. `f'{x!s:>30}'` pads its text. Each end is a plain `int`,
`float` or `Fraction`, and all three take the `f`, `e` and `g` formats. `d` works for an `int` only, and an `int` too
large for a float raises `OverflowError`.

```python
>>> from multiinterval import MultiInterval
>>> x = MultiInterval(1, 2) / 3.0
>>> print(x)
[0.3333333333333333, 0.6666666666666666]
>>> f'[{x.inf:.3f}, {x.sup:.3f}]'            # the nearest, not an enclosure
'[0.333, 0.667]'

```

Formatting rounds each end to nearest, so the text can leave points out. `[1.0004, 2.9996]` shows as
`[1.000, 3.000]`: wider, which is fine. But `[0.9996, 3.0004]` shows as `[1.000, 3.000]` too, which does not hold
the set.

Where the shown interval must still enclose the set, round the lower end down and the upper end up, in exact
arithmetic. This helper does that. It raises `ValueError` when an end's digits before the point, plus the decimals
shown, are more than 4300, which is Python's limit on writing an int.

```python
>>> import math
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval
>>> def show(x, places=3):
...     scale = 10 ** places
...     def end(v, towards):
...         if v in (-math.inf, math.inf):
...             return str(v)
...         return format(Fraction(towards(Fraction(v) * scale), scale), f'.{places}f')
...     return ' '.join(f'{"[" if p.inf_closed else "("}{end(p.inf, math.floor)}, '
...                     f'{end(p.sup, math.ceil)}{"]" if p.sup_closed else ")"}' for p in x) or '{}'
>>> show(MultiInterval(0.9996, 3.0004))
'[0.999, 3.001]'
>>> show(1 / MultiInterval(-3, 3))
'[-inf, -0.333] [0.333, inf]'

```

## Save and reload a set

Use `repr` or `pickle`. The `repr` of a set evaluates back, and `str` is what `parse` reads.

```python
>>> import pickle
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval
>>> x = MultiInterval(Fraction(1, 3), 2) | MultiInterval(5)
>>> repr(x)
"MultiInterval.parse('{ [1/3, 2] , [5] }')"
>>> eval(repr(x)) == x, MultiInterval.parse(str(x)) == x, pickle.loads(pickle.dumps(x)) == x
(True, True, True)

```

`str` does not record the class. Read it with `OutwardMultiInterval.parse` to get an `OutwardMultiInterval`.

Two kinds of `str` cannot always be read back:

* A `DateTimeInterval` or `TimeDeltaInterval` has no `parse`: its `str` is for reading only. Use `repr` (with
  `datetime`, `math`, `zoneinfo` and the package's names imported) or `pickle`.
* `str` of a `DecoratedInterval` is `<set>_<decoration>`. `text_to_decorated_interval` does not always read it, and
  does not always read it as the same value. The [IEEE 1788 page](ieee-1788.md#reading-back-a-decorated-interval)
  says why. Use `repr` or `pickle`, or split the text at the last `_`:

```python
>>> import math
>>> from multiinterval import DecoratedInterval, MultiInterval, text_to_decorated_interval
>>> d = DecoratedInterval(MultiInterval(1, math.inf))
>>> print(d, text_to_decorated_interval(str(d)))       # not the same set
[1, inf]_dac [1, inf)_dac
>>> body, _, decoration = str(d).rpartition('_')       # or OutwardMultiInterval.parse
>>> DecoratedInterval(MultiInterval.parse(body), decoration) == d
True

```

## Invert a function

A **reverse operation** answers "which `t` give a value in `c`?". `sqr_rev(c)` finds the `t` with `t ** 2` in `c`,
`mul_rev(b, c)` those with `t * y` in `c` for some `y` in `b`, and `sin_rev(c, x)` those in `x` with `sin t` in `c`.

```python
>>> from multiinterval import MultiInterval as MI
>>> from multiinterval import sqr_rev, mul_rev, sin_rev
>>> print(sqr_rev(MI(1, 4)))         # reverse ops: the t with t ** 2 in [1, 4]
{ [-2, -1] , [1, 2] }
>>> print(mul_rev(MI(-1, 1), MI(1, 2)))   # the t with t * y in [1, 2] for some y in [-1, 1]
{ (-inf, -1] , [1, inf) }
>>> print(sin_rev(MI(0), MI(-1, 7)))  # the t in [-1, 7] with sin t = 0: 0 exact, pi and 2 pi enclosed
{ [0] , (3.141592653589793, 3.1415926535897936) , (6.283185307179586, 6.283185307179587) }

```

The second argument of `sin_rev` limits the search. Without it the search is over everything, and a periodic function
then gives only a hull (the smallest single interval holding every answer), with a `HullWarning`. The rules, including
what happens with a float point, are in the [reference](reference.md#reverse-operations).

## Solve an equation

`newton(f, X)` returns intervals that between them hold every zero of `f` in the set `X`. Each result is a `Root`: an
`interval`, and `unique`. `unique` `True` means exactly one zero in that interval is proved. `unique` `False` is a
place where a zero could not be ruled out or proved single: it may hold one, several or none. The results are a
`Roots`, a tuple that also has `.proved`, `.unproved`, `.enclosure` and `.stopped_early`. `solve(F, xs)` does the
same for a square system.

Inside `f`, call functions as methods: `t.sin()`, `t.exp()`, `t.sqrt()`. `math.sin(t)` raises `TypeError`.

```python
>>> from multiinterval import MultiInterval as MI
>>> from multiinterval import derivative, newton
>>> for root in newton(lambda t: t ** 2 - 2, MI(-10, 10)):   # every zero, each proved unique
...     print(root.unique, root.interval)
True (-1.4142135623730951, -1.414213562373095)
True (1.414213562373095, 1.4142135623730951)

```

```python
>>> from multiinterval import MultiInterval as MI
>>> from multiinterval import gradient, solve
>>> for root in solve(lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [MI(-10, 10), MI(-10, 10)]):
...     print(root.unique, *root.box)                            # a square system
True (-0.7071067811865476, -0.7071067811865475) (-0.7071067811865476, -0.7071067811865475)
True (0.7071067811865475, 0.7071067811865476) (0.7071067811865475, 0.7071067811865476)

```

An equation `g(t) = h(t)` is the zeros of `g(t) - h(t)`. An empty result proves there is no zero in `X`.

**What could not be settled stays in the results.** `.proved` holds the roots with exactly one distinct zero each,
`.unproved` the rest, and `.enclosure` is their union, one set that holds every zero. Here the double zero at 1 is
proved, and the double zeros at plus and minus the square root of 2 are not:

```python
>>> from multiinterval import MultiInterval, newton
>>> roots = newton(lambda t: (t - 1) ** 2 * (t ** 2 - 2) ** 2, MultiInterval(-10, 10))
>>> [root.unique for root in roots]
[False, True, False]
>>> print(*(root.interval for root in roots.proved))
[1]
>>> [round(float(root.interval.mid()), 6) for root in roots.unproved]
[-1.414214, 1.414214]
>>> roots.stopped_early
False

```

Do not keep `.proved` alone and drop the rest: a zero in an unproved root would be lost.

**`X` may be unbounded.** Over all the real numbers, `t.exp() - 3 * t` gives its two zeros, proved, and one unproved
root far out, where `f` overflows and nothing can be said of it. A bounded `X` leaves that out:

```python
>>> from multiinterval import MultiInterval, REALS, newton
>>> [root.unique for root in newton(lambda t: t.exp() - 3 * t, REALS)]
[True, True, False]
>>> [root.unique for root in newton(lambda t: t.exp() - 3 * t, MultiInterval(-10, 10))]
[True, True]

```

See
[derivatives and solving](reference.md#derivatives-and-solving) for `tol`, `max_steps` and what `f` may use.

## Differentiate a function

`derivative(f, X)` encloses `f'` over the set `X`. `gradient(f, xs)` gives every partial derivative at once. Both
work by automatic differentiation: `f` must be built from the library's operations, with functions as methods
(`t.sin()`, not `math.sin(t)`).

```python
>>> from multiinterval import MultiInterval as MI, derivative
>>> print(derivative(lambda t: t ** 3 - 2 * t, MI(-1, 2)))   # forward-mode autodiff over a set
[-2, 10]

```

```python
>>> from multiinterval import MultiInterval as MI, gradient
>>> print(*gradient(lambda x, y: x * y ** 2, [MI(1, 2), 3]))     # one pass, both partials at once
[9] [6, 12]

```

With floats, a `MultiInterval` derivative can be wrong. Use `OutwardMultiInterval` for an enclosure:
[why](reference.md#derivatives-to-nearest-can-be-wrong).

## Work with dates and times

`DateTimeInterval` is a set of moments and `TimeDeltaInterval` a set of durations. A `date` stands for the whole day.

```python
>>> import datetime, math
>>> from zoneinfo import ZoneInfo
>>> from multiinterval import DateTimeInterval as DTI, TimeDeltaInterval as TDI
>>> mon, tue = datetime.date(2024, 1, 1), datetime.date(2024, 1, 2)
>>> print(DTI(mon, tue))                       # a closed date end: through that day
[2024-01-01 00:00:00, 2024-01-03 00:00:00)
>>> DTI(mon) | DTI(tue) == DTI(mon, tue), DTI(mon).total_duration   # days tile
(True, datetime.timedelta(days=1))
>>> work = DTI(datetime.datetime(2024, 1, 1, 9), datetime.datetime(2024, 1, 1, 17))
>>> work - datetime.datetime(2024, 1, 1)
TimeDeltaInterval(datetime.timedelta(seconds=32400), datetime.timedelta(seconds=61200))
>>> print(work < datetime.datetime(2024, 1, 1, 12))      # pointwise, a TruthSet
BOTH
>>> until_noon = DTI(-math.inf, datetime.datetime(2024, 1, 1, 12))
>>> until_noon.inf, until_noon.inf < datetime.datetime.min
(-inf, True)
>>> DTI(datetime.datetime(2024, 1, 1, 8, tzinfo=ZoneInfo('Asia/Singapore'))) == \
...     DTI(datetime.datetime(2024, 1, 1, tzinfo=datetime.timezone.utc))   # the same instant
True
>>> TDI(datetime.timedelta(hours=1), datetime.timedelta(hours=3)) / datetime.timedelta(minutes=30)
MultiInterval.parse('[2, 6]')
>>> third = TDI(datetime.timedelta(seconds=1)) / 3
>>> third.inf
Traceback (most recent call last):
ValueError: 1/3 s is not a whole number of microseconds, so it has no datetime or timedelta; `inf_seconds` gives it exactly
>>> third.inf_seconds
Fraction(1, 3)

```

The rules for naive and aware times are in the [reference](reference.md#time).

## Use numpy

numpy is optional: the library never imports it on its own. A ufunc such as `np.sin` calls the set's own method, and
an array meets a set element by element.

```python
>>> import numpy as np
>>> from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI
>>> np.float32(0.1) + MI(0)                        # the double a float32 holds, exactly
MultiInterval.parse('[0.10000000149011612]')
>>> np.arcsin(MI(0, 1)) == MI(0, 1).asin()
True
>>> np.hypot(MI(0.1), OMI(0.1)) == MI(0.1).hypot(OMI(0.1)) == OMI(0.1).hypot(MI(0.1))
True
>>> print(np.fmin(MI(1, 2), 1.5))
[1, 1.5]
>>> print(*(np.linspace(0, 1, 3) + MI(1, 2)))       # elementwise, an object array
[1.0, 2.0] [1.5, 2.5] [2.0, 3.0]
>>> arr = np.array([MI(1, 2), MI(3)])              # two elements, not their pieces
>>> arr.shape, arr == MI(3), MI(3) in arr
((2,), array([False,  True]), True)
>>> print(*np.frompyfunc(MI.asin, 1, 1)(np.array([MI(0), MI(1)])))
[0] (1.5707963267948966, 1.5707963267948968)

```

Every rule is in the [reference](reference.md#numpy-and-pandas).

## Use pandas

pandas is optional too. A column holds sets as its elements (`pd.Series([A, B])`, `pd.DataFrame({'a': [A, B]})`,
`df['c'] = [A] * len(df)`), and a `Series` of a numpy dtype meets a set elementwise, in either order.

**Do not apply an operator between a whole `DataFrame` and a set.** pandas takes a set for the list of its pieces.
Go through the columns or the elements instead:

```python
>>> import pandas as pd
>>> from multiinterval import MultiInterval as MI
>>> df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})
>>> A = MI(0, 1) | MI(5)
>>> print(*(df['a'] + A))                          # a Series: elementwise
{ [1, 2] , [6] } { [2, 3] , [7] }
>>> by_column, by_element = df.apply(lambda c: c + A), df.map(lambda x: x + A)
>>> print(*by_column['b'])
{ [3, 4] , [8] } { [4, 5] , [9] }
>>> bool((by_column == by_element).all(axis=None))
True

```

Which operations fail, and how, is in the [reference](reference.md#numpy-and-pandas).

## Use the faster backend

`pip install "multiinterval[fast]"` adds gmpy2. It is off until you set the environment variable
`MULTIINTERVAL_BACKEND` to `gmpy2`, or to `auto` (gmpy2 when it imports, else the pure Python path, silently), before
`import multiinterval`.

It computes the same doubles as the default pure Python path, only faster: a few times for the elementary functions at
a float, less over a whole set, little for arithmetic. Open and closed ends are the same too, so every result is the
same either way, with [one exception](reference.md#backends).

```python
>>> from multiinterval import OutwardMultiInterval
>>> OutwardMultiInterval(0.5, 2.0).exp()
OutwardMultiInterval.parse('(1.648721270700128, 7.38905609893065)')
>>> OutwardMultiInterval(0.1) + 0.2
OutwardMultiInterval.parse('(0.3, 0.30000000000000004)')

```

When you report a result, say which backend computed it: `multiinterval.backend.name()` is `'python'` or `'gmpy2'`.

## Handle warnings and errors

A lossy or surprising step warns with a subclass of `IntervalWarning`. Use Python's `warnings` module to silence
one kind, or to turn it into an error. The warning's `operands` holds the values it is about, as strings.

```python
>>> import warnings
>>> from multiinterval import MultiInterval, DomainClippedWarning
>>> with warnings.catch_warnings():
...     warnings.simplefilter('error', DomainClippedWarning)
...     try:
...         MultiInterval(-4, 4).sqrt()
...     except DomainClippedWarning as warned:
...         print(warned)
sqrt: points outside its domain [0, inf] were dropped

```

Invalid input raises instead. `MultiInterval(2, 1)` is a `ValueError`. The kinds are listed in the
[reference](reference.md#warnings-and-errors).
