# multiinterval

*A GLORIOUS EXERCISE IN YAK-SHAVING*

`MultiInterval`: a finite union of disjoint intervals over the affine extended reals, each piece open
or closed at either end, with set algebra, pointwise comparisons and arithmetic that returns exactly
the set of values attained.

API reference (every public name, with its signature and docstring): <https://averykhoo.github.io/multiinterval/>.

```python
>>> from multiinterval import MultiInterval as MI
>>> x = MI(0, 1, end_closed=False) | MI(2, 3, start_closed=False)
>>> x
MultiInterval.parse('{ [0, 1) , (2, 3] }')
>>> print(1 / MI(-2, 2))           # split at zero, the gap is kept
{ [-inf, -1/2] , [1/2, inf] }
>>> print(MI(1) / MI(3))           # int and Fraction stay exact
[1/3]
>>> print(MI(1.0) / 3)             # one float operand makes it a float
[0.3333333333333333]
>>> from fractions import Fraction
>>> print(MI(Fraction(1, 3), Fraction(2, 3)) + 0.0)   # to get floats back from exact ends, add 0.0
[0.3333333333333333, 0.6666666666666666]
>>> print(MI(0, 10) // 4)          # floor of the exact quotient, enumerated
{ [0] , [1] , [2] }
>>> print(MI(1, 3) < MI(2, 4))     # comparisons are pointwise
BOTH
>>> MI(1, 3).strictly_less(MI(2, 4))   # 1788's interval order, on the ends
True
>>> A = MI(0, 1) | MI(3, 5)
>>> [[r.name for r in row] for row in A.allen_matrix(MI(1, 4))]   # allen() of each pair of pieces
[['OVERLAPS'], ['OVERLAPPED_BY']]
>>> sorted(r.name for r in A.allen_relations(MI(2, 6) | MI(8, 9)))   # the relations holding
['BEFORE', 'DURING']
>>> print(MI(0, 1).interior)           # every end opened
(0, 1)
>>> x.size
Size(rays=0, length=2, points=0)
>>> y = MI(-3, -2) | MI(2, 3)
>>> y.mid(), y.wid(), y.mig()      # mid and wid of the hull, mig of the set
(0, 6, 2)
>>> print(MI(0, 10).cancel_minus(MI(1, 3)))   # the largest X with [1, 3] + X inside [0, 10]
[-1, 7]
>>> print(MI(0, 3).sqrt())           # sqrt(3) is irrational: its enclosure's upper end, open
[0, 1.7320508075688774)
>>> print(MI(1, 8).log(2))           # exact where the value is rational
[0, 3]
>>> print(MI(1, 2).tan())            # a pole inside the piece: both sides, both infinities
{ [-inf, -2.185039863261519) , (1.557407724654902, inf] }
>>> from multiinterval import sqr_rev, mul_rev, sin_rev
>>> print(sqr_rev(MI(1, 4)))         # reverse ops: the t with t ** 2 in [1, 4], not 1788's hull
{ [-2, -1] , [1, 2] }
>>> print(mul_rev(MI(-1, 1), MI(1, 2)))   # the t with t * y in [1, 2] for some y in [-1, 1]
{ (-inf, -1] , [1, inf) }
>>> print(sin_rev(MI(0), MI(-1, 7)))  # the t in [-1, 7] with sin t = 0: 0 exact, pi and 2 pi enclosed
{ [0] , (3.141592653589793, 3.1415926535897936) , (6.283185307179586, 6.283185307179587) }
>>> import math
>>> print(math.floor(MI(-1.5, 1.5)))  # the integers it attains, exact, as python's math.floor gives ints
{ [-2] , [-1] , [0] , [1] }
>>> from multiinterval import OutwardMultiInterval as OMI
>>> print(OMI(0.1) + 0.2)            # outward rounding: the exact sum is strictly between
(0.3, 0.30000000000000004)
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

## what it does

* **values**: int and Fraction are exact and never rounded, but for a power too long to build (past
  2**22 bits: pown, pow, `exp2`, `exp10`, and a literal's end whose magnitude is `10**k` with `|k| > 1048576`, `2**k` with `|k| > 2097152` for a hex end, k the real magnitude, the mantissa's zeros counted (`[1e100000000]` is `(MAX, inf)`); a fixed limit, not a setting), which becomes a float like an
  irrational value, with a `PowerLimitWarning` (ignored by default; make it an error to forbid it). a power of exact
  operands, or any other value of an exact argument (`sin`, `log`, `atan2`, ...), too close to a double (or to a midpoint) to round within a work
  budget (for a power: too long to build, or irrational) (about 2**36 units, 17 s on one laptop; a count of work, never a
  time, so every machine gives up at the same place; `sin` at an exact argument whose value is within about 2**-64000 of a double) is given up on with a
  `PrecisionLimitWarning`, which is not ignored by default: a directed bound is the neighbouring double, at most one ulp wider than the tight one and still a valid bound; to
  nearest it is the even one of the two doubles around the value, within one ulp, and may not be the nearest (the
  gmpy2 backend, which rounds short exact dyadic arguments (up to 2**20 bits; atan, acot and atan2: any rational of that size) of the functions it answers in MPFR, may give
  the tight one, without the warning); two ends of a piece of `cot`, `sec` or `csc` too close to order give the outer double, closed, with the same warning;
  a reverse op (`sin_rev`, `cosh_rev`, `pow_rev1`, ...) of a `MultiInterval` that cannot tell within the budget whether `x` holds a solution may leave out the double it rounds to,
  or hold one that none rounds to, with the same warning: the one-ulp bound does not cover that;
  float endpoints go through a rounding hook (identity by default). each end keeps its own type: a value
  computed from a float is a float, but what is known exactly stays exact, from float operands too: the
  constants a function reaches (`abs(MI(-1.0, 1.0))` is `[0, 1.0]`, `MI(-1.0, 1.0).cos()`
  `[0.5403023058681398, 1]`) and the integers a step function lists; an end reached by an exact and a float
  value of one number is exact. `-inf` and `inf` are ordinary points, so `[1, inf]` and `[1, inf)` are
  different sets, and `[inf]` is a legal degenerate interval
* **set algebra**: `| & ^ ~`, `difference()`, `issubset()`, `in`, slicing `x[a:b]` (restricts to
  `[a, b]`), `hull`, `interior` (every end opened), `expand()`, `size` (rays, length, extra
  endpoints: 1/2 for each closed end, -1/2 for each open one; ordered lexicographically)
* **relations**: `< <= > >=` and `eq_pointwise()` return a `TruthSet` (`TruthSet.TRUE`, `.FALSE`, `.BOTH`,
  `.NEITHER` for an empty operand; `repr` evaluates back, `print` shows the bare name); `before after adjoins overlaps contains within` return bool; `allen()` gives the Allen
  relation of two contiguous sets, and `allen_matrix()` and `allen_relations()` that of every pair
  of pieces, as a matrix or as the set of relations holding; `weakly_less()` and `strictly_less()` are 1788's interval orders, on the ends (the
  hull's), and return bool. `==` asks whether two sets are the same, so `MultiInterval(1) == 1` is `False`, as
  `{1} == 1` is; `eq_pointwise(1)` compares values and `1 in x` asks membership. `MultiInterval` is hashable and
  immutable
* **arithmetic**: `+ - * /`, `reciprocal()`, `abs`, `**`, `%`, `//`, `divmod`,
  `minimum()`, `maximum()`, `fma()`, for every sign combination including zero-crossing and
  infinite operands. a result is
  the set of values attained: an infinite endpoint is closed iff it is attained, a pole at a closed
  zero attains the infinity of its piece's sign, and a box that *is* an indeterminate point
  (`1/[0]`, `[0]*[inf]`, `[inf]-[inf]`) is empty with an `IndeterminateResultWarning`
