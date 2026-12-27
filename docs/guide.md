# multiinterval guide

How the library behaves, with examples. Every example here runs as a test. For each name's signature and docstring
see the [API reference](https://averykhoo.github.io/multiinterval/multiinterval.html); `help()` shows the same text.
What changed between releases is in the [changelog](https://github.com/averykhoo/multiinterval/blob/master/CHANGELOG.md).

## contents

* [install and python version](#install-and-python-version)
* [a tour](#a-tour)
* [values](#values)
* [set algebra](#set-algebra)
* [comparisons and relations](#comparisons-and-relations)
* [printing, parsing and formatting](#printing-parsing-and-formatting)
* [arithmetic](#arithmetic)
* [powers](#powers)
* [functions](#functions)
* [rounding](#rounding)
* [reverse operations](#reverse-operations)
* [decorated intervals](#decorated-intervals)
* [derivatives and solving](#derivatives-and-solving)
* [time](#time)
* [numpy and pandas](#numpy-and-pandas)
* [warnings and errors](#warnings-and-errors)
* [a faster backend](#a-faster-backend)
* [ieee 1788](#ieee-1788)
* [departures from ieee 1788](#departures-from-ieee-1788)
* [stability](#stability)

## install and python version

```
pip install multiinterval          # pure python, no dependencies
pip install "multiinterval[fast]"  # adds gmpy2, for the optional faster backend
```

Python 3.12.5 or later, and the `.5` matters. On python 3.12.0 to 3.12.4 (and on 3.11), `Fraction.__pow__` turns its
base into a float before this library sees it, so a `Fraction` raised to an interval is computed from a rounded base:
`Fraction(1, 3) ** OutwardMultiInterval(2)` gives `(0.11111111111111109, 0.1111111111111111)`, which does not contain
1/9. From 3.12.5 it is exactly `[1/9]`. The library cannot detect or undo this, and gives no warning.

If you force an install on an older 3.12 anyway (`pip install --ignore-requires-python`), expect `Fraction ** interval`
to be off, for every class here (`MultiInterval`, `OutwardMultiInterval`, `DecoratedInterval`, `Dual`,
`ieee1788.Interval`): usually in the last digit, but a base too small or too big for a float becomes 0 or raises
`OverflowError`, and an outward or 1788 result may not enclose the true value. Put the base in an interval first and it
is right: `OutwardMultiInterval(Fraction(1, 3)) ** 2`. No other operator is affected, and it is the only fault the test
suite showed on 3.12.3 (2026-12-22); those versions are not tested otherwise.

## a tour

`MultiInterval` is a finite union of disjoint intervals over the affine extended reals, each piece open or closed at
either end. `MultiInterval(a, b)` is `[a, b]`, `MultiInterval(a)` the point `[a]`, `MultiInterval()` the empty set, and
`MultiInterval.parse('[0, 1) | (2, 3]')` reads text.

Sets are built from pieces, and a set can come apart into several.

```python
>>> from multiinterval import MultiInterval as MI
>>> x = MI(0, 1, end_closed=False) | MI(2, 3, start_closed=False)
>>> x
MultiInterval.parse('{ [0, 1) , (2, 3] }')
>>> print(1 / MI(-2, 2))           # split at zero, the gap is kept
{ [-inf, -1/2] , [1/2, inf] }

```

Exact numbers stay exact; a float makes a float.

```python
>>> print(MI(1) / MI(3))           # int and Fraction stay exact
[1/3]
>>> print(MI(1.0) / 3)             # one float operand makes it a float
[0.3333333333333333]
>>> from fractions import Fraction
>>> print(MI(Fraction(1, 3), Fraction(2, 3)) + 0.0)   # to get floats back from exact ends, add 0.0
[0.3333333333333333, 0.6666666666666666]
>>> print(MI(0, 10) // 4)          # floor of the exact quotient, enumerated
{ [0] , [1] , [2] }

```

Comparisons ask about the points, and there are relations between whole sets and between their pieces.

```python
>>> print(MI(1, 3) < MI(2, 4))     # comparisons are pointwise
BOTH
>>> MI(1, 3).strictly_less(MI(2, 4))   # 1788's interval order, on the ends
True
>>> A = MI(0, 1) | MI(3, 5)
>>> [[r.name for r in row] for row in A.allen_matrix(MI(1, 4))]   # allen() of each pair of pieces
[['OVERLAPS'], ['OVERLAPPED_BY']]
>>> sorted(r.name for r in A.allen_relations(MI(2, 6) | MI(8, 9)))   # the relations holding
['BEFORE', 'DURING']

```

A set also has a size, a midpoint and the like.

```python
>>> print(MI(0, 1).interior)           # every end opened
(0, 1)
>>> x.size
Size(rays=0, length=2, points=0)
>>> y = MI(-3, -2) | MI(2, 3)
>>> y.mid(), y.wid(), y.mig()      # mid and wid of the hull, mig of the set
(0, 6, 2)
>>> print(MI(0, 10).cancel_minus(MI(1, 3)))   # the largest X with [1, 3] + X inside [0, 10]
[-1, 7]

```

Functions return the values attained.

```python
>>> print(MI(0, 3).sqrt())           # sqrt(3) is irrational: its enclosure's upper end, open
[0, 1.7320508075688774)
>>> print(MI(1, 8).log(2))           # exact where the value is rational
[0, 3]
>>> print(MI(1, 2).tan())            # a pole inside the piece: both sides, both infinities
{ [-inf, -2.185039863261519) , (1.557407724654902, inf] }

```

Reverse operations ask which inputs give a value.

```python
>>> from multiinterval import sqr_rev, mul_rev, sin_rev
>>> print(sqr_rev(MI(1, 4)))         # reverse ops: the t with t ** 2 in [1, 4], not 1788's hull
{ [-2, -1] , [1, 2] }
>>> print(mul_rev(MI(-1, 1), MI(1, 2)))   # the t with t * y in [1, 2] for some y in [-1, 1]
{ (-inf, -1] , [1, inf) }
>>> print(sin_rev(MI(0), MI(-1, 7)))  # the t in [-1, 7] with sin t = 0: 0 exact, pi and 2 pi enclosed
{ [0] , (3.141592653589793, 3.1415926535897936) , (6.283185307179586, 6.283185307179587) }

```

Step functions list integers, and the outward class rounds so that the exact result is enclosed.

```python
>>> import math
>>> print(math.floor(MI(-1.5, 1.5)))  # the integers it attains, exact, as python's math.floor gives ints
{ [-2] , [-1] , [0] , [1] }
>>> from multiinterval import OutwardMultiInterval as OMI
>>> print(OMI(0.1) + 0.2)            # outward rounding: the exact sum is strictly between
(0.3, 0.30000000000000004)

```

IEEE 1788's text forms and decorations:

```python
>>> from multiinterval import text_to_interval, text_to_decorated_interval, DecoratedInterval
>>> print(text_to_interval('[0.1, infinity]'))   # 1788's literals, read exactly; an infinite end open
[1/10, inf)
>>> text_to_interval('[2, 1]')                   # 1788's UndefinedOperation raises
Traceback (most recent call last):
    ...
multiinterval.errors.UndefinedOperationError: invalid 1788 interval literal '[2, 1]': the lower bound exceeds the upper
>>> d = text_to_decorated_interval('[1, 4]_com')
>>> print(d.sqrt())                              # decorations propagate as 1788's do
[1, 2]_com
>>> print(d / DecoratedInterval(MI(-1, 1)))      # 1/0 is outside the domain: trv
{ [-inf, -1] , [1, inf] }_trv

```

Derivatives, and every zero of a function or a system:

```python
>>> from multiinterval import derivative, newton
>>> print(derivative(lambda t: t ** 3 - 2 * t, MI(-1, 2)))   # forward-mode autodiff over a set
[-2, 10]
>>> for root in newton(lambda t: t ** 2 - 2, MI(-10, 10)):   # every zero, each proved unique
...     print(root.unique, root.interval)
True (-1.4142135623730951, -1.414213562373095)
True (1.414213562373095, 1.4142135623730951)
>>> from multiinterval import gradient, solve
>>> print(*gradient(lambda x, y: x * y ** 2, [MI(1, 2), 3]))     # one pass, both partials at once
[9] [6, 12]
>>> for root in solve(lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [MI(-10, 10), MI(-10, 10)]):
...     print(root.unique, *root.box)                            # a square system: krawczyk proves
True (-0.7071067811865476, -0.7071067811865475) (-0.7071067811865476, -0.7071067811865475)
True (0.7071067811865475, 0.7071067811865476) (0.7071067811865475, 0.7071067811865476)

```

And 1788's own answers, from the separate layer.

```python
>>> from multiinterval import ieee1788                 # 1788's own answers, as a thin layer
>>> from multiinterval.ieee1788 import Interval
>>> Interval(1, 2) / 10                            # binary64, rounded outward
Interval(0.09999999999999999, 0.2)
>>> ieee1788.cancel_minus(Interval(0, 1), Interval(0, 2))   # 1788's "no answer"
Interval(float('-inf'), float('inf'))
>>> ieee1788.overlap(Interval(1, 2), Interval(2, 3))
<Overlap.MEETS: 'meets'>
>>> print(ieee1788.sqrt(Interval(-1, 4, 'com')), ieee1788.NAMES['mulRevToPair'](Interval(-1, 1), Interval(1, 2)))
[0.0, 2.0]_trv (Interval(float('-inf'), -1.0), Interval(1.0, float('inf')))

```

## values

`int` and `Fraction` are exact and never rounded. Floats go through the class's rounding (see [rounding](#rounding)).
Each end keeps its own type: a value computed from a float is a float, but what is known exactly stays exact, from float
operands too: the constants a function reaches (`abs(MI(-1.0, 1.0))` is `[0, 1.0]`, `MI(-1.0, 1.0).cos()` is
`[0.5403023058681398, 1]`) and the integers a step function lists; an end reached by an exact and a float value of one
number is exact. `-inf` and `inf` are ordinary points, so `[1, inf]` and `[1, inf)` are different sets, and `[inf]` is
a legal degenerate interval.

Two limits make a value that should be exact, or tight, come out otherwise. Both are fixed, not settings.

**A power too long to build** (past 2\*\*22 bits: pown, pow, `exp2`, `exp10`, and a literal's end whose magnitude is
`10**k` with `|k| > 1048576`, `2**k` with `|k| > 2097152` for a hex end, k the real magnitude, the mantissa's zeros
counted: `[1e100000000]` is `(MAX, inf)`, MAX being the largest double) becomes a float like an irrational value, with a
`PowerLimitWarning` (ignored by default; make it an error to forbid it).

**A value too close to call.** A power of exact operands, or any other value of an exact argument (`sin`, `log`,
`atan2`, ...), can be too close to a double (or to a midpoint of two) to round within a work budget (for a power: too
long to build, or irrational). The budget is about 2\*\*36 units, 17 s on one laptop; it counts work, never time, so
every machine gives up at the same place (`sin` at an exact argument whose value is within about 2\*\*-64000 of a double
is such a case). The library then gives up with a `PrecisionLimitWarning`, which is not ignored by default:

* a directed bound is the neighbouring double, at most one ulp wider than the tight one and still a valid bound;
* to nearest it is the even one of the two doubles around the value, within one ulp, and may not be the nearest (the
  [gmpy2 backend](#a-faster-backend) may give the tight one, without the warning);
* two ends of a piece of `cot`, `sec` or `csc` too close to order give the outer double, closed, with the same warning;
* a reverse op (`sin_rev`, `cosh_rev`, `pow_rev1`, ...) of a `MultiInterval` that cannot tell within the budget whether
  `x` holds a solution may leave out the double it rounds to, or hold one that none rounds to, with the same warning:
  the one-ulp bound does not cover that.

## set algebra

`| & ^ ~`, `difference()` (there is no set `-`: `-` subtracts values), `issubset()`, `in`, slicing `x[a:b]` (restricts
to `[a, b]`), `hull`, `interior` (every end opened), `expand()`, `size` (rays, length, extra endpoints: 1/2 for each
closed end, -1/2 for each open one; ordered lexicographically). `MultiInterval` is hashable and immutable.

## comparisons and relations

`< <= > >=` and `eq_pointwise()` compare the points, so they return a `TruthSet` (`TruthSet.TRUE`, `.FALSE`, `.BOTH`,
or `.NEITHER` for an empty operand; `repr` evaluates back, `print` shows the bare name). Ask it `.certainly` or
`.possibly`; using it in an `if` raises `ValueError` unless it holds exactly one value.

`before after adjoins overlaps contains within` return a bool; `allen()` gives the Allen relation of two one-piece
sets, and `allen_matrix()` and `allen_relations()` that of every pair of pieces, as a matrix or as the set of relations
holding; `weakly_less()` and `strictly_less()` are 1788's interval orders, on the ends (the hull's), and return a bool.

`==` asks whether two sets are the same, so `MultiInterval(1) == 1` is `False`, as `{1} == 1` is; `eq_pointwise(1)`
compares values and `1 in x` asks membership.

## printing, parsing and formatting

`repr` of a set evaluates back and `str` is what `MultiInterval.parse` reads. An int too long for python to write in
decimal (past `sys.get_int_max_str_digits()`, 4300 digits by default) is written in hex (`0x...`), which `parse` reads,
so neither `repr` nor `str` of a set, a time set or a `Size` raises; `parse` keeps python's limit on a decimal literal.
A number in that text is one python's `int`, `float` or `Fraction` reads, in ASCII digits (`-5`, `1_000`, `.5`,
`1e-05`, `1 / 3`, `inf`; also `∞` and hex), and two items need `,` `;` `|` or `∪` between them: white space only pads,
so `[1 2]`, `- 5` and `[0.1.2]` are `ValueError`s. A separator stands only between two items or two numbers, so a
trailing or doubled one is a `ValueError` too (`[1,]`, `{1,}`, `{1,,2}`), while `{}`, `[]` and blank text are the empty
set (the module `multiinterval.fmt` documents the grammar).

### what does not read back

* A `DateTimeInterval` or `TimeDeltaInterval` has no `parse`: its `str` is for reading only. `repr` evaluates back
  (with `datetime`, `zoneinfo` and the package's names imported), and pickle works.
* `str` of a `DecoratedInterval` is `<set>_<decoration>`, which `text_to_decorated_interval` does not always read, and
  does not always read as the same value. It follows 1788's literal rules: one interval, not a union; no open end,
  under any decoration (`[1, 2)_trv` raises); no `{}` (`{}_trv` raises) and no point at infinity; no int so long that
  `str` writes it in hex. An infinite end written closed is read as open (`[1, inf]_dac` gives the set without the point
  `inf`, whose own text, with its open end, is then refused), and a float's digits are read as the exact decimal (`0.1`
  becomes `1/10`). Keep a value with `repr` or pickle, or split the text at the last `_`:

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

### rounded ends for display

A set takes no format spec: `f'{x:.3f}'` is a `TypeError`. `f'{x!s:>30}'` pads its text. Each end is a plain `int`,
`float` or `Fraction`, and all three take the `f`, `e` and `g` formats (`d` works for an `int` only, and an `int` too
large for a float raises `OverflowError`):

```python
>>> from multiinterval import MultiInterval
>>> x = MultiInterval(1, 2) / 3.0
>>> print(x)
[0.3333333333333333, 0.6666666666666666]
>>> f'[{x.inf:.3f}, {x.sup:.3f}]'            # the nearest, not an enclosure
'[0.333, 0.667]'

```

Formatting rounds each end to nearest, so the text can leave points out: `[1.0004, 2.9996]` shows as `[1.000, 3.000]`
(wider, fine), but `[0.9996, 3.0004]` shows as `[1.000, 3.000]` too, which does not hold the set. Where the shown
interval must still enclose it, round the lower end down and the upper end up, in exact arithmetic (this helper raises
`ValueError` for an end of more than 4300 digits, python's limit on writing an int):

```python
>>> import math
>>> from fractions import Fraction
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

## arithmetic

`+ - * /`, `reciprocal()`, `abs`, `**`, `%`, `//`, `divmod`, `minimum()`, `maximum()`, `fma()`, for every sign
combination including zero-crossing and infinite operands. A result is the set of values attained: an infinite endpoint
is closed exactly when it is attained, a pole at a closed zero attains the infinity of its piece's sign, and a box that
*is* an indeterminate point (`1/[0]`, `[0]*[inf]`, `[inf]-[inf]`) is empty with an `IndeterminateResultWarning`.

The expression is evaluated one operation at a time, so a variable that appears twice is treated as two: `x * x` on
`[-1, 1]` is `[-1, 1]`, while `x ** 2` is `[0, 1]`.

**Cancellation.** `A.cancel_minus(B)` is the Minkowski difference, the largest `X` with `B + X ⊆ A`, for any two sets
(`∅` when nothing fits); `A.cancel_plus(B)` is `A.cancel_minus(-B)`. These are 1788's `cancelMinus`/`cancelPlus` where
1788 has an answer, and a real set where it answers entire as "no answer". Exact for exact operands, outward an
enclosure of `X`.

## powers

A number exponent with an integral value is 1788's pown, over every base (`MI(-3, 1) ** 2` is `[0, 9]`); any other real
exponent, and every `MultiInterval` one, is 1788's pow, over the bases x > 0 and x = 0 where y > 0, the rest dropped
with a `DomainClippedWarning` (`MI(-3, 1) ** MI(2)` is `[0, 1]`). `2 ** A` is `MI(2) ** A`; 3-argument `pow` is
refused.

Both are correctly rounded with no libm, pown to nearest too (python's `float ** int` is libm's `pow` and can be an ulp
off). Exact operands give an exact power up to 2\*\*22 bits, the same limit for both: `MI(3) ** 70000` and
`MI(3) ** MI(70000)` are the same 110948-bit int; past it pown and pow give the tightest float enclosure, open, in both
classes (`MI(2) ** 2 ** 60` and `MI(2) ** MI(2 ** 60)` are `(MAX, inf)`; the float `MI(2.0) ** 2 ** 60` is `[inf]`,
rounded to nearest).

The nearest class overflows like any nearest result: the derivative of `Dual.variable(MI(2)) ** 2 ** 60` is `[inf]`
(2\*\*60 times `(MAX, inf)`), where the outward class keeps `(MAX, inf)`; use the outward class for a certified
derivative.

## functions

`sqrt`, `exp`, `exp2`, `exp10`, `expm1`, `log` (any base), `log2`, `log10`, `log1p`, `cbrt`, `rootn(n)`, `hypot`,
`sin`, `cos`, `tan`, `cot`, `sec`, `csc`, `asin`, `acos`, `atan`, `acot`, `atan2`, `sinh`, `cosh`, `tanh`, `coth`,
`sech`, `csch`, `asinh`, `acosh`, `atanh`, `acoth`, as methods; a pole inside a piece gives both infinities, as `1/x`
does. Values are correctly rounded by a pure-python evaluator (no libm, pown included), so they are the same on every
platform; an irrational value of an exact operand is its tightest float enclosure.

**Step functions.** `floor()`, `ceil()`, `trunc()`, `round(ndigits)`, `round_ties_away()`, `sign()`, and
`math.floor/ceil/trunc` and `round()` on a set: the values attained, listed up to 1000 of them, else their hull with a
`HullWarning`.

**Numbers of a set** (1788's numeric functions). `mid()`, `rad()`, `wid()` and `mid_rad()` of the hull, `mag()` and
`mig()` of the set. Exact for an exact operand; for a float one rounded as 1788 specifies (`mid` to nearest, `rad`,
`wid` and `mag` up, `mig` down), in both classes alike.

**Reductions** (1788's). `sum_()`, `sum_abs()`, `sum_sqr()`, `dot()` over sequences of numbers: the exact value,
rounded once to a float, to nearest by default or `rounding='down'` / `'up'`, so the order of the operands never
matters. Always a float, also for int and `Fraction` operands (an exact sum of exact numbers is python's `sum`).

## rounding

`MultiInterval` rounds a float result to nearest; `OutwardMultiInterval` rounds it outward to the tightest float
enclosure of the exact result, and an end that rounding moved is open. Mixing the two gives an `OutwardMultiInterval`,
by an operator or by a method taking another set (`MI(0.1).hypot(OMI(0.1))` is outward, as
`OMI(0.1).hypot(MI(0.1))`). Floats go through a rounding hook (the identity by default).

An end that only exact numbers give stays exact where it is rational, and a rounded end can lie an ulp past it. So in
the outward class `A ⊆ B` gives, for an `f` that works point by point (the ops and functions, not `finite`, the
complement, `^`, or the set that `difference`, `cancel_minus` or `cancel_plus` takes away), `f(A)` within
`f(B).rounded()`, the tightest double cover of `f(B)`, and is sure to lie within `f(B)` itself only when every finite
end of every operand is a float (`A.rounded()` makes them so, outward: round the inputs first, an exact constant too),
or when no end of `f(A)` was rounded (an overflow to `inf` is a rounding, and a rounded end counts also where it does
not show, because two parts of the image met over it and closed a gap). A result with a `HullWarning` or a
`PrecisionLimitWarning` is wider than its tightest, and can stick out further:

```python
>>> from fractions import Fraction
>>> from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI
>>> e = Fraction(1, 10**30)
>>> A, B = OMI(Fraction(1, 9) + e, 1), OMI(Fraction(1, 9), 1)   # every end exact, A inside B
>>> A.sqrt(), B.sqrt()                                          # sqrt(1/9 + e) is irrational: rounded down
(OutwardMultiInterval.parse('(0.3333333333333333, 1]'), OutwardMultiInterval.parse('[1/3, 1]'))
>>> A.sqrt().issubset(B.sqrt()), A.sqrt().issubset(B.sqrt().rounded())
(False, True)
>>> A.rounded().sqrt().issubset(B.rounded().sqrt())
True

```

To nearest, the ends are the exact result's, rounded. A closed end stays closed, and an open one is closed exactly
when the double it rounded to is itself in the exact result (for a reverse op, a solution in `x`):

```python
>>> A = MI(1.0, 2.0, start_closed=False, end_closed=False)
>>> A / 10                  # the exact result is (1/10, 1/5): the double 0.1 is above 1/10, 0.2 above 1/5
MultiInterval.parse('[0.1, 0.2)')
>>> from multiinterval import mul_rev
>>> mul_rev(10.0, A)        # the same set, asked backwards
MultiInterval.parse('[0.1, 0.2)')

```

So python's float answer at a point of an operand can be an open end's double and lie outside the result, at a closed
end of the operand too, when that double is not in the exact result: in `%`, in `//` where a quotient passes the largest
double, and in a reverse op beside an end of `x`:

```python
>>> MI(-0.3, -1e-20, start_closed=False) % 0.1, -1e-20 % 0.1     # -1e-20 mod 0.1 is just below 0.1
(MultiInterval.parse('[0.0, 0.1)'), 0.1)
>>> import warnings
>>> y = MI(0.0, 1e-10, start_closed=False)
>>> with warnings.catch_warnings(action='ignore'):           # a HullWarning: too many integers
...     MI(-1e300, -1.0) // y, -1e300 // 1e-10
(MultiInterval.parse('(-inf, -10000000000.0]'), -inf)

```

To nearest, as python's float, a value past the largest double is `inf` (`MultiInterval(1e308) * 10` is `[inf]`, the
point, so `& (0, inf)` leaves nothing); the outward class keeps it as `(MAX, inf)`.

## reverse operations

1788's reverse-mode functions answer "which `t` give a value in `c`?", as exact unions rather than 1788's hull. `x`
limits the search and defaults to `[-inf, inf]`; an irrational end is its tightest float enclosure, open.

* `sqr_rev(c, x)`, `abs_rev(c, x)`, `pown_rev(c, n, x)`, `cosh_rev(c, x)` are the set `{t ∈ x : f(t) ∈ c}`
  (`sqr_rev(MI(1, 4))` is `[-2, -1] ∪ [1, 2]`).
* `mul_rev(b, c, x)` is `{t ∈ x : t * y ∈ c for some y ∈ b}`, the values that solve `t * b ∋ c`
  (`mul_rev(MI(-1, 1), MI(1, 2))` is `(-inf, -1] ∪ [1, inf)`, where 1788's `mulRev` gives entire and `mulRevToPair` the
  two pieces); `0 * inf` has no value, as in `*`.
* `sin_rev(c, x)`, `cos_rev(c, x)`, `tan_rev(c, x)` are `{t ∈ x : f(t) ∈ c}`, the exact pieces over a bounded `x`
  (`sin_rev(MI(Fraction(1, 2), 1), MI(0, 20))` has 4); past 1000 pieces, or over an unbounded `x` (the default), their
  hull with a `HullWarning`. ±inf and tan's poles have no value, so they are in no preimage.
* `pow_rev1(b, c, x)` is the bases `{t ∈ x : t ** y ∈ c for some y ∈ b}` and `pow_rev2(a, c, y)` the exponents
  `{s ∈ y : t ** s ∈ c for some t ∈ a}`, with the library's pow (`pow_rev1(MI(-1, 1), MI(2))` is `(0, 1/2] ∪ [2, inf)`,
  `pow_rev2(MI(4), MI(2))` is `[1/2]`); exact where rational, else the tightest float enclosure, open.

The reverse ops meet `x` before rounding, as 1788 does: to nearest, with a float operand, the result is the rounding of
the solutions that lie in `x`, so it is empty exactly when none does. Where they round onto a double that `x` excludes,
the result can hold it.

**A float point `x` can give the empty set.** A float `x` is the exact number it holds, so a rounded solution passed
back as a point usually holds none; to ask whether it is the double nearest one, meet `x` afterwards. That works only
to nearest with a float among the other operands (`a`, `b`, `c`): with exact ones, or an `OutwardMultiInterval`, a
solution that is no double stays an open enclosure and the meet is empty too.

```python
>>> from multiinterval import MultiInterval as MI, mul_rev, sqr_rev
>>> mul_rev(3.0, 1.0, 1 / 3)       # the double 1/3 is below 1/3
MultiInterval.parse('{}')
>>> sqr_rev(2.0) & MI(2 ** 0.5)    # round first, then x
MultiInterval.parse('[1.4142135623730951]')
>>> print(sqr_rev(2) & MI(2 ** 0.5))    # an exact c: the meet is empty
{}

```

Far out, an interval `x` can still return its end doubles, because solutions inside it round to them
(`sin_rev(0.5, MI(1e299, 1e300))` is `[1e+299, 1e+300]`).

## decorated intervals

**1788's constructors.** `text_to_interval()` reads 1788's interval literals (`[1, 2]`, `[1,]`, `[entire]`,
`3.56?1e2`, hex and `p/q` numbers), a syntax separate from `MultiInterval.parse`; `nums_to_interval()` takes two
bounds. Both give the exact set with an infinite end open, as 1788 reads one, and raise `UndefinedOperationError` (a
`ValueError`) on invalid input, where 1788 signals `UndefinedOperation`. The exception to "exact" is a literal's power
too long to build, whose end is its open float enclosure, with a `PowerLimitWarning`; two such ends in two bases are
ordered exactly, equal ones a point, up to a size, and only a decimal end within 2\*\*-8000 of a hex one, past that
size, is refused as "too close to order".

**Decorations.** `DecoratedInterval(x)` is a set with 1788's best decoration for it (`Decoration.COM`, `DAC`, `DEF`,
`TRV`; there is no NaI and no `ill`); `set_dec()` sets one as 1788 does, demoting it where it cannot fit; `.interval`
and `.decoration` are its parts; `text_to_decorated_interval()` (`"[1, 2]_def"`) and `nums_to_decorated_interval()` are
the decorated constructors. The core `MultiInterval` stays undecorated; a `DecoratedInterval`'s own arithmetic,
functions, step functions, `%`, `//` and set operations compute the core's set and propagate the decoration as 1788 does
(the weakest of the operands' and the op's own on the operands' sets:
`DecoratedInterval(MI(1, 2)) / DecoratedInterval(MI(0, 1))` is `[1, inf]_trv`). The reverse ops take `DecoratedInterval`
operands too and decorate the result trv, as 1788 does.

## derivatives and solving

**Automatic differentiation.** `Dual.variable(X)` and the ops on it (`+ - * / **`, `abs`, `reciprocal`, the elementary
functions of one argument) carry a derivative beside the value, each a set, by the chain rule over the library's own
ops. `Dual.constant(c)`, for a set or a number, is a constant; in the function given to `newton` or `solve`, write a
number bare. `derivative(f, X)` encloses `f'` at the points of `X` where every op of `f` is differentiable at its
argument. Elsewhere `f'` can be missing, even where `f` itself is differentiable (`x.cbrt() * x` at 0 gives `{}`, not
0). With `DecoratedInterval` parts the decorations prove `f` C¹ on `X` (dac or better on both), so nothing is missing,
except at an isolated point of `X`, where every function is continuous (`abs` at `[0]` alone is dac); an enclosure of
`f'` alone does not. Points outside an op's domain give no derivative (`log` over `[-2, 1]` has `[1, inf]`).

**Nesting.** Derivatives nest to any depth: an inner `derivative`, `gradient` or `jacobian` may use the outer `Dual`,
and may be taken at it, so `derivative(lambda x: x * derivative(lambda y: x * y, 1), 3)` is `[6]` and
`derivative(lambda x: derivative(lambda y: y ** 3, x), 2)` is the second derivative `[12]`. At a number an inner one
computes in the outer one's class, so it encloses where that does. `newton` and `solve` take functions with derivatives
inside; one of them inside a derivative raises `NestedDerivativeError` (a `TypeError`) where its function uses the outer
`Dual`, as does a `Dual` made by hand that may be of either derivative, and one kept from a derivative that is over (by
a
cache keyed by `x.value`, say) and used in a later one. A function cached with `functools.lru_cache` must not serve both
`MultiInterval` and `OutwardMultiInterval` unless `typed=True`, since the two compare equal. An outer `x.value` in the
inner function is not seen: it gives the right inner derivative, but drops its dependence on x, so the outer derivative
is wrong and `newton` or `solve` over such a function can lose zeros.

**To nearest, a derivative can be wrong.** A step that leaves the doubles does it: one that underflows to 0.0 stays 0
times a factor that has overflowed (`derivative(lambda x: (1000 + x * 1e-200 * 1e-200).exp(), MI(1.0))` is `[0.0]`, the
true value about 2e34); a first derivative can come out infinite (`t * (t * 1e200).log()` at 1e200, truly about 923);
and a second or third (nested) one with factors above about 1e154 can come out empty or infinite. `derivative`,
`gradient` and `jacobian` may give an `IndeterminateResultWarning` for a kept 0.0 (some zeros that are exact too, as
that of `x * 1.0 - x`) or a nested derivative infinite after an overflow; a wrong result can come without one.
`OutwardMultiInterval` gives an enclosure.

**Interval newton.** `newton(f, X)` returns `Root(interval, unique)`s (frozen dataclasses that unpack as
`interval, unique = root`) holding every zero of `f` in `X` (any multi-interval, unbounded included), `unique` when
exactly one zero is proved. Its step is `m + mul_rev(F', -f(m))`, so where the derivative's set holds 0 one step cuts
the
piece in two, where a connected interval type would get the hull; the step runs only where the decorations prove `f` C¹,
elsewhere the pieces are pruned by range and bisected. It computes in `OutwardMultiInterval`, so every root encloses.
Where `f` is zero on a whole interval (`abs(x) - x` on `[0, 1]`) the zeros are covered by many abutting roots of width
up to `tol`. `newton` and `solve` stop at `max_steps` (10000 pieces or boxes) with every zero still enclosed but not
narrowed to `tol`, and give a `StepLimitWarning` (not for a `max_steps` below the default, which is a budget you chose).

**Several variables.** `gradient(f, xs)` and `jacobian(F, xs)` are one pass of forward-mode autodiff, the n partials
carried side by side. `solve(F, xs)` returns `RootBox(box, unique)`es (frozen dataclasses, unpacking as
`box, unique = root_box`) holding every zero of a square system `F` in the box `xs`: gauss-seidel with `mul_rev` narrows
(a partial holding 0 splits the box in one step), krawczyk's test proves a zero unique, on the closed hull and, for a
converged box, once more on the box inflated within the part of the input it stands for; a zero at a simple rational is
output as that exact point. The step runs only where the decorations prove `F` C¹ on the box.

## time

`DateTimeInterval` and `TimeDeltaInterval` are sets of instants and of durations, immutable and hashable, thin wrappers
over a `MultiInterval` of exact seconds with its set algebra, relations and `TruthSet` comparisons, and datetime and
timedelta arithmetic (`dt - dt` is a `TimeDeltaInterval`, `td / td` a `MultiInterval`).

* A naive datetime is wall-clock time (never `timestamp()`), an aware one its UTC instant, and the two never mix
  (`TypeError`); aware ends in different zones do, one zone kept for display, and aware arithmetic is in elapsed time
  (across a DST change `t + 1 day` is 24 h later, where python's aware `+` keeps the wall time).
* A `date` is the half-open day `[d 00:00, d+1 00:00)`, so days tile and a day is 86400 s; a datetime is an exact
  instant; two bounds are ordered as read (`DTI(noon, day)` is noon through that day).
* `NEG_INF` and `POS_INF` are the infinite ends, ordered against every time type.
* Nothing is rounded: an end that is no whole number of microseconds raises when read out as a datetime, and
  `inf_seconds`, `sup_seconds` and `seconds` give it exactly.
* pandas' `Timestamp` and `Timedelta` are read exactly in their unit, `NaT` is refused (a `ValueError`, in every
  operator
  too), numpy's `datetime64`/`timedelta64` are a `TypeError`, and `to_pandas()` / `from_pandas()` convert one bounded
  piece to and from a `pd.Interval`; the library never imports pandas otherwise.
* `str` is for reading; nothing parses it back (see [what does not read back](#what-does-not-read-back)).

One limit: with a pandas `Timedelta` on the left of `%` or `divmod`, pandas computes `x - (x // A) * A` itself, a sound
but wider set; write `TDI(x) % A`, which is exact.

```python
>>> import datetime
>>> from zoneinfo import ZoneInfo
>>> from multiinterval import DateTimeInterval as DTI, TimeDeltaInterval as TDI, NEG_INF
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
>>> until_noon = DTI(NEG_INF, datetime.datetime(2024, 1, 1, 12))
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

## numpy and pandas

Both are optional: the library never imports them on its own.

A numpy scalar is a python number to every op (`np.float32(0.1)` is the double it holds; an `np.longdouble` wider than a
double is exact, as any foreign real). Ufuncs on a set are its methods (`np.sin(A)` is `A.sin()`, `np.arcsin(A)` is
`A.asin()`, `np.square(A)` is `A ** 2`, `np.fmin` is `minimum`, a nan refused as everywhere) or python's operators
(`np.add(M, O)` is `M + O`), anything else a `TypeError`. An ndarray meeting a set is elementwise into an object array,
and `==` into a bool array, as numpy compares any element type (each element structurally); `np.array([A, B])` holds the
sets as elements. An array of `timedelta64` or `datetime64`, any unit, is refused as its scalars are, but by `==`.
`np.asarray(x, dtype=float)` rounds each point to nearest, in both classes. The 1788 layer's `Interval` is a scalar to
numpy: operators with numpy scalars work, ufuncs do not. Object arrays of sets run numpy's own loops, which look for
numpy's names (`np.arcsin(arr)` and `np.round(A)` are TypeErrors; `np.frompyfunc` reaches the method):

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

**pandas** columns hold sets as elements (`pd.Series([A, B])`, `pd.DataFrame({'a': [A, B]})`,
`df['c'] = [A] * len(df)`), and a `Series` of a numpy dtype meets a set elementwise, in either order (for `Int64` or
`Float64` use `map`). A `DataFrame` does not: pandas takes a set for the list of its pieces and matches it to the
columns, so `df + A`, `A + df`, `df == A` and `np.add(df, A)` are a `RecursionError` or a `ValueError`. Go through the
columns (`df.apply(lambda c: c + A)`) or the elements (`df.map(lambda x: x + A)`). A bare set is no column either: write
`pd.Series([A])` for `pd.Series(A)`, `[A] * len(df)` for `df['c'] = A`, and `pd.DataFrame({'a': [A, B]})` for
`pd.DataFrame([A, B])`, which spreads the pieces over columns. With a `DateTimeInterval` or `TimeDeltaInterval` use
`map` for a `Series` too; a `DataFrame` operator can take their pieces column by column without an error (seen on pandas
3.0.5):

```python
>>> import pandas as pd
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

## warnings and errors

Every lossy or surprising step warns with a subclass of `IntervalWarning`: `DomainClippedWarning`,
`IndeterminateResultWarning`, `HullWarning`, `EmptySetPropagationWarning`, `PowerLimitWarning`,
`PrecisionLimitWarning`, `StepLimitWarning`. The text names the operation as you wrote it (`//`, `sqrt's derivative`),
where it is about one operation, and holds no values, so python's default filter shows one line's warning once; the
values it is about, where it is about particular ones, are strings in its `operands` (and, under an `error` filter, in a
note of the traceback).

1788's `UndefinedOperation` raises `UndefinedOperationError`, a `ValueError`, so a 1788 constructor or
`DecoratedInterval` given invalid input stops, as `MI(2, 1)` does; hence there is no NaI. `PossiblyUndefinedOperation`
would be `PossiblyUndefinedOperationWarning`, an `IntervalWarning`, with the result returned; the exact parser can
always decide validity, so it is never emitted today.

## a faster backend

`pip install "multiinterval[fast]"` adds gmpy2, and `MULTIINTERVAL_BACKEND=gmpy2` (or `auto`: gmpy2 when it imports,
else the pure path, silently) picks it at `import multiinterval`. It computes the same doubles as the default
pure-python
path, only faster (a few times for the elementary functions at a float, less over a whole set, little for arithmetic),
and changes no flag, so every result is the same either way, with one exception: a value the pure path gives up on (a
`PrecisionLimitWarning`, under [values](#values)) gmpy2 may return as the tight double, without the warning. That is so
for the functions it answers in MPFR, at short exact dyadic arguments (up to 2\*\*20 bits; `atan`, `acot` and `atan2`:
any rational of that size).

```python
>>> from multiinterval import OutwardMultiInterval
>>> OutwardMultiInterval(0.5, 2.0).exp()
OutwardMultiInterval.parse('(1.648721270700128, 7.38905609893065)')
>>> OutwardMultiInterval(0.1) + 0.2
OutwardMultiInterval.parse('(0.3, 0.30000000000000004)')

```

Reporting a result, say which backend computed it: `multiinterval.backend.name()` is `'python'` or `'gmpy2'`.

## ieee 1788

1788 is not a runtime mode. Its own answers come from a separate thin layer: `from multiinterval import ieee1788` gives
1788's inf-sup binary64 intervals, bare and decorated, as one class, `ieee1788.Interval`, over the library: every set is
the library's, converted in by 1788's input rule and out by its output rule (attained infinities dropped, the hull
rounded outward to doubles, an infinite end open), with 1788's answer where it defines another (cancellation's "no
answer" is entire, touching intervals `meets`, `mul_rev_to_pair` decorated as the division, NaN for the numbers of the
empty set and a reduction with no value). The functions have 1788's names in snake_case, and `ieee1788.NAMES` maps
1788's own spelling to them.

### conformance

The test suite runs every statement of all 19 files of the ITF1788 suite, 9542 vectors of 111 ops; no statement is
skipped. It does so through two front ends (counts measured 2026-09-27 and 2026-09-28):

* Against the library's own classes, through an adapter: the 8306 interval-valued vectors a second time through
  `OutwardMultiInterval`, the 167 numeric ones twice more with float operands, and the 1226 with a decorated operand or
  result through `DecoratedInterval` with their decoration checked (398 more are booleans or numbers of a decorated
  interval, which take its interval part). All of them match except 271 vectors under 185 listed divergences, where the
  semantics differ on purpose or the vector needs a NaI, and 64 on a decoration alone (12 in the exact pass only; 52
  `mulRevToPair` pairs whose set matches). The reverse ops account for 476 (`sqr_rev`, `abs_rev`, `pown_rev`,
  `cosh_rev`), 539 (`mul_rev`), 136 (the periodic ones) and 804 (the power ones) of the vectors.
* Through the 1788 layer, compared exactly: all match but 104 vectors under 94 listed rows (no NaI, tighter than the
  vector, exact parsing).

The vectors and the lists are in
[`tests/itf1788/`](https://github.com/averykhoo/multiinterval/tree/master/tests/itf1788).

## departures from ieee 1788

Where the library answers otherwise than 1788, on purpose (surveyed 2026-09-30). 1788's own answers are in
`multiinterval.ieee1788`, the thin layer above. Where each choice is recorded is listed for maintainers in
[CONTRIBUTING.md](https://github.com/averykhoo/multiinterval/blob/master/CONTRIBUTING.md).

| | 1788 | this library |
|---|---|---|
| sets | connected intervals; a hull (`1/[-1, 1]` is entire) | finite unions (`[-inf, -1] ∪ [1, inf]`); reverse ops give the union |
| ends | closed; infinity never attained | open or closed; ±inf are points, `[inf]` is legal |
| numbers | a floating-point format | int and Fraction exact, never rounded (a power past 2\*\*22 bits is a float) |
| indeterminate points | not writable | `[0] * [inf]`, `1/[0]` are empty, with a warning |
| a domain end with no value | dropped (`log([0])` empty) | its limit, a point (`log([0])` is `[-inf]`) |
| rounded ends | closed | outward, a moved end is open |
| rounding | every result encloses | `MultiInterval` rounds to nearest as python's float (overflow is the point `inf`); `OutwardMultiInterval` encloses; pown to nearest is correctly rounded, not libm's `pow` |
| reverse ops and `x`, to nearest | `x` first, then enclose | `x` first, then round to nearest: the rounding of the solutions in `x`; a part of them rounding onto one double can be kept as it, even one `x` does not hold |
| periodic reverse ops | the hull | exact pieces; the hull past 1000 or over an unbounded `x` |
| step functions | `floor([-1.5, 1.5])` is `[-2, 1]` | the points `{-2, -1, 0, 1}`; the hull past 1000 |
| cancellation | entire as "no answer" | the Minkowski difference |
| relations | `overlap([1, 2], [2, 3])` is meets | overlaps: they share the point 2 |
| interval orders | `less`, `strictLess` | `weakly_less()`, `strictly_less()`; `<` is pointwise, a `TruthSet` |
| NaI and signals | NaI; signals are flags | no NaI; UndefinedOperation raises, PossiblyUndefined warns |
| parsing | may round first | exact: validity decided on the exact bounds |
| constructors | the binary64 hull | the exact set (`[0.1, infinity]` is `[1/10, inf)`); the hull is `ieee1788.text_to_interval` |
| tightness | some test vectors 1-2 doubles loose | the tightest enclosure |
| decorations | on every op; decided in binary64 | only on `DecoratedInterval`; decided on the exact set, per piece |
| mulRevToPair's decoration | the first interval as `c / b` | `mul_rev` is one op, trv; 1788's pair is `ieee1788.mul_rev_to_pair` |
| numbers of the empty set | NaN | `ValueError`; `mig`/`mag` of the set, not the hull; `ieee1788`'s are NaN |
| reductions | NaN for nan, `inf + -inf`, `0 * inf` | `ValueError`; `ieee1788`'s are 1788's: NaN, but `inf` for an infinity operand of sumAbs and sumSquare, and `-0.0` for an exact zero rounded down |
| zero | signed | one zero (but the layer's reductions give 1788's signed zero); the scalar functions never return `-0.0`, in any direction (`sin(-0.0)` is `0.0`) |
| warnings | none | the [warnings](#warnings-and-errors) above |

Not departures but additions with no 1788 counterpart: `%`, `//`, `divmod`, `round(ndigits)`, the Allen relations and
matrices, `TruthSet` comparisons.

## stability

**Property or method.** An accessor that names a part of the set or asks a yes/no question of it is a property (`inf`,
`sup`, `hull`, `closed_hull`, `interior`, `pieces`, `cuts`, `size`, `degenerate_points`, `sort_key`, `positive`,
`negative`, `is_empty`, `is_finite`, `finite` and the other `is_*`); an operation, a function, or a number computed by a
1788 rule (with a rounding direction) is a method (`mid()`, `wid()`, `rad()`, `mag()`, `mig()`, `mid_rad()`,
`complement()`, `sqrt()`, `floor()`). The rule is kept through 2.x, and no name is flipped before 3.0 since that breaks
callers.

**Public, kept through 2.x:** the names in `multiinterval.__all__` and the methods and properties of those classes, the
`multiinterval.ieee1788` module, `MULTIINTERVAL_BACKEND` and `backend.name()`, the text `str` prints and `parse` reads,
and the `repr`s that evaluate back. `multiinterval.__version__` is the installed version.

**Internal, free to change in any release:** every other module's names (`kernel`, `applicator`, `ops`, `functions`,
`elementary`, `rounding`, `steps`, `modulo`, `numeric`, `fmt`, `numpy_compat`, the rest of `backend`,
`literals.Literal`, `reverse.Branch`).

**Provisional,** free to gain keyword arguments and fields (and return types to widen) in a 2.x: `newton`, `solve`,
`Root`, `RootBox`, `Dual`, `derivative`, `gradient`, `jacobian`, and `allen_matrix()` / `allen_relations()`.

Raising the python floor is a minor release. `elementary.EXACT_POWER_LIMIT` and `EXACT_RESULT_LIMIT` are constants, not
settings, and so is the work budget past which a value (a power, or a named function's) that cannot be rounded is given
up on. A 2.x keeps the name `PrecisionLimitWarning` and its guarantee (a directed result is a valid bound at most one
ulp
loose; a nearest result is within one ulp of the value). It does not keep the budget's value or unit: which inputs warn,
and which double they get, may change, and a 2.x may return the tight double where 2.0.0 gave up.
