# Behaviour reference

[Guide](../guide.md) · [Concepts](concepts.md) · [Tutorial](tutorial.md) · [How-to](how-to.md) · **Reference** ·
[IEEE 1788](ieee-1788.md) · [API reference](https://averykhoo.github.io/multiinterval/multiinterval.html)

The exact rules of the Python package `multiinterval`, arranged to look things up. For the ideas, read
[concepts](concepts.md). For each name's signature and docstring, see the
[API reference](https://averykhoo.github.io/multiinterval/multiinterval.html); `help()` shows the same text.

* [sets](#sets)
* [values](#values)
* [set algebra](#set-algebra)
* [comparisons and relations](#comparisons-and-relations)
* [decimal inputs](#decimal-inputs)
* [printing, parsing and formatting](#printing-parsing-and-formatting)
* [arithmetic](#arithmetic)
* [powers](#powers)
* [functions](#functions)
* [rounding](#rounding)
* [reverse operations](#reverse-operations)
* [derivatives and solving](#derivatives-and-solving)
* [time](#time)
* [numpy and pandas](#numpy-and-pandas)
* [warnings and errors](#warnings-and-errors)
* [backends](#backends)
* [Python versions before 3.12.5](#python-versions-before-3125)
* [stability](#stability)

Decorated intervals, 1788's text forms and the 1788 layer are on the [IEEE 1788 page](ieee-1788.md).

## Sets

`MultiInterval` is a finite union of disjoint intervals over the affine extended reals (the real numbers with `-inf`
and `inf` added), each piece open or closed at either end.

| written | is |
|---|---|
| `MultiInterval(a, b)` | `[a, b]` (`start_closed=` and `end_closed=` default to `True`) |
| `MultiInterval(a)` | the point `[a]` |
| `MultiInterval()` | the empty set |
| `MultiInterval.parse('[0, 1) \| (2, 3]')` | the set the text reads as |

Sets are built from pieces, and a set can come apart into several. `MultiInterval` is hashable and immutable.
`OutwardMultiInterval` is a subclass with the same operations and outward [rounding](#rounding).

```python
>>> from multiinterval import MultiInterval as MI
>>> x = MI(0, 1, end_closed=False) | MI(2, 3, start_closed=False)
>>> x
MultiInterval.parse('{ [0, 1) , (2, 3] }')
>>> print(1 / MI(-2, 2))           # split at zero, the gap is kept
{ [-inf, -1/2] , [1/2, inf] }

```

## Values

`int` and `Fraction` are exact and never rounded. Floats go through the class's [rounding](#rounding).

Each end keeps its own type. A value computed from a float is a float, but what is known exactly stays exact, from
float operands too:

* the constants a function reaches: `abs(MI(-1.0, 1.0))` is `[0, 1.0]`, and `MI(-1.0, 1.0).cos()` is
  `[0.5403023058681398, 1]`;
* the integers a step function lists.

An end reached by both an exact and a float value of one number is exact.

`-inf` and `inf` are ordinary points, so `[1, inf]` and `[1, inf)` are different sets, and `[inf]` is a legal
degenerate interval (one with a single point).

### Limits on exact values

Two limits make a value that should be exact, or tight, come out otherwise. Both are fixed, not settings.

#### A power too long to build

The limit is 2\*\*22 bits. It applies to pown (a power with a whole-number exponent), pow (any other
[power](#powers)), `exp2`, `exp10`, and a literal's end whose magnitude is `10**k`
with `|k| > 1048576`, or `2**k` with `|k| > 2097152` for a hex end (k is the real magnitude, the mantissa's zeros
counted: `[1e100000000]` is `(MAX, inf)`, MAX being the largest double).

Such a value becomes a float, like an irrational value, with a `PowerLimitWarning`. That warning is ignored by
default; make it an error to forbid it.

#### A value too close to call

A power of exact operands, or any other value of an exact argument (`sin`, `log`, `atan2`, ...), can be too close to
a double (or to a midpoint of two) to round within a work budget (for a power: too long to build, or irrational).

The budget is about 2\*\*36 units, 17 s on one laptop. It counts work, never time, so every machine gives up at the
same place (`sin` at an exact argument whose value is within about 2\*\*-64000 of a double is such a case).

The library then gives up with a `PrecisionLimitWarning`, which is not ignored by default:

* a directed bound is the neighbouring double, at most one ulp (the gap to the next double) wider than the tight one
  and still a valid bound;
* to nearest it is the even one of the two doubles around the value, within one ulp, and may not be the nearest (the
  [gmpy2 backend](#backends) may give the tight one, without the warning);
* two ends of a piece of `cot`, `sec` or `csc` too close to order give the outer double, closed, with the same
  warning;
* a reverse op (`sin_rev`, `cosh_rev`, `pow_rev1`, ...) of a `MultiInterval` that cannot tell within the budget whether
  `x` holds a solution may leave out the double it rounds to, or hold one that none rounds to, with the same warning:
  the one-ulp bound does not cover that.

## Set algebra

| operation | gives |
|---|---|
| `\|` `&` `^` `~` | union, intersection, symmetric difference, complement |
| `difference()` | set difference. There is no set `-`: `-` subtracts values |
| `issubset()`, `in` | `B.issubset(A)` and `B in A` ask for a subset, `x in A` for a number's membership |
| `x[a:b]` | `x` restricted to `[a, b]` |
| `hull` | the smallest single interval holding the set |
| `interior` | every end opened |
| `expand(distance)` | every piece widened by a finite `distance >= 0` on both sides |
| `size` | rays, length, extra endpoints: 1/2 for each closed end, -1/2 for each open one; ordered lexicographically |

Examples, with `mid()` and the other [numbers of a set](#numbers-of-a-set), and
[`cancel_minus`](#cancellation):

```python
>>> from multiinterval import MultiInterval as MI
>>> x = MI(0, 1, end_closed=False) | MI(2, 3, start_closed=False)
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

## Comparisons and relations

### Pointwise comparisons

`< <= > >=` and `eq_pointwise()` compare the points, so they return a `TruthSet`: `TruthSet.TRUE`, `.FALSE`,
`.BOTH`, or `.NEITHER` for an empty operand. `repr` evaluates back; `print` shows the bare name. Ask it `.certainly`
or `.possibly`. Using it in an `if` raises `ValueError` unless it holds exactly one value. A plain number compares as
the set of that one number.

### Sorting

`sorted()`, `min()` and `max()` use `<`, so they can raise `ValueError` for sets that overlap. `sort_key` gives a fixed
order: the lowest end first (a closed end before an open one at the same number), then that piece's upper end, then the
next pieces; the empty set first. `A.maximum(B)` is every `max(x, y)`. Examples:
[sort sets](how-to.md#sort-sets-or-take-the-larger-one).

### Equality

`==` asks whether two sets are the same, so `MultiInterval(1) == 1` is `False`, as `{1} == 1` is. `eq_pointwise(1)`
compares values and `1 in x` asks membership.

### Relations

| method | answers | returns |
|---|---|---|
| `before` `after` `adjoins` `overlaps` `contains` `within` | a fact about the two sets | `bool` |
| `allen()` | the Allen relation of two one-piece sets (one of the 13 ways two intervals can sit) | `Allen` |
| `allen_matrix()` | the Allen relation of every pair of pieces | a matrix |
| `allen_relations()` | the relations holding between pairs of pieces | a set |
| `weakly_less()` `strictly_less()` | 1788's interval orders, on the ends (the hull's) | `bool` |

Ends that touch are told apart from ends that overlap: `[1, 2]` and `[2, 3]` share the number 2, so `allen()` says
`OVERLAPS`; `[1, 2)` and `[2, 3]` share nothing, so it says `MEETS`.

```python
>>> from multiinterval import MultiInterval as MI
>>> print(MI(1, 3) < MI(2, 4))     # comparisons are pointwise
BOTH
>>> MI(1, 3).strictly_less(MI(2, 4))   # 1788's interval order, on the ends
True
>>> MI(1, 2).allen(MI(2, 3)).name, MI(1, 2, end_closed=False).allen(MI(2, 3)).name
('OVERLAPS', 'MEETS')
>>> A = MI(0, 1) | MI(3, 5)
>>> [[r.name for r in row] for row in A.allen_matrix(MI(1, 4))]   # allen() of each pair of pieces
[['OVERLAPS'], ['OVERLAPPED_BY']]
>>> sorted(r.name for r in A.allen_relations(MI(2, 6) | MI(8, 9)))   # the relations holding
['BEFORE', 'DURING']

```

## Decimal inputs

A float is taken as the exact number it holds, by `OutwardMultiInterval` too: no input is widened. `parse` reads a
decimal such as `0.1` as a float; write `1/10` for the exact number. `text_to_interval` reads `0.1` as exactly 1/10. A
`Decimal` is refused with a `TypeError`; pass `Fraction(d)`. Examples:
[enter decimals and tolerances](how-to.md#enter-decimals-and-tolerances).

## Printing, parsing and formatting

`repr` of a set evaluates back, and `str` is what `MultiInterval.parse` reads.

**Long integers.** An int too long for Python to write in decimal (past `sys.get_int_max_str_digits()`, 4300 digits
by default) is written in hex (`0x...`), which `parse` reads. So neither `repr` nor `str` of a set, a time set or a
`Size` raises. `parse` keeps Python's limit on a decimal literal.

**What `parse` reads.** The module `multiinterval.fmt` documents the grammar.

* A number is one Python's `int`, `float` or `Fraction` reads, in ASCII digits (`-5`, `1_000`, `.5`, `1e-05`,
  `1 / 3`, `inf`; also `∞` and hex).
* Two items need `,` `;` `|` or `∪` between them. White space only pads, so `[1 2]`, `- 5` and `[0.1.2]` are
  `ValueError`s.
* A separator stands only between two items or two numbers, so a trailing or doubled one is a `ValueError` too
  (`[1,]`, `{1,}`, `{1,,2}`).
* `{}`, `[]` and blank text are the empty set.

**Format specs.** A set takes none: `f'{x:.3f}'` is a `TypeError`, and `f'{x!s:>30}'` pads its text. See
[format ends for display](how-to.md#format-ends-for-display).

### What does not read back

* A `DateTimeInterval` or `TimeDeltaInterval` has no `parse`: its `str` is for reading only. `repr` evaluates back
  (with `datetime`, `math`, `zoneinfo` and the package's names imported), and pickle works.
* `str` of a `DecoratedInterval` is `<set>_<decoration>`, which `text_to_decorated_interval` does not always read, and
  does not always read as the same value: see
  [reading back a decorated interval](ieee-1788.md#reading-back-a-decorated-interval).

## Arithmetic

The operations are `+ - * /`, `reciprocal()`, `abs`, `**`, `%`, `//`, `divmod`, `minimum()`, `maximum()` and `fma()`,
for every sign combination including zero-crossing and infinite operands.

A result is the set of values attained:

* an infinite endpoint is closed exactly when it is attained;
* a pole at a closed zero attains the infinity of its piece's sign;
* a box (one piece from each operand) that *is* an indeterminate point, one with no value (`1/[0]`, `[0]*[inf]`,
  `[inf]-[inf]`) is empty, with an `IndeterminateResultWarning`.

**Each use of a variable counts on its own.** The expression is evaluated one operation at a time, so a variable that
appears twice is treated as two: `x * x` on `[-1, 1]` is `[-1, 1]`, while `x ** 2` is `[0, 1]`.

### Cancellation

`A.cancel_minus(B)` is the Minkowski difference, the largest `X` with `B + X ⊆ A`, for any two sets (`∅` when nothing
fits). `A.cancel_plus(B)` is `A.cancel_minus(-B)`.

These are 1788's `cancelMinus`/`cancelPlus` where 1788 has an answer, and a real set where it answers entire as "no
answer". Exact for exact operands; outward, an enclosure of `X`.

## Powers

Which power you get depends on the exponent.

| exponent | rule |
|---|---|
| a number with an integral value | 1788's pown, over every base (`MI(-3, 1) ** 2` is `[0, 9]`) |
| any other real number, or any `MultiInterval` | 1788's pow |

1788's pow is over the bases x > 0, and x = 0 where y > 0. The rest are dropped with a `DomainClippedWarning`
(`MI(-3, 1) ** MI(2)` is `[0, 1]`). `2 ** A` is `MI(2) ** A`. 3-argument `pow` is refused.

Both are correctly rounded with no libm (the C maths library), pown to nearest too (Python's `float ** int` is libm's
`pow` and can be an ulp off).

**Size limit.** Exact operands give an exact power up to 2\*\*22 bits, the same limit for both: `MI(3) ** 70000` and
`MI(3) ** MI(70000)` are the same 110948-bit int. Past it, pown and pow give the tightest float enclosure, open, in
both classes (`MI(2) ** 2 ** 60` and `MI(2) ** MI(2 ** 60)` are `(MAX, inf)`; the float `MI(2.0) ** 2 ** 60` is
`[inf]`, rounded to nearest).

**Derivatives of huge powers.** The nearest class overflows like any nearest result: the derivative of
`Dual.variable(MI(2)) ** 2 ** 60` is `[inf]` (2\*\*60 times `(MAX, inf)`), where the outward class keeps
`(MAX, inf)`. Use the outward class for a certified derivative.

## Functions

As methods: `sqrt`, `exp`, `exp2`, `exp10`, `expm1`, `log` (any base), `log2`, `log10`, `log1p`, `cbrt`, `rootn(n)`,
`hypot`, `sin`, `cos`, `tan`, `cot`, `sec`, `csc`, `asin`, `acos`, `atan`, `acot`, `atan2`, `sinh`, `cosh`, `tanh`,
`coth`, `sech`, `csch`, `asinh`, `acosh`, `atanh`, `acoth`.

A pole inside a piece gives both infinities, as `1/x` does. Values are correctly rounded by a pure-Python evaluator
(no libm, pown included), so they are the same on every platform. An irrational value of an exact operand is its
tightest float enclosure.

Functions return the values attained.

```python
>>> from multiinterval import MultiInterval as MI
>>> print(MI(0, 3).sqrt())           # sqrt(3) is irrational: its enclosure's upper end, open
[0, 1.7320508075688774)
>>> print(MI(1, 8).log(2))           # exact where the value is rational
[0, 3]
>>> print(MI(1, 2).tan())            # a pole inside the piece: both sides, both infinities
{ [-inf, -2.185039863261519) , (1.557407724654902, inf] }

```

### Step functions

`floor()`, `ceil()`, `trunc()`, `round(ndigits)`, `round_ties_away()`, `sign()`, and `math.floor/ceil/trunc` and
`round()` on a set: the values attained, listed up to 1000 of them, else their hull with a `HullWarning`.

```python
>>> import math
>>> from multiinterval import MultiInterval as MI
>>> print(math.floor(MI(-1.5, 1.5)))  # the integers it attains, exact, as Python's math.floor gives ints
{ [-2] , [-1] , [0] , [1] }

```

### Numbers of a set

These are 1788's numeric functions. `mid()`, `rad()`, `wid()` and `mid_rad()` are of the hull; `mag()` and `mig()`
of the set. They are exact for an exact operand. For a float one they are rounded as 1788 specifies (`mid` to
nearest; `rad`, `wid` and `mag` up; `mig` down), in both classes alike.

### Reductions

1788's reductions are `sum_()`, `sum_abs()`, `sum_sqr()` and `dot()` over sequences of numbers: the exact value,
rounded once to a float, to nearest by default or `rounding='down'` / `'up'`, so the order of the operands never
matters. The result is always a float, also for int and `Fraction` operands (an exact sum of exact numbers is Python's
`sum`).

## Rounding

`MultiInterval` rounds a float result to nearest. `OutwardMultiInterval` rounds it outward to the tightest float
enclosure of the exact result, and an end that rounding moved is open.

**Mixing** the two gives an `OutwardMultiInterval`, by an operator or by a method taking another set
(`MI(0.1).hypot(OMI(0.1))` is outward, as `OMI(0.1).hypot(MI(0.1))`).

```python
>>> from multiinterval import OutwardMultiInterval as OMI
>>> print(OMI(0.1) + 0.2)            # outward rounding: the exact sum is strictly between
(0.3, 0.30000000000000004)

```

### When a subset keeps a subset

**In the outward class, `A ⊆ B` does not always give `f(A) ⊆ f(B)`.** `f(A)` can stick out by an ulp (the gap to the
next float). To keep the subset, round the inputs first: `A.rounded()` is `A` with every finite end moved outward to a
float.

The reason: an end that only exact numbers give stays exact where it is rational, and a rounded end can lie an ulp past
it.

What always holds, for an `f` that works point by point (the ops and functions, not `finite`, the complement, `^`, or
the set that `difference`, `cancel_minus` or `cancel_plus` takes away): `A ⊆ B` gives `f(A)` within
`f(B).rounded()`, the tightest double cover of `f(B)`.

`f(A)` is sure to lie within `f(B)` itself only:

* when every finite end of every operand is a float (`A.rounded()` makes them so; an exact constant needs it too), or
* when no end of `f(A)` was rounded. An overflow to `inf` is a rounding, and a rounded end counts also where it does
  not show, because two parts of the image met over it and closed a gap.

A result with a `HullWarning` or a `PrecisionLimitWarning` is wider than its tightest, and can stick out further.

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

### Open and closed ends to nearest

To nearest, the ends are the exact result's, rounded. A closed end stays closed, and an open one is closed exactly
when the double it rounded to is itself in the exact result (for a reverse op, a solution in `x`).

```python
>>> from multiinterval import MultiInterval as MI
>>> from multiinterval import mul_rev
>>> A = MI(1.0, 2.0, start_closed=False, end_closed=False)
>>> A / 10                  # the exact result is (1/10, 1/5): the double 0.1 is above 1/10, 0.2 above 1/5
MultiInterval.parse('[0.1, 0.2)')
>>> mul_rev(10.0, A)        # the same set, asked backwards
MultiInterval.parse('[0.1, 0.2)')

```

So Python's float answer at a point of an operand can be an open end's double and lie outside the result, at a closed
end of the operand too, when that double is not in the exact result. This happens in `%`, in `//` where a quotient
passes the largest double, and in a reverse op beside an end of `x`.

```python
>>> import warnings
>>> from multiinterval import MultiInterval as MI
>>> MI(-0.3, -1e-20, start_closed=False) % 0.1, -1e-20 % 0.1     # -1e-20 mod 0.1 is just below 0.1
(MultiInterval.parse('[0.0, 0.1)'), 0.1)
>>> y = MI(0.0, 1e-10, start_closed=False)
>>> with warnings.catch_warnings(action='ignore'):           # a HullWarning: too many integers
...     MI(-1e300, -1.0) // y, -1e300 // 1e-10
(MultiInterval.parse('(-inf, -10000000000.0]'), -inf)

```

### Overflow

To nearest, as Python's float, a value past the largest double is `inf` (`MultiInterval(1e308) * 10` is `[inf]`, the
point, so `& (0, inf)` leaves nothing). The outward class keeps it as `(MAX, inf)`.

## Reverse operations

1788's reverse-mode functions answer "which `t` give a value in `c`?", as exact unions rather than 1788's hull. `x`
limits the search and defaults to `[-inf, inf]`. An irrational end is its tightest float enclosure, open.

| function | is |
|---|---|
| `sqr_rev(c, x)`, `abs_rev(c, x)`, `pown_rev(c, n, x)`, `cosh_rev(c, x)` | `{t ∈ x : f(t) ∈ c}` |
| `mul_rev(b, c, x)` | `{t ∈ x : t * y ∈ c for some y ∈ b}`, the values that solve `t * b ∋ c` |
| `sin_rev(c, x)`, `cos_rev(c, x)`, `tan_rev(c, x)` | `{t ∈ x : f(t) ∈ c}` |
| `pow_rev1(b, c, x)` | the bases `{t ∈ x : t ** y ∈ c for some y ∈ b}` |
| `pow_rev2(a, c, y)` | the exponents `{s ∈ y : t ** s ∈ c for some t ∈ a}` |

* `sqr_rev(MI(1, 4))` is `[-2, -1] ∪ [1, 2]`.
* `mul_rev(MI(-1, 1), MI(1, 2))` is `(-inf, -1] ∪ [1, inf)`, where 1788's `mulRev` gives entire and `mulRevToPair` the
  two pieces. `0 * inf` has no value, as in `*`.
* The periodic ones give the exact pieces over a bounded `x` (`sin_rev(MI(Fraction(1, 2), 1), MI(0, 20))` has 4).
  Past 1000 pieces, or over an unbounded `x` (the default), they give their hull, with a `HullWarning`. ±inf and tan's
  poles have no value, so they are in no preimage.
* The power ones use the library's pow (`pow_rev1(MI(-1, 1), MI(2))` is `(0, 1/2] ∪ [2, inf)`, `pow_rev2(MI(4), MI(2))`
  is `[1/2]`). They are exact where rational, else the tightest float enclosure, open.

The reverse ops take `DecoratedInterval` operands too: see [decorated intervals](ieee-1788.md#decorated-intervals).

### Rounding and `x`

The reverse ops meet `x` before rounding, as 1788 does: to nearest, with a float operand, the result is the rounding
of the solutions that lie in `x`, so it is empty exactly when none does. Where they round onto a double that `x`
excludes, the result can hold it.

**A float point `x` can give the empty set.** A float `x` is the exact number it holds, so a rounded solution passed
back as a point usually holds none. To ask whether it is the double nearest one, meet `x` afterwards. That works only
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

## Derivatives and solving

### Automatic differentiation

`Dual.variable(X)` and the ops on it (`+ - * / **`, `abs`, `reciprocal`, the elementary functions of one argument)
carry a derivative beside the value, each a set, by the chain rule over the library's own ops. `Dual.constant(c)`, for
a set or a number, is a constant; in the function given to `newton` or `solve`, write a number bare.

`derivative(f, X)` encloses `f'` at the points of `X` where every op of `f` is differentiable at its argument.
Elsewhere `f'` can be missing, even where `f` itself is differentiable (`x.cbrt() * x` at 0 gives `{}`, not 0).

With `DecoratedInterval` parts the [decorations](ieee-1788.md#decorated-intervals) prove `f` C¹ (continuously
differentiable) on `X` (`dac`, defined and continuous, or better on both), so nothing is missing, except at an isolated
point of `X`, where every function is continuous (`abs` at `[0]` alone is dac). An enclosure of `f'` alone does not
prove it. Points outside an op's domain give no derivative (`log` over `[-2, 1]` has `[1, inf]`).

### Nesting

Derivatives nest to any depth: an inner `derivative`, `gradient` or `jacobian` may use the outer `Dual`, and may be
taken at it. So `derivative(lambda x: x * derivative(lambda y: x * y, 1), 3)` is `[6]`, and
`derivative(lambda x: derivative(lambda y: y ** 3, x), 2)` is the second derivative `[12]`. At a number an inner one
computes in the outer one's class, so it encloses where that does.

`newton` and `solve` take functions with derivatives inside. These raise `NestedDerivativeError` (a `TypeError`):

* `newton` or `solve` inside a derivative, where its function uses the outer `Dual`;
* a `Dual` made by hand that may be of either derivative;
* a `Dual` kept from a derivative that is over (by a cache keyed by `x.value`, say) and used in a later one.

Two traps:

* A function cached with `functools.lru_cache` must not serve both `MultiInterval` and `OutwardMultiInterval` unless
  `typed=True`, since the two compare equal.
* An outer `x.value` in the inner function is not seen: it gives the right inner derivative, but drops its dependence
  on x, so the outer derivative is wrong and `newton` or `solve` over such a function can lose zeros.

### Derivatives to nearest can be wrong

A step that leaves the doubles does it:

* one that underflows to 0.0 stays 0 times a factor that has overflowed
  (`derivative(lambda x: (1000 + x * 1e-200 * 1e-200).exp(), MI(1.0))` is `[0.0]`, the true value about 2e34);
* a first derivative can come out infinite (`t * (t * 1e200).log()` at 1e200, truly about 923);
* a second or third (nested) one with factors above about 1e154 can come out empty or infinite.

`derivative`, `gradient` and `jacobian` may give an `IndeterminateResultWarning` for a kept 0.0 (some zeros that are
exact too, as that of `x * 1.0 - x`) or a nested derivative infinite after an overflow; a wrong result can come without
one. `OutwardMultiInterval` gives an enclosure.

### Interval Newton

`newton(f, X)` returns `Root(interval, unique)`s (frozen dataclasses that unpack as
`interval, unique = root`) holding every zero of `f` in `X` (any multi-interval, unbounded included), `unique` when
exactly one zero is proved. A result that is not `unique` may hold one zero, several or none. An empty result proves
there is no zero.

The results are a `Roots`: a tuple of them, equal to the plain tuple, with

| name | what it is |
|---|---|
| `.proved` | the roots that are `unique` |
| `.unproved` | the other roots |
| `.enclosure` | the union of the intervals, an `OutwardMultiInterval` holding every zero |
| `.stopped_early` | `True` if `max_steps` ran out, also below the default, where no warning is given |

A slice or a sum of a `Roots` is a plain tuple; a pickle or a copy keeps the class.

Before they are returned, results that touch are tidied, with a few more calls of `f`:

* a proved zero, and the unproved results around it where `f` is proved strictly monotone, become that one root;
* other unproved results are tried with the proofs below, and what none settles is united, so an unproved root may
  be wider than `tol`;
* the same proofs are tried once more on each whole piece of `X` that still has an unproved root, where the signs of
  `f` at the ends are clearer.

The proofs run where the decorations show `f` smooth enough, using its derivative `f^(k)` for a `k` of 1, 2 or 3 that
is proved not 0:

| proof | what it settles |
|---|---|
| `f` and its derivatives below `f^(k)` exactly 0 at a rational point | that point is the only zero (also a triple one) |
| the signs of `f, f', ..., f^(k)` at both ends (Budan-Fourier) | no zero, or exactly one |
| `f''` not 0, with a point of the other sign, or a tangent beyond which `f` stays | exactly two zeros, or none |
| `f` exactly 0 at a rational kink, and strictly monotone on each side | that point is the only zero |

`unique` means one distinct zero, of any multiplicity. A double zero at an irrational point, as of `(x**2 - 2)**2`,
stays unproved.

A piece on which `f` is proved constant (`F'` exactly `{0}`) is not split: its points are all zeros or none.

Where `f` comes out as the whole line over a piece, at the point it would be split at and at both ends (as
`exp(t) - 3 * t` far out, `inf - inf`), the piece is split at most 6 more times in a row and then returned. A function
that overflows only on one side (`sinh(t) - exp(t) / 4` over all the reals) can still run out of `max_steps`; give a
bounded `X` there.

Both `newton` and `solve` take two keyword arguments: `tol` (default `1e-10`), an absolute width in the units of `X`,
and `max_steps` (default 10000).

Its step is `m + mul_rev(F', -f(m))`, so where the derivative's set holds 0 one step cuts the piece in two, where a
connected interval type would get the hull. The step runs only where the decorations prove `f` C¹; elsewhere the
pieces are pruned by range and bisected. It computes in `OutwardMultiInterval`, so every root encloses.

Where `f` is zero on a whole interval (`abs(x) - x` on `[0, 1]`) the result is one unproved root, at times with a
proved point of it left beside it. Where `f` and `F'` do not come out exactly 0 there (`sin(x) - sin(x)`), it is
still bisected down to `tol`, so on a long interval raise `tol`.

`newton` and `solve` stop at `max_steps` (10000 pieces or boxes by default) with every zero still enclosed but not
narrowed to `tol`, and give a `StepLimitWarning` (not for a `max_steps` below the default, which is a budget you
chose).

### Several variables

`gradient(f, xs)` and `jacobian(F, xs)` are one pass of forward-mode autodiff, the n partials carried side by side.

`solve(F, xs)` returns `RootBox(box, unique)`es (frozen dataclasses, unpacking as `box, unique = root_box`) holding
every zero of a square system `F` in the box `xs`. They are a `RootBoxes`, a tuple with `.proved`, `.unproved` and
`.stopped_early` as above. With one variable it is `newton`; with more, boxes are not united:

* Gauss-Seidel with `mul_rev` narrows (a partial holding 0 splits the box in one step);
* Krawczyk's test proves a zero unique, on the closed hull and, for a converged box, once more on the box inflated
  within the part of the input it stands for;
* a zero at a simple rational is output as that exact point;
* the step runs only where the decorations prove `F` C¹ on the box.

## Time

`DateTimeInterval` and `TimeDeltaInterval` are sets of instants and of durations, immutable and hashable, thin
wrappers over a `MultiInterval` of exact seconds with its set algebra, relations and `TruthSet` comparisons, and
datetime and timedelta arithmetic (`dt - dt` is a `TimeDeltaInterval`, `td / td` a `MultiInterval`).

* **Naive and aware.** A naive datetime is wall-clock time (never `timestamp()`), an aware one its UTC instant, and
  the two never mix (`TypeError`). Aware ends in different zones do mix, one zone kept for display. Aware arithmetic
  is in elapsed time: across a DST change `t + 1 day` is 24 h later, where Python's aware `+` keeps the wall time.
* **Dates.** A `date` is the half-open day `[d 00:00, d+1 00:00)`, so days tile and a day is 86400 s. A datetime is an
  exact instant. Two bounds are ordered as read (`DTI(noon, day)` is noon through that day).
* **Infinite ends.** Write `math.inf` and `-math.inf`. `inf` and `sup` give an infinite end as a float equal to those,
  which also orders against every time type (a plain float is a `TypeError` against a datetime).
* **Precision.** Nothing is rounded: an end that is no whole number of microseconds raises when read out as a
  datetime, and `inf_seconds`, `sup_seconds` and `seconds` give it exactly.
* **pandas and numpy.** pandas' `Timestamp` and `Timedelta` are read exactly in their unit. `NaT` is refused (a
  `ValueError`, in every operator too). numpy's `datetime64`/`timedelta64` are a `TypeError`. `to_pandas()` /
  `from_pandas()` convert one bounded piece to and from a `pd.Interval`; the library never imports pandas otherwise.
* **Text.** `str` is for reading; nothing parses it back (see [what does not read back](#what-does-not-read-back)).

One limit: with a pandas `Timedelta` on the left of `%` or `divmod`, pandas computes `x - (x // A) * A` itself, a
sound but wider set. Write `TDI(x) % A`, which is exact.

Worked examples: [work with dates and times](how-to.md#work-with-dates-and-times).

## numpy and pandas

Both are optional: the library never imports them on its own. Worked examples:
[use numpy](how-to.md#use-numpy), [use pandas](how-to.md#use-pandas).

### numpy

* A numpy scalar is a Python number to every op (`np.float32(0.1)` is the double it holds; an `np.longdouble` wider
  than a double is exact, as any foreign real).
* Ufuncs on a set are its methods (`np.sin(A)` is `A.sin()`, `np.arcsin(A)` is `A.asin()`, `np.square(A)` is `A ** 2`,
  `np.fmin` is `minimum`, a nan refused as everywhere) or Python's operators (`np.add(M, O)` is `M + O`). Anything else
  is a `TypeError`.
* An ndarray meeting a set is elementwise into an object array, and `==` into a bool array, as numpy compares any
  element type (each element structurally). `np.array([A, B])` holds the sets as elements.
* An array of `timedelta64` or `datetime64`, any unit, is refused as its scalars are, but by `==`.
* `np.asarray(x, dtype=float)` rounds each point to nearest, in both classes.
* The 1788 layer's `Interval` is a scalar to numpy: operators with numpy scalars work, ufuncs do not.
* Object arrays of sets run numpy's own loops, which look for numpy's names (`np.arcsin(arr)` and `np.round(A)` are
  TypeErrors; `np.frompyfunc` reaches the method).

### pandas

pandas columns hold sets as elements (`pd.Series([A, B])`, `pd.DataFrame({'a': [A, B]})`,
`df['c'] = [A] * len(df)`), and a `Series` of a numpy dtype meets a set elementwise, in either order (for `Int64` or
`Float64` use `map`).

A `DataFrame` does not: pandas takes a set for the list of its pieces and matches it to the columns, so `df + A`,
`A + df`, `df == A` and `np.add(df, A)` are a `RecursionError` or a `ValueError`. Go through the columns
(`df.apply(lambda c: c + A)`) or the elements (`df.map(lambda x: x + A)`).

A bare set is no column either:

| do not write | write |
|---|---|
| `pd.Series(A)` | `pd.Series([A])` |
| `df['c'] = A` | `df['c'] = [A] * len(df)` |
| `pd.DataFrame([A, B])`, which spreads the pieces over columns | `pd.DataFrame({'a': [A, B]})` |

With a `DateTimeInterval` or `TimeDeltaInterval` use `map` for a `Series` too; a `DataFrame` operator can take their
pieces column by column without an error (seen on pandas 3.0.5).

## Warnings and errors

Every lossy or surprising step warns with a subclass of `IntervalWarning`:

* `DomainClippedWarning`
* `IndeterminateResultWarning`
* `HullWarning`
* `EmptySetPropagationWarning`
* `PowerLimitWarning`
* `PrecisionLimitWarning`
* `StepLimitWarning`

The text names the operation as you wrote it (`//`, `sqrt's derivative`), where it is about one operation, and holds
no values, so Python's default filter shows one line's warning once. The values it is about, where it is about
particular ones, are strings in its `operands` (and, under an `error` filter, in a note of the traceback).

1788's `UndefinedOperation` raises `UndefinedOperationError`, a `ValueError`, so a 1788 constructor or
`DecoratedInterval` given invalid input stops, as `MI(2, 1)` does; hence there is no NaI (1788's "not an interval"
value). `PossiblyUndefinedOperation` would be `PossiblyUndefinedOperationWarning`, an `IntervalWarning`, with the result
returned; the exact parser can always decide validity, so it is never emitted today.

## Backends

The default backend is pure Python. `pip install "multiinterval[fast]"` adds gmpy2, and
`MULTIINTERVAL_BACKEND=gmpy2` (or `auto`: gmpy2 when it imports, else the pure path, silently) picks it at
`import multiinterval`. How to: [use the faster backend](how-to.md#use-the-faster-backend).

It computes the same doubles as the default, only faster, with the same open and closed ends, so every result is the
same either way, with one exception: a value the pure path gives up on (a `PrecisionLimitWarning`, under [a value too
close to call](#a-value-too-close-to-call)) gmpy2 may return as the tight double, without the warning. That is so for
the functions it answers in MPFR, at short exact dyadic arguments (up to 2\*\*20 bits; `atan`, `acot` and `atan2`: any
rational of that size).

`multiinterval.backend.name()` is `'python'` or `'gmpy2'`.

## Python versions before 3.12.5

The package needs Python 3.12.5 or later, and the `.5` matters.

On Python 3.12.0 to 3.12.4 (and on 3.11), `Fraction.__pow__` turns its base into a float before this library sees it,
so a `Fraction` raised to an interval is computed from a rounded base: `Fraction(1, 3) ** OutwardMultiInterval(2)`
gives `(0.11111111111111109, 0.1111111111111111)`, which does not contain 1/9. From 3.12.5 it is exactly `[1/9]`. The
library cannot detect or undo this, and gives no warning.

If you force an install on an older 3.12 anyway (`pip install --ignore-requires-python`), expect `Fraction ** interval`
to be off, for every class here (`MultiInterval`, `OutwardMultiInterval`, `DecoratedInterval`, `Dual`,
`ieee1788.Interval`): usually in the last digit, but a base too small or too big for a float becomes 0 or raises
`OverflowError`, and an outward or 1788 result may not enclose the true value. Put the base in an interval first and it
is right: `OutwardMultiInterval(Fraction(1, 3)) ** 2`. No other operator is affected, and it is the only fault the test
suite showed on 3.12.3 (2026-12-22); those versions are not tested otherwise.

## Stability

### Property or method

An accessor that names a part of the set or asks a yes/no question of it is a property (`inf`, `sup`, `hull`,
`closed_hull`, `interior`, `pieces`, `cuts`, `size`, `degenerate_points`, `sort_key`, `positive`, `negative`,
`is_empty`, `is_finite`, `finite` and the other `is_*`). An operation, a function, or a number computed by a 1788 rule
(with a rounding direction) is a method (`mid()`, `wid()`, `rad()`, `mag()`, `mig()`, `mid_rad()`, `complement()`,
`sqrt()`, `floor()`). The rule is kept through 2.x, and no name is flipped before 3.0 since that breaks callers.

### What is public

| status | what |
|---|---|
| public, kept through 2.x | the names in `multiinterval.__all__` and the methods and properties of those classes, the `multiinterval.ieee1788` module, `MULTIINTERVAL_BACKEND` and `backend.name()`, the text `str` prints and `parse` reads, and the `repr`s that evaluate back |
| internal, free to change in any release | every other module's names (`kernel`, `applicator`, `ops`, `functions`, `elementary`, `rounding`, `steps`, `modulo`, `numeric`, `fmt`, `numpy_compat`, the rest of `backend`, `literals.Literal`, `reverse.Branch`) |
| provisional: free to gain keyword arguments and fields (and return types to widen) in a 2.x | `newton`, `solve`, `Root`, `Roots`, `RootBox`, `RootBoxes`, `Dual`, `derivative`, `gradient`, `jacobian`, and `allen_matrix()` / `allen_relations()` |

`multiinterval.__version__` is the installed version. What changed between releases is in the
[changelog](https://github.com/averykhoo/multiinterval/blob/master/CHANGELOG.md).

### Versions and limits

* Raising the Python floor is a minor release.
* `elementary.EXACT_POWER_LIMIT` and `EXACT_RESULT_LIMIT` are constants, not settings, and so is the work budget past
  which a value (a power, or a named function's) that cannot be rounded is given up on.
* A 2.x keeps the name `PrecisionLimitWarning` and its guarantee (a directed result is a valid bound at most one ulp
  loose; a nearest result is within one ulp of the value). It does not keep the budget's value or unit: which inputs
  warn, and which double they get, may change, and a 2.x may return the tight double where 2.0.0 gave up.