* **power**: a number exponent with an integral value is 1788's pown, over every base
  (`MI(-3, 1) ** 2` is `[0, 9]`); any other real exponent, and every `MultiInterval` one, is 1788's
  pow, over the bases x > 0 and x = 0 where y > 0, the rest dropped with a `DomainClippedWarning`
  (`MI(-3, 1) ** MI(2)` is `[0, 1]`). `2 ** A` is `MI(2) ** A`; 3-argument `pow` is refused.
  both are correctly rounded with no libm, pown to nearest too (python's `float ** int` is libm's
  `pow` and can be an ulp off). exact operands give an exact power up to 2**22 bits, the same limit
  for both: `MI(3) ** 70000` and `MI(3) ** MI(70000)` are the same 110948-bit int; past it pown and pow
  give the tightest float enclosure, open, in both classes (`MI(2) ** 2 ** 60` and `MI(2) ** MI(2 ** 60)`
  are `(MAX, inf)`; the float `MI(2.0) ** 2 ** 60` is `[inf]`, rounded to nearest)
  the nearest class overflows like any nearest result: the derivative of `Dual.variable(MI(2)) ** 2 ** 60` is `[inf]`
  (2**60 times `(MAX, inf)`), where the outward class keeps `(MAX, inf)`; use the outward class for a certified derivative
* **cancellation**: `A.cancel_minus(B)` is the Minkowski difference, the largest `X` with
  `B + X ⊆ A`, for any two sets (`∅` when nothing fits); `A.cancel_plus(B)` is
  `A.cancel_minus(-B)`. 1788's `cancelMinus`/`cancelPlus` where 1788 has an answer, a real set
  where it answers entire as "no answer". exact for exact operands, outward an enclosure of `X`
* **functions**: `sqrt`, `exp`, `exp2`, `exp10`, `expm1`, `log` (any base), `log2`, `log10`,
  `log1p`, `cbrt`, `rootn(n)`, `hypot`, `sin`, `cos`, `tan`, `cot`, `sec`, `csc`, `asin`, `acos`,
  `atan`, `acot`, `atan2`, `sinh`, `cosh`, `tanh`, `coth`, `sech`, `csch`, `asinh`, `acosh`,
  `atanh`, `acoth`, as methods; a pole inside a piece gives both infinities, as `1/x` does. values are correctly rounded by a pure-python evaluator (no libm, pown included), so they are the same on
  every platform; an irrational value of an exact operand is its tightest float enclosure
* **step functions**: `floor()`, `ceil()`, `trunc()`, `round(ndigits)`, `round_ties_away()`,
  `sign()`, and `math.floor/ceil/trunc` and `round()` on a set: the values attained, listed up to
  1000 of them, else their hull with a `HullWarning`
* **numbers of a set** (1788's numeric functions): `mid()`, `rad()`, `wid()` and `mid_rad()` of the
  hull, `mag()` and `mig()` of the set. exact for an exact operand; for a float one rounded as 1788
  specifies (`mid` to nearest, `rad`, `wid` and `mag` up, `mig` down), in both classes alike
* **reductions**: `sum_()`, `sum_abs()`, `sum_sqr()`, `dot()` over sequences of numbers (1788's
  reductions): the exact value, rounded once to a float, to nearest by default or
  `rounding='down'` / `'up'`, so the order of the operands never matters. always a float, also for int and
  Fraction operands (an exact sum of exact numbers is python's `sum`)
* **reverse ops** (1788's reverse-mode functions): `sqr_rev(c, x)`, `abs_rev(c, x)`,
  `pown_rev(c, n, x)`, `cosh_rev(c, x)` are the set `{t ∈ x : f(t) ∈ c}` as an exact union, not
  1788's hull (`sqr_rev(MI(1, 4))` is `[-2, -1] ∪ [1, 2]`); `x` defaults to `[-inf, inf]`, and an
  irrational end is its tightest float enclosure, open. their 476 ITF1788 vectors run through the
  adapter below (M13e, 2026-09-26)
* **reverse multiplication**: `mul_rev(b, c, x)` is `{t ∈ x : t * y ∈ c for some y ∈ b}`, the
  values that solve `t * b ∋ c`, as an exact union (`mul_rev(MI(-1, 1), MI(1, 2))` is
  `(-inf, -1] ∪ [1, inf)`, where 1788's `mulRev` gives entire and `mulRevToPair` the two pieces);
  `0 * inf` has no value, as in `*`. its 539 ITF1788 vectors run through the adapter (M13e,
  2026-09-26)
* **periodic reverse ops**: `sin_rev(c, x)`, `cos_rev(c, x)`, `tan_rev(c, x)` are `{t ∈ x : f(t) ∈
  c}`, the exact pieces over a bounded `x` (`sin_rev(MI(Fraction(1, 2), 1), MI(0, 20))` has 4);
  past 1000 pieces, or over an unbounded `x` (the default), their hull with a `HullWarning`. ±inf
  and tan's poles have no value, so they are in no preimage. their 136 ITF1788 vectors run through
  the adapter (M13e, 2026-09-26)
* **power reverse ops**: `pow_rev1(b, c, x)` is the bases `{t ∈ x : t ** y ∈ c for some y ∈ b}` and
  `pow_rev2(a, c, y)` the exponents `{s ∈ y : t ** s ∈ c for some t ∈ a}`, with the library's pow
  (`pow_rev1(MI(-1, 1), MI(2))` is `(0, 1/2] ∪ [2, inf)`, `pow_rev2(MI(4), MI(2))` is `[1/2]`);
  exact where rational, else the tightest float enclosure, open. their 804 ITF1788 vectors run
  through the adapter (M13e, 2026-09-26)
* **1788 constructors** (M13g): `text_to_interval()` reads 1788's interval literals (`[1, 2]`,
  `[1,]`, `[entire]`, `3.56?1e2`, hex and `p/q` numbers), a syntax separate from
  `MultiInterval.parse`; `nums_to_interval()` takes two bounds. both give the exact set (but for a literal's power too long to build, whose end is its open float enclosure, with a
  `PowerLimitWarning`; two such ends in two bases are ordered exactly, equal ones a point, up to a size, and only a decimal
  end within 2**-8000 of a hex one, past that size, is refused as "too close to order") with an
  infinite end open, as 1788 reads one, and raise `UndefinedOperationError` (a `ValueError`) on
  invalid input, where 1788 signals `UndefinedOperation`
* **decorated intervals** (M13g): `DecoratedInterval(x)` is a set with 1788's best decoration for it
  (`Decoration.COM`, `DAC`, `DEF`, `TRV`; no NaI and no `ill`); `set_dec()` sets one as 1788 does,
  demoting it where it cannot fit; `.interval` and `.decoration` are its parts;
  `text_to_decorated_interval()` (`"[1, 2]_def"`) and `nums_to_decorated_interval()` are the
  decorated constructors. the core `MultiInterval` stays undecorated; a `DecoratedInterval`'s own
  arithmetic, functions, step functions, `%`, `//` and set operations compute the core's set and
  propagate the decoration as 1788 does (the weakest of the operands' and the op's own on the
  operands' sets: `DecoratedInterval(MI(1, 2)) / DecoratedInterval(MI(0, 1))` is `[1, inf]_trv`).
  the reverse ops take `DecoratedInterval` operands too and decorate the result trv, as 1788 does
* **autodiff** (M15): `Dual.variable(X)` and the ops on it (`+ - * / **`, `abs`, `reciprocal`, the
  elementary functions of one argument) carry a derivative beside the value, each a set, by the chain rule over the
  library's own ops (`Dual.constant(c)`, for a set or a number, is a constant; in the function given to `newton` or
  `solve`, write a number bare); `derivative(f, X)` encloses `f'` at the points of `X` where every op of `f` is
  differentiable at its argument. elsewhere `f'` can be missing, even where `f` itself is differentiable
  (`x.cbrt() * x` at 0 gives `{}`, not 0). with `DecoratedInterval` parts the decorations prove `f` C¹ on
  `X` (dac or better on both), so nothing is missing, except at an isolated point of `X`, where every function
  is continuous (`abs` at `[0]` alone is dac); an enclosure of `f'` alone does not. points outside an op's domain give
  no derivative (`log` over `[-2, 1]` has `[1, inf]`). derivatives nest to any depth: an inner
  `derivative`, `gradient` or `jacobian` may use the outer `Dual`, and may be taken at it, so
  `derivative(lambda x: x * derivative(lambda y: x * y, 1), 3)` is `[6]` and
  `derivative(lambda x: derivative(lambda y: y ** 3, x), 2)` is the second derivative `[12]`. at a number an
  inner one computes in the outer one's class, so it encloses where that does. `newton` and `solve` take
  functions with derivatives inside; one of them inside a derivative raises `NestedDerivativeError` (a `TypeError`) where
  its function uses the outer `Dual`, as does a `Dual` made by hand that may be of either derivative, and one kept from a
  derivative that is over (by a cache keyed by `x.value`, say) and used in a later one. a function cached with
  `functools.lru_cache` must not serve both `MultiInterval` and `OutwardMultiInterval` unless `typed=True`, since the two
  compare equal. an outer `x.value` in the inner function is not seen: it gives the right inner derivative, but drops
  its dependence on x, so the outer derivative is wrong and `newton` or `solve` over such a function can lose zeros.
  to nearest, a step that leaves the doubles can make a derivative wrong: one that underflows to 0.0 stays 0 times a factor
  that has overflowed (`derivative(lambda x: (1000 + x * 1e-200 * 1e-200).exp(), MI(1.0))` is `[0.0]`, the true value
  about 2e34); a first derivative can come out infinite (`t * (t * 1e200).log()` at 1e200, truly about 923); and a second
  or third (nested) one with factors above about 1e154 can come out empty or infinite. `derivative`, `gradient` and
  `jacobian` may give an `IndeterminateResultWarning` for a kept 0.0 (some zeros that are exact too, as that of
  `x * 1.0 - x`) or a nested derivative infinite after an overflow; a wrong result can come without one.
  `OutwardMultiInterval` gives an enclosure
* **interval newton** (M15): `newton(f, X)` returns `Root(interval, unique)`s (frozen dataclasses that unpack as `interval, unique = root`) holding every zero of
  `f` in `X` (any multi-interval, unbounded included), `unique` when exactly one zero is proved. its
  step is `m + mul_rev(F', -f(m))`, so where the derivative's set holds 0 one step cuts the piece in
  two, where a connected interval type would get the hull; the step runs only where the
  decorations prove `f` C¹, elsewhere the pieces are pruned by range and bisected. it computes in
  `OutwardMultiInterval`, so every root encloses. where `f` is zero on a whole interval (`abs(x) - x` on
  `[0, 1]`) the zeros are covered by many abutting roots of width up to `tol`. `newton` and `solve` stop at
  `max_steps` (10000 pieces or boxes) with every zero still enclosed but not narrowed to `tol`, and give a
  `StepLimitWarning` (not for a `max_steps` below the default, which is a budget you chose)
* **several variables** (M16a): `gradient(f, xs)` and `jacobian(F, xs)` are one pass of forward-mode
  autodiff, the n partials carried side by side. `solve(F, xs)` returns `RootBox(box, unique)`es (frozen dataclasses, unpacking as `box, unique = root_box`) holding every
  zero of a square system `F` in the box `xs`: gauss-seidel with `mul_rev` narrows (a partial holding
  0 splits the box in one step), krawczyk's test proves a zero unique, on the closed hull and, for a
  converged box, once more on the box inflated within the part of the input it stands for; a zero at
  a simple rational is output as that exact point. the step runs only where the decorations prove
  `F` C¹ on the box
* **numpy** (M16d, optional: the library never imports it; the `[test]` extra installs it for the
  gate): a numpy scalar is a python number to every op (`np.float32(0.1)` is the double it holds; an
  `np.longdouble` wider than a double is exact, as any foreign real); ufuncs on a set are its methods
  (`np.sin(A)` is `A.sin()`, `np.arcsin(A)` is `A.asin()`, `np.square(A)` is `A ** 2`, `np.fmin` is
  `minimum`, a nan refused as everywhere) or python's operators (`np.add(M, O)` is `M + O`), anything
  else a `TypeError`; an ndarray meeting a set is elementwise into an object array, and `==` into a
  bool array, as numpy compares any element type (each element structurally); `np.array([A, B])`
  holds the sets as elements. an array of `timedelta64` or `datetime64`, any unit, is
  refused as its scalars are, but by `==`. `np.asarray(x, dtype=float)` rounds each point to nearest, in both
  classes. the 1788 layer's `Interval` is a scalar to numpy: operators with numpy scalars work,
  ufuncs do not. object arrays of sets run numpy's own loops, which look for numpy's names
  (`np.arcsin(arr)` and `np.round(A)` are TypeErrors; `np.frompyfunc` reaches the method):

  ```python
  >>> import numpy as np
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
  `df['c'] = [A] * len(df)`), and a `Series` of a numpy dtype meets a set
  elementwise, in either order (for `Int64` or `Float64` use `map`). a `DataFrame`
  does not: pandas takes a set for the list of its pieces and matches it to the columns, so `df + A`, `A + df`,
  `df == A` and `np.add(df, A)` are a `RecursionError` or a `ValueError`. go through the columns
  (`df.apply(lambda c: c + A)`) or the elements (`df.map(lambda x: x + A)`). a bare set is no column either:
  write `pd.Series([A])` for `pd.Series(A)`, `[A] * len(df)` for `df['c'] = A`, and
  `pd.DataFrame({'a': [A, B]})` for `pd.DataFrame([A, B])`, which spreads the pieces over columns. with a
  `DateTimeInterval` or `TimeDeltaInterval` use `map` for a `Series` too; a `DataFrame` operator can take their
  pieces column by column without an error (seen on pandas 3.0.5):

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
* **time** (M8): `DateTimeInterval` and `TimeDeltaInterval` are sets of instants and of durations,
  immutable and hashable, thin wrappers over a `MultiInterval` of exact seconds with its set algebra,
  relations and `TruthSet` comparisons, and datetime and timedelta arithmetic (`dt - dt` is a
  `TimeDeltaInterval`, `td / td` a `MultiInterval`). a naive datetime is wall-clock time (never
  `timestamp()`), an aware one its UTC instant, and the two never mix (`TypeError`); aware ends in
  different zones do, one zone kept for display, and aware arithmetic is in elapsed time (across a DST
  change `t + 1 day` is 24 h later, where python's aware `+` keeps the wall time). a `date` is the
  half-open day `[d 00:00, d+1 00:00)`, so days tile and a day is 86400 s; a datetime is an exact instant;
  two bounds are ordered as read (`DTI(noon, day)` is noon through that day). `NEG_INF` and `POS_INF` are
  the infinite ends, ordered against every time type. nothing is rounded: an end that is no whole number
  of microseconds raises when read out as a datetime, and `inf_seconds`, `sup_seconds` and `seconds` give
  it exactly. pandas' `Timestamp` and `Timedelta` are read exactly in their unit, `NaT` is refused (a
  `ValueError`, in every operator too), numpy's `datetime64`/`timedelta64` are a `TypeError`, and
  `to_pandas()` / `from_pandas()` convert one bounded piece to and from a `pd.Interval`; the library
  never imports pandas otherwise. one limit: with a pandas `Timedelta` on the left of `%` or `divmod`,
  pandas computes `x - (x // A) * A` itself, a sound but wider set; write `TDI(x) % A`, which is exact:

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
* **rounding**: `MultiInterval` rounds a float result to nearest; `OutwardMultiInterval` rounds it
  outward to the tightest float enclosure of the exact result, and an end that rounding moved is
  open. mixing the two gives an `OutwardMultiInterval`, by an operator or by a method taking another
  set (`MI(0.1).hypot(OMI(0.1))` is outward, as `OMI(0.1).hypot(MI(0.1))`). an end that only exact
  numbers give stays exact where it is rational, and a rounded end can lie an ulp past it. so in the
  outward class `A ⊆ B` gives, for an `f` that works point by point (the ops and functions, not
  `finite`, the complement, `^`, or the set that `difference`, `cancel_minus` or `cancel_plus` takes away), `f(A)` within `f(B).rounded()`, the tightest double cover of `f(B)`,
  and is sure to lie within `f(B)` itself only when every finite end of every operand is a float (`A.rounded()`
  makes them so, outward: round the inputs first, an exact constant too), or when no end of `f(A)`
  was rounded (an overflow to `inf` is a rounding, and a rounded end counts also where it
  does not show, because two parts of the image met over it and closed a gap). a result with a `HullWarning` or a
  `PrecisionLimitWarning` is wider than its tightest, and can stick out further:

  ```python
  >>> e = Fraction(1, 10**30)
  >>> A, B = OMI(Fraction(1, 9) + e, 1), OMI(Fraction(1, 9), 1)   # every end exact, A inside B
  >>> A.sqrt(), B.sqrt()                                          # sqrt(1/9 + e) is irrational: rounded down
  (OutwardMultiInterval.parse('(0.3333333333333333, 1]'), OutwardMultiInterval.parse('[1/3, 1]'))
  >>> A.sqrt().issubset(B.sqrt()), A.sqrt().issubset(B.sqrt().rounded())
  (False, True)
  >>> A.rounded().sqrt().issubset(B.rounded().sqrt())
  True

  ```

  to nearest, the ends are the exact result's, rounded. a closed end stays closed, and an open one is closed exactly
  when the double it rounded to is itself in the exact result (for a reverse op, a solution in `x`):

  ```python
  >>> A = MI(1.0, 2.0, start_closed=False, end_closed=False)
  >>> A / 10                  # the exact result is (1/10, 1/5): the double 0.1 is above 1/10, 0.2 above 1/5
  MultiInterval.parse('[0.1, 0.2)')
  >>> from multiinterval import mul_rev
  >>> mul_rev(10.0, A)        # the same set, asked backwards
  MultiInterval.parse('[0.1, 0.2)')

  ```

  so python's float answer at a point of an operand can be an open end's double and lie outside the result, at a
  closed end of the operand too, when that double is not in the exact result: in `%`, in `//` where a quotient passes
  the largest double, and in a reverse op beside an end of `x`:

  ```python
  >>> MI(-0.3, -1e-20, start_closed=False) % 0.1, -1e-20 % 0.1     # -1e-20 mod 0.1 is just below 0.1
  (MultiInterval.parse('[0.0, 0.1)'), 0.1)
  >>> import warnings
  >>> y = MI(0.0, 1e-10, start_closed=False)
  >>> with warnings.catch_warnings(action='ignore'):           # a HullWarning: too many integers
  ...     MI(-1e300, -1.0) // y, -1e300 // 1e-10
  (MultiInterval.parse('(-inf, -10000000000.0]'), -inf)

  ```

  to nearest, as python's float, a value past the largest double is `inf` (`MultiInterval(1e308) * 10`
  is `[inf]`, the point, so `& (0, inf)` leaves nothing); the outward class keeps it as `(MAX, inf)`.
  the reverse ops meet `x` before rounding, as 1788 does: to nearest, with a float operand, the result is the rounding
  of the solutions that lie in `x`, so it is empty exactly when none does. where they round onto a double that `x`
  excludes, the result can hold it. a float `x` is the exact number it holds, so a rounded solution
  passed back as a point usually holds none; to ask whether it is the double nearest one, meet `x` afterwards:

  ```python
  >>> from multiinterval import mul_rev, sqr_rev
  >>> mul_rev(3.0, 1.0, 1 / 3)       # the double 1/3 is below 1/3
  MultiInterval.parse('{}')
  >>> sqr_rev(2.0) & MI(2 ** 0.5)    # round first, then x
  MultiInterval.parse('[1.4142135623730951]')

  ```

  far out, an interval `x` can still return its end doubles, because solutions inside it round to them
  (`sin_rev(0.5, MI(1e299, 1e300))` is `[1e+299, 1e+300]`)
* **a faster backend, optional** (M16e): `pip install multiinterval[fast]` adds gmpy2, and
  `MULTIINTERVAL_BACKEND=gmpy2` (or `auto`: gmpy2 when it imports, else the pure path, silently) picks
  it at `import multiinterval`. it computes the same doubles as the default pure-python path, only
  faster (a few times for the elementary functions at a float, less over a whole set, little for
  arithmetic), and changes no flag, so every result is the same either way, with one exception: a value
  the pure path gives up on (a `PrecisionLimitWarning`, above) gmpy2 may return as the tight double, without the warning:

  ```python
  >>> from multiinterval import OutwardMultiInterval
  >>> OutwardMultiInterval(0.5, 2.0).exp()
  OutwardMultiInterval.parse('(1.648721270700128, 7.38905609893065)')
  >>> OutwardMultiInterval(0.1) + 0.2
  OutwardMultiInterval.parse('(0.3, 0.30000000000000004)')

  ```

  reporting a result, say which backend computed it: `multiinterval.backend.name()` is `'python'` or
  `'gmpy2'`
* **warnings**: every lossy or surprising step warns with a subclass of `IntervalWarning`
  (`DomainClippedWarning`, `IndeterminateResultWarning`, `HullWarning`,
  `EmptySetPropagationWarning`, `PowerLimitWarning`, `PrecisionLimitWarning`, `StepLimitWarning`). the text
  names the operation as you wrote it (`//`, `sqrt's derivative`), where it is about one operation, and holds no
  values, so python's default filter shows one line's warning once; the values it is about, where it is about
  particular ones, are strings in its `operands` (and, under an `error` filter, in a note of the traceback)
* **text form**: `repr` evaluates back and `str` is what `MultiInterval.parse` reads. an int too long
  for python to write in decimal (past `sys.get_int_max_str_digits()`, 4300 digits by default) is
  written in hex (`0x...`), which `parse` reads, so neither `repr` nor `str` of a set, a time set or
  a `Size` raises; `parse` keeps python's limit on a decimal literal. a number in that text is one
  python's `int`, `float` or `Fraction` reads, in ASCII digits (`-5`, `1_000`, `.5`, `1e-05`,
  `1 / 3`, `inf`; also `∞` and hex), and two items need `,` `;` `|` or `∪` between them: white space only
  pads, so `[1 2]`, `- 5` and `[0.1.2]` are `ValueError`s. a separator stands only between two items
  or two numbers, so a trailing or doubled one is a `ValueError` too (`[1,]`, `{1,}`, `{1,,2}`),
  while `{}`, `[]` and blank text are the empty set (`multiinterval.fmt` has the grammar)
* **1788's signals** (M13g): `UndefinedOperation` raises `UndefinedOperationError`, a `ValueError`,
  so a 1788 constructor or `DecoratedInterval` given invalid input stops, as `MI(2, 1)` does; hence
  there is no NaI. `PossiblyUndefinedOperation` would be `PossiblyUndefinedOperationWarning`, an
  `IntervalWarning`, with the result returned; the exact parser can always decide validity, so it
  is never emitted today
* **ieee 1788**: not a runtime mode. the test suite runs every statement of all 19 files of the
  ITF1788 suite, 9542 vectors of 111 ops, through an adapter, the 8306 interval-valued ones a second
  time through `OutwardMultiInterval`, the 167 numeric ones twice more with float operands, and the
  1226 with a decorated operand or result through `DecoratedInterval` with their decoration checked
  (398 more are booleans or numbers of a decorated interval, which take its interval part); all of them match
  except the 271 vectors under 185 listed divergences where the semantics differ on purpose or the
  vector needs a NaI, and 64 on a decoration alone (12 in the exact pass only; 52 `mulRevToPair`
  pairs whose set matches) (`tests/itf1788/`, measured 2026-09-27 at M13's merge). no statement is
  skipped
* **the 1788 layer** (M16b): `from multiinterval import ieee1788` gives 1788's inf-sup binary64
  intervals, bare and decorated, as one class, `ieee1788.Interval`, over the library: every set is
  the library's, converted in by 1788's input rule and out by its output rule (attained infinities
  dropped, the hull rounded outward to doubles, an infinite end open), with 1788's answer where it
  defines another (cancellation's "no answer" is entire, touching intervals `meets`,
  `mul_rev_to_pair` decorated as the division, NaN for the numbers of the empty set and a reduction
  with no value). 1788's names in snake_case, and `ieee1788.NAMES` in
  1788's own spelling. a third conformance pass runs every vector through it and compares exactly:
  all match but 104 vectors under 94 rows (no NaI, tighter than the vector, exact parsing;
  2026-09-28)

## departures from ieee 1788

where the library answers otherwise than 1788, on purpose, and where each choice is recorded: each quoted
name is a decision's title (one record each in `docs/decisions/`) or a heading of `docs/decisions.md`, the
dated log they were imported from, where the owner's answers to the open questions are too (`v2-plan.md`'s
headings are in `docs/archive/v2/`). 1788's own answers are in `multiinterval.ieee1788`, the thin layer. the itf1788 adapter
(`tests/itf1788/test_itf1788.py`) names the rows each departure produces; most produce none, since the
adapter compares closed hulls in binary64 (`docs/archive/v2/v2-plan.md` "ieee 1788"). surveyed 2026-09-30.

| | 1788 | this library | recorded |
|---|---|---|---|
| sets | connected intervals; a hull (`1/[-1, 1]` is entire) | finite unions (`[-inf, -1] ∪ [1, inf]`); reverse ops give the union | "ieee 1788"; "division semantics vs ieee 1788" |
| ends | closed; infinity never attained | open or closed; ±inf are points, `[inf]` is legal | "closure at infinity", "constructor default for an infinite bound"; "domain and semantics" |
| numbers | a floating-point format | int and Fraction exact, never rounded (a power past 2**22 bits is a float) | "`int / int` that is not integral" |
| indeterminate points | not writable | `[0] * [inf]`, `1/[0]` are empty, with a warning | "indeterminate corners", "a box that *is* an indeterminate point" |
| a domain end with no value | dropped (`log([0])` empty) | its limit, a point (`log([0])` is `[-inf]`) | "elementary and step functions"; rows: degenerate infinities |
| rounded ends | closed | outward, a moved end is open | "arithmetic" (flags at rounded ends) |
| rounding | every result encloses | `MultiInterval` rounds to nearest as python's float (overflow is the point `inf`); `OutwardMultiInterval` encloses; pown to nearest is correctly rounded, not libm's `pow` | "arithmetic" (rounding) |
| reverse ops and `x`, to nearest | `x` first, then enclose | `x` first, then round to nearest: the rounding of the solutions in `x`; a part of them rounding onto one double can be kept as it, even one `x` does not hold | "to nearest, a reverse op's exact preimage wholly past MAX squeezes to the point `[±inf]`" |
| periodic reverse ops | the hull | exact pieces; the hull past 1000 or over an unbounded `x` | "a reverse op whose answer has infinitely many or very many pieces" |
| step functions | `floor([-1.5, 1.5])` is `[-2, 1]` | the points `{-2, -1, 0, 1}`; the hull past 1000 | "elementary and step functions" (no decision of its own) |
| cancellation | entire as "no answer" | the Minkowski difference | "`cancelMinus(A, B)` is the Minkowski difference"; rows: cancellation as a Minkowski difference |
| relations | `overlap([1, 2], [2, 3])` is meets | overlaps: they share the point 2 | "comparisons"; rows: cut-based relations |
| interval orders | `less`, `strictLess` | `weakly_less()`, `strictly_less()`; `<` is pointwise, a `TruthSet` | "names for 1788's interval orders" |
| NaI and signals | NaI; signals are flags | no NaI; UndefinedOperation raises, PossiblyUndefined warns | "decorations (com/dac/def/trv/ill)"; "2026-09-26 revision: owner answers to the open questions"; rows: no NaI |
| parsing | may round first | exact: validity decided on the exact bounds | "M13's proposed categories and choices" (b); rows: exact parsing decides validity |
| constructors | the binary64 hull | the exact set (`[0.1, infinity]` is `[1/10, inf)`); the hull is `ieee1788.text_to_interval` | "2026-09-26 revision: M13g part 1"; "the 1788 layer (M16b)" (d) (the owner's question closed as built, 2026-10-03) |
| tightness | some vectors 1-2 doubles loose | the tightest enclosure | "M13's proposed categories and choices" (a); rows: tighter than the vector |
| decorations | on every op; decided in binary64 | only on `DecoratedInterval`; decided on the exact set, per piece | "decorations (com/dac/def/trv/ill)"; "M13's proposed categories and choices" (c), (d); "2026-09-26 revision: M13g part 3" |
| mulRevToPair's decoration | the first interval as `c / b` | `mul_rev` is one op, trv; 1788's pair is `ieee1788.mul_rev_to_pair` | "the 1788 layer (M16b)" (c) (the owner's question closed as built, 2026-10-03); rows: decoration expectations |
| numbers of the empty set | NaN | `ValueError`; `mig`/`mag` of the set, not the hull; `ieee1788`'s are NaN | "1788's numeric ops on a multi-interval"; the layer: "the 1788 layer (M16b)" (b) (the owner's answer, 2026-10-03) |
| reductions | NaN for nan, `inf + -inf`, `0 * inf` | `ValueError`; `ieee1788`'s are 1788's: NaN, but `inf` for an infinity operand of sumAbs and sumSquare, and `-0.0` for an exact zero rounded down | "2026-09-26 revision: owner answers to the open questions"; the layer: "the 1788 layer (M16b)" (b) |
| zero | signed | one zero (but the layer's reductions give 1788's signed zero); the scalar functions never return `-0.0`, in any direction (`sin(-0.0)` is `0.0`) | "2026-09-22 revision: signed zero dropped" |
| warnings | none | `EmptySetPropagationWarning`, `DomainClippedWarning`, `IndeterminateResultWarning`, `HullWarning`, `PowerLimitWarning`, `PrecisionLimitWarning`, `StepLimitWarning` | "empties and warnings" |

not departures but additions with no 1788 counterpart: `%`, `//`, `divmod`, `round(ndigits)`, the
Allen relations and matrices, `TruthSet` comparisons.

## stability

property or method: an accessor that names a part of the set or asks a yes/no question of it is a property (`inf`, `sup`, `hull`, `closed_hull`, `interior`, `pieces`, `cuts`, `size`, `degenerate_points`, `sort_key`, `positive`, `negative`, `is_empty`, `is_finite`, `finite` and the other `is_*`); an operation, a function, or a number computed by a 1788 rule (with a rounding direction) is a method (`mid()`, `wid()`, `rad()`, `mag()`, `mig()`, `mid_rad()`, `complement()`, `sqrt()`, `floor()`). the rule is kept through 2.x, and no name is flipped before 3.0 since that breaks callers.

public, kept through 2.x: the names in `multiinterval.__all__` and the methods and properties of those classes, the
`multiinterval.ieee1788` module, `MULTIINTERVAL_BACKEND` and `backend.name()`, the text `str` prints and `parse` reads,
and the `repr`s that evaluate back. internal, free to change in any release: every other module's names (`kernel`,
`applicator`, `ops`, `functions`, `elementary`, `rounding`, `steps`, `modulo`, `numeric`, `fmt`, `numpy_compat`, the
rest of `backend`, `literals.Literal`, `reverse.Branch`). provisional, free to gain keyword arguments and fields (and
return types to widen) in a 2.x: `newton`, `solve`, `Root`, `RootBox`, `Dual`, `derivative`, `gradient`, `jacobian`, and
`allen_matrix()` / `allen_relations()`. raising the python floor is a minor release. `elementary.EXACT_POWER_LIMIT` and
`EXACT_RESULT_LIMIT` are constants, not settings, and so is the work budget past which a value (a power, or a named function's) that cannot be rounded
is given up on. a 2.x keeps the name `PrecisionLimitWarning` and its guarantee (a directed result is a valid bound at most
one ulp loose; a nearest result is within one ulp of the value). it does not keep the budget's value or unit: which
inputs warn, and which double they get, may change, and a 2.x may return the tight double where 2.0.0 gave up.
`multiinterval.__version__` is the installed version.

## layout

* `multiinterval/` — the package (the layout names modules; `## stability` says which names are public): `cuts` (the representation), `kernel` (set algebra on cut tuples),
  `fmt` (printing and parsing), `multi_interval` (the two classes), `relations`, `applicator` and
  `ops` (arithmetic), `modulo`, `steps` (floor, ceil, round, sign), `functions` and `elementary`
  (the elementary functions over sets, and at one point), `numeric` (midpoint, radius, width,
  magnitude, mignitude), `reductions` (sums and dot products of numbers), `reverse` (the reverse
  ops), `literals` (1788's interval literals and constructors), `decorated` (1788's decorated
  type), `autodiff` (`Dual`, `gradient`, `jacobian`), `solver` (`newton`, `solve`, `RootBox`),
  `time_interval` (`DateTimeInterval`, `TimeDeltaInterval`, `NEG_INF`, `POS_INF`; pandas imported only by
  `to_pandas()`),
  `numpy_compat` (numpy's hooks, numpy imported only when numpy calls them), `backend` and `_gmpy2`
  (the optional gmpy2 backend), `rounding`, `errors`; and `ieee1788` (1788's intervals over the
  library, not imported by `multiinterval`)
* `tests/` — the suite; `tests/oracles.py` holds the brute-force reference the arithmetic is checked
  against, `tests/itf1788/` the vendored conformance vectors (Apache 2.0, LGPL-2.1-or-later or
  all-permissive per file; see its README)
* `docs/decisions/` — every decision, one record each (`context-engine decision find <words>` searches them);
  `docs/decisions.md` is the dated log they were imported from, frozen
* `docs/records.md` — what was built after v2, each item's evidence
* `docs/archive/v2/` — the v2 plans, read-only: the design (`v2-plan.md`, its "current design" the fullest
  statement of the semantics as built) and the milestones with their records (`v2-implementation-plan.md`)
* `HANDOFF.md` — the orientation note for whoever works here next; what is open (ranked items, questions
  for the owner) is the board, `tasks/` (`context-engine task list`), and the session log is
  `docs/ledger/session-log.md` (older entries in `docs/session-log.md`)
* `references/` — papers and the modulo derivations; `v1-readme.md` is the previous implementation's
  README, kept for its notes. v1 itself was deleted on 2026-10-04 once v2 did everything it did
  (`references/v1-parity-2026-10-04/`); git history has it (`git show 22e16f8:archive/v1/multi_interval.py`)

## python version

python 3.12.5 or later, and the `.5` matters. on python 3.12.0 to 3.12.4 (and on 3.11), `Fraction.__pow__` turns its
base into a float before this library sees it, so a `Fraction` raised to an interval is computed from a rounded base:
`Fraction(1, 3) ** OutwardMultiInterval(2)` gives `(0.11111111111111109, 0.1111111111111111)`, which does not contain
1/9. from 3.12.5 it is exactly `[1/9]`. the library cannot detect or undo this, and gives no warning.

if you force an install on an older 3.12 anyway (`pip install --ignore-requires-python`), expect `Fraction ** interval`
to be off, for every class here (`MultiInterval`, `OutwardMultiInterval`, `DecoratedInterval`, `Dual`, `ieee1788.Interval`):
usually in the last digit, but a base too small or too big for a float becomes 0 or raises `OverflowError`, and an
outward or 1788 result may not enclose the true value. put the base in an interval first and it is right:
`OutwardMultiInterval(Fraction(1, 3)) ** 2`. no other operator is affected, and it is the only fault the test suite
showed on 3.12.3 (2026-12-22); those versions are not tested otherwise.

## status

`2.3.0`, on the `master` branch. the time layer is back on the v2 class (M8, 2026-10-04).

## tests

```
python -m pytest -q
```

needs `pytest`, `hypothesis`, `python-flint`, `gmpy2`, `numpy` and `pandas` (`pip install -e .[test]`);
the library itself needs none of them. the library's own
warnings are errors inside the suite. `HYPOTHESIS_PROFILE=fuzz` runs every hypothesis test
randomized at `FUZZ_MULTIPLIER` (default 10; 100 until 2026-09-27) times its examples, as
`.github/workflows/fuzz.yml` does on every push to `master` or a work branch and `tools/prepush.sh` does locally.
