# Changelog

## Upgrading, in short

What can change for your code, by release. Each release's section has the details.

* **2.4.0**: a 0 that comes from a float 0 at `0 * inf` or `0 / 0` is a float, no longer the exact `0`, in
  `OutwardMultiInterval` and in `//`, `divmod`, `derivative` and `newton` of both classes: a later op with an exact
  number can give an enclosure where it gave an exact value. Operations on open float ends are faster.
  `newton` returns fewer roots, since results that touch are tidied: code that counts them or expects widths within
  `tol` may see a difference. `NEG_INF` and `POS_INF` are deprecated: an infinite end of a time set is `-math.inf` or
  `math.inf`.
* **2.3.0**: with a float operand, a reverse operation (`mul_rev`, `sqr_rev`, ...) asked about an `x` that only
  reaches a rounded solution (the single point, or an interval ending at that double) no longer returns that double:
  a point `x` gives `{}`. Some float results gain a closed end. Operations on open float ends are slower (partly won
  back since: see 2.4.0).
* **2.2.0**: needs Python 3.12.5 or later; a `Dual` kept from an old derivative raises; numpy time types are refused
  as numbers; a naive and an aware time set with no finite end raise `TypeError` together, and `to_pandas()` raises
  `ValueError` where it would have moved an end; `newton` and `solve` check their limits; there are new warnings and
  new warning texts; some float results differ.
* **2.1.1 and 2.1.0**: with floats and exact numbers mixed, some ends are exact where they were rounded.
* **2.0.0**: a rewrite of v1: see "changed from v1" and "removed".

## 2.4.0 (2026-12-28)

* `newton` returns a `Roots`, and `solve` a `RootBoxes`: tuples, equal to plain ones, with `.proved`, `.unproved`
  and `.stopped_early` (whether `max_steps` ran out), and `Roots` with `.enclosure`, the union of the intervals
* `newton`'s results are tidied. Unproved roots that touch are united (a continuum of zeros, `abs(x) - x` on
  `[-1, 1]`, was thousands of roots and is one); pieces beside a proved zero, and pieces with no zero, are dropped
  where `f` is proved monotone. An unproved root can now be wider than `tol`
* `newton` proves more, and rules more out, with `f`'s derivatives up to the third and its signs at the ends: a
  multiple zero at a rational point (`x**2 - 2*x + 1` on `[-10, 10]` was nine roots, one of them proved, and is one
  proved root; `(3*x - 1)**3` and `x - x.sin()` are proved), two close zeros (`(x - 1) * (x - 1 - 1e-15)`), a zero at a
  kink, and near misses. A double zero at an irrational point stays unproved
* A piece on which `f` is proved constant is not split: `abs(x) - x` on `[-1, 1]` took 6 seconds and takes a few
  hundredths
* `newton` splits only a few times more where `f` overflows to the whole line: `t.exp() - 3 * t` over all the reals
  gave 4997 roots and a `StepLimitWarning` and gives three, two of them proved
* `OutwardMultiInterval`: a 0 that `*` or `/` takes from a float 0 at `0 * inf` or `0 / 0` is a float. It was
  the exact `0`: `(-inf, -2.0) * 0.0` was `[0]` and is now `[0.0]`, as with finite ends and in `MultiInterval`. The
  numbers and flags are the same, but a later op with an exact number sees the difference: `x.fma(0.0, Fraction(1, 3))`
  for that `x` was the exact `[1/3]` and is now the enclosure `(0.3333333333333333, 0.33333333333333337)`
* The same in what divides or multiplies outward inside. `//` and `divmod`, in both classes: `[0.0] // [0, 3]` was
  `[0]` and is now `[0.0]`. `derivative` and `newton` of an f with a float 0 in it, over a set out to infinity or a
  quotient at 0: an exact slope can now be its enclosure, as it was over a bounded set
* Faster, with the same results: 2.3.0 made operations on open float ends 1.4 to 2.9 times slower.
  Arithmetic, `exp`, `log`, the trigonometric functions, `pow` and the like now take 30% to 60% less time there than in
  2.3.0, and `mul_rev`, `pow_rev1`, `pow_rev2` and `cosh_rev` about a fifth to a third less. `sqr_rev`, `sin_rev` and
  `expand` are as they were in 2.3.0
* `mul_rev` with an unbounded `b` no longer raises where a bound of `x` or `c` is outside the float range:
  `mul_rev([1.0, inf), [0.0, 1.0], [Fraction(1, 10**400), 1])` raised `ValueError: nan is not a point of the extended
  reals`, and a huge bound raised `OverflowError`
* A derivative nested three deep no longer raises `AttributeError: ... has no attribute '_value'` for a power with a
  tiny or huge base and a set as its exponent, such as the third derivative of `(w + w) ** MultiInterval(5.5)` near
  `1e-111`. This was so in 2.3.0 too.
* The infinite ends of `DateTimeInterval` and `TimeDeltaInterval` are written `math.inf` and `-math.inf`:
  `DateTimeInterval(-math.inf, noon)`. `NEG_INF` and `POS_INF` still work, with a `DeprecationWarning`, and are not
  exported by `import *` any more; `MultiInterval(1, POS_INF)` was a `TypeError`. `inf` and `sup` give an infinite end
  as a float equal to `math.inf` or `-math.inf` that also orders against datetimes and timedeltas; it was an object
  equal to neither, and a comparison or arithmetic with a number raised. `repr` writes `math.inf`, so reading one back
  needs `math` imported
* Documentation, no change in behaviour: the README is short, and the detail is in a new
  [guide](https://averykhoo.github.io/multiinterval/guide.html) with a tutorial, concepts, how-to recipes and a
  behaviour reference, also published as [llms.txt](https://averykhoo.github.io/multiinterval/llms.txt); public
  methods that showed nothing in `help()` have a description, and `help(multiinterval)` starts with what the library
  does and where it may surprise you; the reverse operations say that a float point `x` can
  give the empty set; and how to format ends, and which `str` outputs cannot be read back, are written down.

## 2.3.0 (2026-12-27)

### upgrade note: some reverse op calls that returned a point now return `{}`

**to nearest, a reverse op now checks `x` first and then rounds.** with a float operand the result is the
rounding of the solutions that lie in `x`, and it is empty exactly when none does. a float `x` is the exact number it
holds, so a rounded solution passed back as a point `x` usually holds no solution. these returned that point and now
return `{}`:

* `mul_rev(3.0, 1.0, 1/3)` and `mul_rev(10.0, 1.0, 0.1)`
* `sqr_rev(2.0, math.sqrt(2))`, `cos_rev(0.0, math.pi/2)`, `tan_rev(1.0, math.atan(1.0))`
* `pow_rev1(2.0, 2.0, math.sqrt(2))`, `pow_rev2(2.0, 3.0, math.log2(3))`
* `sin_rev(0.5, 1e300)`, where sin of 1e300 is -0.818
* the same at the last double of an interval: `mul_rev(3.0, 1.0, MultiInterval(0.0, 1/3))`,
  `sqr_rev(2.0, MultiInterval(math.sqrt(2), 2.0))`, and with a `Fraction` end of `x` between that double and 1/3

**to get the old answer** (is `x` the double nearest a solution?), round first and meet `x` afterwards:
`sqr_rev(2.0) & MultiInterval(math.sqrt(2))`, `mul_rev(3.0, 1.0) & MultiInterval(1/3)`. for `sin_rev`, `cos_rev` and
`tan_rev` over all the reals that is a hull, so give the `x` around the point:
`cos_rev(0.0, MultiInterval(1.0, 2.0)) & MultiInterval(math.pi/2)`.

what this takes out is only at the ends of `x`. it does not change `OutwardMultiInterval`, operands with no float among
them or calls without `x` (a call without `x` can still gain a closed end from the change to rounded ends, below). a closed solution still
gives its double (`mul_rev(3.0, 1.0, MultiInterval(1/3, 1.0))`), and a part of the answer that rounds wholly onto one double can still be that double. one point can be new: with a
removed double out of the way, such a point at the next double can be found (the two fixes below add or remove points
too). the hull of a periodic op over a wide `x` can start or end further in. where it cannot be decided within the work
budget, the double stays, with a `PrecisionLimitWarning`.

**it costs time** where a result reaches an end of `x`, as each such end is asked about. small calls take up to about 5
times as long, most of them 1 to 3 times. with many pieces of `x` the factor is large, though the time still grows with
the number of pieces, not its square: `abs_rev` of 2400 pieces takes 0.5 s, was 9 ms; `mul_rev` of 1000 pieces 0.25 s
(0.9 s with `Fraction` ends), was 7 ms (22 ms); `pow_rev1` of 1000 pieces with `Fraction` ends 2 s, was 23 ms. calls
whose result reaches no end of `x`, and calls without `x`, are about as before.

### results that change

* **to nearest, a reverse op holds a double at a closed end of `x` that is itself a solution.** where a piece of the
  answer rounded onto that end and was open there, meeting `x` dropped it whole: `tan_rev(c, x)` for `c` the union of
  `[1.0, 1.0000000000000002)` and `[1.0000000000000004, Fraction(9007199254740997, 9007199254740992)]` and `x =
  MultiInterval(0.7853981633974484, 0.7853981633974486)` now holds `[0.7853981633974484]`, whose tangent is in the
  first piece. it was so in 2.2.0 too
* **to nearest, a reverse op no longer adds a second double that nothing rounds to** beside an end of `x`. where a part
  of the answer lay between two doubles of `x`, both could be added when another piece of the answer started at one of
  them: `sin_rev(c, x)` for `c` the union of `[Fraction(2476099, 2492906), 0.9932580690968694)` and
  `[Fraction(559154583733425, 562949953421312), 0.9932580690968696]` and `x = MultiInterval(7.737796263485003,
  12.737796263485002)` held `7.737796263485004`, which is no solution; it is now open there. it was so in 2.2.0 too
* **to nearest, an open rounded end is closed when the double it rounded to is in the exact result**, where
  before it stayed open and the double was left out. `MultiInterval(1.0, 2.0, start_closed=False, end_closed=False) / 10`
  is `[0.1, 0.2)` (was `(0.1, 0.2)`): the exact result is `(1/10, 1/5)`, and the double 0.1 is above 1/10. it holds for
  the arithmetic (`fma`, powers, `%`, `//`, `expand` and `cancel_minus` among it), the elementary functions, `atan2`, `pow`,
  `hypot` and the reverse ops, where the exact result is the preimage met with `x`: `mul_rev(10.0, A)` gives the same
  `[0.1, 0.2)`. a result only gains points, each the single double at an end that was open: no point is lost and no
  end moves (two pieces that meet at such a double become one). `OutwardMultiInterval` and results with no float among
  the operands are as before. where a value is given up on the end stays open, and `pow_rev1` and `pow_rev2` can now
  give a `PrecisionLimitWarning` for it
* the cost of that, measured on small calls: with open float ends, `+ - * /` take about twice as long, the elementary
  functions up to 3 times and the reverse ops up to about 3.5 times. with closed ends, up to about 20% longer, and
  `expand` 55% (partly won back since: see 2.4.0)

## 2.2.0 (2026-12-26)

* **python 3.12.5 or later** (was 3.12): older 3.12 computes `Fraction ** interval` from a rounded base, so an outward
  result could miss the true value.
* **derivatives nest** (second and higher derivatives, `derivative` inside `newton` or `solve`); nested calls used to
  raise `TypeError` or give wrong numbers with no error.
* **`solve` is faster**, and so are `gradient` and `jacobian`; several hangs and many wrong derivatives are fixed.
* **more warnings, fewer repeats**: a derivative that may be wrong to nearest, a reverse op that cannot decide, and
  `newton` or `solve` out of steps now say so; a warning names the operation you wrote and shows once per line.
* **results to nearest change** where floats are involved: most false one-double gaps and missing closed ends are gone.
* **can it break code?** it can. no public name is removed, but a few inputs that were accepted now raise, a kept or
  hand-made `Dual` behaves differently, a test that compares exact floats may see other values, and a filter that turns
  warnings into errors may raise on the new ones: read the first two groups.

### needs attention when upgrading

* **python 3.12.5 or later is required.** older 3.12 rounds the base of `Fraction ** interval` to a float before the
  library sees it, so `Fraction(1, 3) ** OutwardMultiInterval(2)` did not contain 1/9. details and a workaround are in
  the [guide](https://averykhoo.github.io/multiinterval/guide/reference.html#python-versions-before-3125).
* **a `Dual` now belongs to the derivative that made it.** (`Dual` is the number type `derivative` passes to your f.)
  * using one after that derivative is over, in a later derivative, `newton` or `solve`, or as the point of one, raises
    the new `NestedDerivativeError` (a `TypeError`). a cache of `Dual`s keyed by `x.value` gave the right `derivative`
    a second time, and now raises.
  * a `Dual` you make by hand outside a derivative is a constant inside a later one: with `u = Dual.variable(5)`,
    `derivative(lambda x: x * u, 2)` was `[7]` and is a `Dual` of value `[5]`.
  * the rest of the rules are under "new" below.
* **numpy `timedelta64` and `datetime64` are refused** (`TypeError`) where they were read as plain numbers: in `sum_`,
  `sum_abs`, `sum_sqr`, `dot` and the 1788 reductions (`np.timedelta64(3, 'ns')` was 3), and as arrays of any unit
  meeting a `MultiInterval`, `DecoratedInterval` or `Dual` (`np.array([3], 'm8[ns]') + MultiInterval(1)` was `[4]`).
  `==` and `!=` still answer, nothing equal.
* **naive and aware times no longer mix silently.** `union`, `intersection`, `difference` and `symmetric_difference` of
  a `DateTimeInterval` with no finite end (empty, or `[-inf, inf]`) now raise `TypeError` for a naive and an aware
  operand together, as the operators do. before, the second was read as the first one's kind, off by the utc offset.
* **`to_pandas()` never moves an end.** where the utc offset has a fraction of a second and pandas reads the end a
  microsecond off, it now raises `ValueError`; convert first with `astimezone(datetime.timezone.utc)`. no zone in use
  has such an offset.
* **`newton` and `solve` check `tol` and `max_steps`:** nan or negative is a `ValueError`, a bool or a non-number a
  `TypeError`. before, `max_steps=-1` gave the whole box back as unproved and `tol=nan` ran as 0. `math.inf`, `1e6`
  and a `Decimal` are still accepted.
* **a bound of the wrong type is a `TypeError` whichever side it is on.** beside a nan (or `NaT`) other bound it raised
  `ValueError` or `UndefinedOperationError` (`nums_to_interval`, `nums_to_decorated_interval`, `MultiInterval(nan,
  'a')`, `from_pieces`, a slice, the time sets).
* **`del` on an attribute of a `TruthSet`, `POS_INF` or `NEG_INF` raises `AttributeError`;** `del TruthSet.TRUE.values`
  broke the shared constant.
* **new warnings**, which matter if you turn warnings into errors. the values are the same as without them.
  * `IndeterminateResultWarning` from `derivative`, `gradient` and `jacobian` of a `MultiInterval`, where rounding to
    nearest may have made the result wrong: a derivative of 0.0 times a factor that overflowed (`(1000 + x * 1e-200 *
    1e-200).exp()` at 1.0 gives `[0.0]`, the true value about 2e34; some exact zeros warn too), or a nested derivative
    infinite after an overflow (the second derivative of `(t * 1e200).atan()` at 1e-60 is `[-inf]`, the true value
    about -2e-20). `OutwardMultiInterval` encloses the true value and does not warn.
  * `PrecisionLimitWarning` from a reverse op, once, where it cannot tell within its work budget whether `x` holds a
    solution (this was silent). such a solution counts as none, so the result may leave out the double it rounds to
    (or, asked about a part of `x` that rounding lost, counts as one). it takes an exact end of `x` or `c` of tens of
    thousands of bits placed next to a solution.
  * `StepLimitWarning` (new) from `newton` and `solve` when they reach `max_steps` with work left: every zero is still
    enclosed, but not narrowed to `tol`. only a `max_steps` of 10000 (the default) or more warns.
* **the text of every warning changed,** so a filter that matches the old text needs updating. it names the operation
  as you wrote it (`//`, `**`, `minimum`, `sqrt's derivative`, not `floor`, `pow2`, `min`, `div`) and holds no values,
  so python's default filter shows one line's warning once, not once per value. the operation is the warning's `op`,
  the values are strings in its `operands`, and a warning raised as an error shows them in a note.

### results that change

most of these are a `MultiInterval` (to nearest) with float ends, or floats and exact numbers mixed. all-exact interval
arithmetic is unchanged, and `OutwardMultiInterval`'s arithmetic, functions and reverse ops give the same sets except
where a bullet says otherwise.

* a result has a gap only where the exact result has one (but for the cases below). each part was rounded before the
  union, which could leave out single doubles:
  * mixed or all-float `+`, `-`, `*`, `/`, `%`, `divmod`, `**`, `expand`, `cosh`, `sech`, `cos`, `sec`, `atan2` and
    `mul_rev`; mixed `pow_rev1` between rational powers. `MultiInterval.parse('[-3.2, 0.3)') +
    MultiInterval.parse('(-2.5, 4.4] | (7.9, 9.6]')` is `(-5.7, 9.9)`, was two pieces without `4.7`. a gap the exact
    result has stays.
  * a gap that turns on pi (pieces a period apart, a piece of `sec` that holds a pole) or on an irrational power can
    still show, and `pow_rev1` of all-float operands is unchanged.
  * where the exact result has an isolated point that exact operands give as an exact number and floats give as its
    double, the result is now that exact point alone, so python's own float answer is no longer a member:
    `(MultiInterval(Fraction(-1, 2)) | MultiInterval(0.5)) / (MultiInterval(-3.0) | MultiInterval(3))` is `{ [-1/6] ,
    [0.16666666666666666] }`, without `0.5 / -3.0`.
* mixed float and exact ends no longer lose the value at a closed end by one double. each end is the outermost of the
  values at the operands' ends, each rounded by its own rule:
  * `+`, `-`, `expand`, `fma`, `hypot`, `%`, `divmod` and `//` (past 2**53): `MultiInterval(2, 8.3) + MultiInterval(1.2,
    Fraction(6, 5))` starts at `16/5`, was `3.2`, which left out `2 + 6/5`; `MultiInterval(Fraction(1, 10),
    0.1).expand(Fraction(1, 5))` ends at `3/10`, was `0.30000000000000004`. `np.add` and `np.subtract` follow. an end a
    float gives is a float, and is closed only if the exact result's is or a closed end gives it. a number the exact
    result leaves out stays out unless a float end rounds past it.
  * the one-argument functions, `rootn` and `log` to a base of a piece with one float and one exact end:
    `MultiInterval(Fraction(49, 5), 9.8).sqrt()` is `[3.1304951684997055, 3.130495168499706)`, was
    `[3.1304951684997055]`; also past the doubles (`MultiInterval(1e18, 10**30).exp()` is `(1.7976931348623157e+308,
    inf]`, was `[inf]`). `asin` and `acos` of a piece that reaches past ±1 can still miss it.
    a double that both ends round to is held whatever the flags, as for a piece with two float ends:
    `MultiInterval(1e17, math.inf, start_closed=False).atan()` starts closed, was open.
  * `sin` and `cos` of such a piece with an extremum inside: `MultiInterval(-0.3, Fraction(3, 10)).cos()` is
    `[0.955336489125606, 1]`, was `(0.955336489125606, 1]`. an exact end with a very long denominator is now fast and
    warns no `PrecisionLimitWarning`.
* `atan2` rounds every end to nearest where either piece has a float end; a part with no float end of its own was
  treated as exact: `MultiInterval(-0.5, 0.2).atan2(MultiInterval(-math.inf, 6))` ends at `3.141592653589793]`, was
  `3.1415926535897936)`, and `MultiInterval(0.0, 2).atan2(MultiInterval(-3.0, Fraction(21, 5)))` starts at `0.0`, was
  `0`.
* reverse ops keep solutions they lost:
  * `sqr_rev`, `pown_rev`, `cosh_rev`, `mul_rev`, `pow_rev1`, `pow_rev2`, `sin_rev`, `cos_rev` and `tan_rev` keep a
    solution in `x` beside an int or Fraction end that is no double, as the double it rounds to: `sqr_rev(2.0,
    MultiInterval(Fraction('1.41421356237309504880'), Fraction('1.41421356237309504881')))` is `[1.4142135623730951]`,
    was `{}`. where `x` holds no solution it is still `{}`, and a part of `x` with a solution in the result gets no
    second one from outside `x`.
  * the same ops, but for `mul_rev` and the two `pow_rev`, no longer lose the solution at a closed end of a piece with
    one float and one exact end: `sqr_rev(MultiInterval(Fraction(4, 5), 0.8), MultiInterval(0, 1))` is
    `[0.8944271909999159, 0.894427190999916)`, was `[0.8944271909999159]`. a double that both ends round to is held
    whatever the flags, as for a piece with two float ends.
  * the hull `sin_rev`, `cos_rev` and `tan_rev` give for a wide `x` (more than 1000 pieces), with a float operand, holds
    each closed end of `x` that is a solution and no longer ends short of one:
    `sin_rev(MultiInterval(0.5068854299491697, Fraction(9, 10), start_closed=False), MultiInterval(0, 7000))` ends at
    `7000]`, was `6995.795271742529)`. such a hull loses no solution; an end that is none can go. a wider `x` can still
    give a result without an end that a narrower one keeps.
  * with a float `c`, where every solution in a part of `x` with an exact end rounds out of it, the answer is the double
    they round to, and only if there is a solution: `sin_rev(0.5, 10**20 + 1)` is `{}`, was `[100000000000000000001]`.
* `cos`, `sin`, `sec` and `sech` ends:
  * to nearest, `cos` and `sin` of a piece with float ends keep the value at a closed end, where it is the same double
    as at an open one: `MultiInterval(0.0, 2 * math.pi, start_closed=False).cos()` is `[-1, 1.0]`, was `[-1, 1.0)`.
  * `cos`, `sec` and `sech` with a closed end at the float 0.0 reach the exact 1: `MultiInterval(0.0, 1.0).cos()` is
    `[0.5403023058681398, 1]`, was `[0.5403023058681398, 1.0]`.
  * `cos` of a mixed `[-x, x]` no longer depends on which end is the float: `MultiInterval(-1.0, 1).cos()` is
    `(0.5403023058681397, 1]`, was `[0.5403023058681398, 1]`.
  * `sin` and `cos` keep the exact type in either order: `cos` over `(0, b)`, `b` a Fraction just below 2 pi, is `[-1,
    1)`, was `[-1, 1.0)`.
* `minimum` and `maximum` give an end that an exact and a float number reach as the exact one, whichever operand comes
  first: `MultiInterval(1.0).minimum(1)` is `[1]`, was `[1.0]`. also in `OutwardMultiInterval`, `DecoratedInterval` and
  `np.minimum`, `maximum`, `fmin`, `fmax`. values, flags and warnings are unchanged. an exact end that is open, so not
  reached, lends no type: `MultiInterval(0, 5, end_closed=False).maximum(MultiInterval(-1.0, 5.0))` is `[0, 5.0]`, was
  `[0, 5]`.
* mixed operands keep, or drop, the exact type of an end more consistently; a value changes at most from an exact number
  to its double, or back:
  * an int or Fraction end of a dividend that is its own remainder is the outer one of the exact number and its double,
    so it can become exact or a float: `MultiInterval(Fraction(34, 25), 1.7) % MultiInterval(Fraction(5, 2), 3.0)` is
    `[34/25, 1.7]`, was `[1.36, 1.7]`, and `MultiInterval(1, Fraction(13, 5)) % MultiInterval(3, 4.0)` is `[1, 2.6]`,
    was `[1.0, 13/5]`. an exact end of the divisor is kept more often: `MultiInterval(1, 1e200) %
    MultiInterval(Fraction(1, 5), Fraction(1, 2))` ends at `1/2`, was `0.5`.
  * `cancel_minus`, `cancel_plus` and `//` keep an end that two exact ends give also where a float end lies within an
    ulp of it.
  * an end of `%` or `divmod` that only rounds to an exact number inside the exact result is a float: `[0.0, 0.5)`, was
    `[0.0, 1/2)`.
  * `MultiInterval.parse` and `from_pieces` keep a shared end exact beside a point written as one exact and one float
    number: `MultiInterval.parse('[-4, 2.0] | [2, 2.0]')` is `[-4, 2]`, was `[-4, 2.0]`.
* `expand` with mixed operands computes each end exactly and rounds it once: `MultiInterval(Fraction(5, 3)).expand(2.0)`
  is `[-0.3333333333333333, 3.6666666666666665]`, was `[-0.33333333333333326, 3.666666666666667]`; an exact number past
  the doubles no longer raises `OverflowError`, and open exact ends that round to one double keep that point instead of
  giving the empty set.
* `size` is the exact length rounded once, for float and for mixed ends, also with several pieces or two rays:
  `MultiInterval.parse('[-8.9, 4.3] | [5.1, 5.8] | [7.0, 8.2]').size.length` is `15.1`, was `15.099999999999998`. a
  running sum could overflow (`inf`) or raise `OverflowError` (`MultiInterval(0.5, 10 ** 400).size`), and two sizes of
  opposite infinite lengths added to `nan`.
* `fma` with a factor of 0 takes the type of an end from the float operand too: `MultiInterval(0.2, 1).fma(0,
  MultiInterval(Fraction(-4, 5), 8))` starts at `-0.8`, was `-4/5`.
* points outside the domain of `log`, `log2`, `log10`, `log1p`, `acosh`, `atanh` and `acoth` give no derivative, as for
  `sqrt`: `log` at -1 has the empty set, was `[-1]`. decorated, such a derivative is trv, and an
  `EmptySetPropagationWarning` is given where nothing is left.

### new

* derivatives nest, to any depth: a `derivative`, `gradient` or `jacobian` whose function uses the `Dual` of an outer
  one is right, where the outer derivative counted as the inner's: `derivative(lambda x: x * derivative(lambda y: x + y,
  1), 1)` is `[1]`, was `[2]`, and `newton` and `solve` over such functions could lose zeros. a derivative may be taken
  at an outer `Dual`, which was a `TypeError`: `derivative(lambda x: derivative(lambda y: y ** 3, x), 2)` is `[12]`. the rules:
  * an inner derivative that uses an outer `Dual`, or is taken at one, returns a `Dual` of the outer derivative, not a
    set. one at a number has a point of the outer one's class (outward or decorated, so it encloses there). it is trv
    where its function is undefined, so `newton` proves no zero there.
  * `NestedDerivativeError` is raised for what cannot be nested: `newton` or `solve` whose function uses an outer
    `Dual`; a `Dual(value, derivative)` made by hand in an inner function where a derivative of the outer `Dual` was
    read too; a `Dual` of a derivative still running in another thread.
  * one use is wrong with no error: an outer `x.value` in the inner function, whose dependence on `x` is lost.
  * a cache of `Dual`s keyed by `x.value` is wrong with no error for a `gradient`, `jacobian` or `solve` whose variables
    have equal values, as before, and `solve` can lose a zero.
  * `functools.lru_cache` works, but for two cases: a function that serves both `MultiInterval` and
    `OutwardMultiInterval` (which compare equal) needs `typed=True`; one that makes its `Dual` by hand and is called
    with a constant `Dual` can raise when a later call gets that result again.
  * with no derivative running, a kept `Dual` computes as before. `copy.copy` and `copy.deepcopy` of a `Dual` give the
    `Dual` itself.
* `Dual.constant` takes a number, as `Dual.variable` does; was a `TypeError`. inside a running derivative the number's
  point is of the kind the derivative runs in, outward or decorated.
* type checkers and editors see more: an `OutwardMultiInterval`'s constructors, operators, methods and parts are typed
  as one, not as `MultiInterval`; the 29 elementary functions of `DecoratedInterval` are visible; `ieee1788.Interval(1,
  2, 'com')` is accepted; the package has the `Typing :: Typed` classifier.
* an object array of `TimeDeltaInterval`s times or divided by a `MultiInterval` is elementwise; was a TypeError.
* `MultiInterval.parse` of only white space is the empty set, as of the empty text; was a `ValueError`.

### faster

* `solve` narrows a box by each row of `F` where the preconditioned step does little, and bisects the coordinate that
  moves `F` most: n = 3 systems with two zeros and one quadratic row take 2 to 12 times fewer calls of `F` (90 s to 12
  s). a few systems with several quadratic rows cost more, at worst 1.3x the calls measured. unproved boxes in the
  result can differ (slivers beside a zero on a corner of the splits), and so can which zeros are proved where
  `max_steps` ends the search or the zeros form a curve.
* `gradient`, `jacobian` and `solve` call `F` once per jacobian instead of once per variable: the same results, a whole
  `solve` 1.2x to 2.0x faster (n = 2 to 8). an `F` that looks at a `Dual`'s derivative (its own chain rule, a print, a
  comparison) is called as before, after one call that is thrown away.
* `%` by a number, `sin`, `cos`, `tan` and `cot` of hundreds of pieces that reach both ends of the range and never meet:
  `x % 1` for 500 pieces takes 0.07 s, was 24 s.
* reverse ops: quadratic in the pieces for a bounded `x` no more (`abs_rev` with 2400 pieces 0.05 s, was 3.7 s),
  and `sin_rev`, `cos_rev` and `tan_rev` no longer slow down with how far past the doubles `x` ends (`sin_rev(0.5,
  MultiInterval(0, 10**10000))` took over 20 s, now about 0.2 s).
* `sin_rev`, `cos_rev` and `tan_rev` to nearest over an `x` that ends far out: `sin_rev(0.5, x)` for `x` from -1e300
  to 1e300, both ends open, takes about 5 ms, was about 1 s, and to 1e50 about 2 ms, was 60 ms (one run each, on a
  busy 4-core machine). same results.
* `minimum` and `maximum` of sets of many pieces: 100 by 100 pieces 0.2 ms, was 66 ms.
* `acot` and `acoth` of a huge exact number answer at once: `OutwardMultiInterval(2**3000000).acot()` is `(0.0,
  5e-324)`, was `(-5e-324, 5e-324)` with a `PrecisionLimitWarning`, and `acoth` took half a minute.
* the price of the closed ends above, with mixed operands: `%` takes 10 to 40% longer; `+` and `-` are up to 2.7 times
  faster, or up to 1.8 times slower where a float and an exact end lie within a rounding of each other; `expand` 1.1 to
  2.6 times as long; reverse ops up to twice as long in the cases that changed, and up to some ten seconds where an int
  or Fraction end of `x` of tens of thousands of bits lies next to a solution (2.1.1 answered at once, without the
  solution).

### fixed

hangs and crashes:

* `sin_rev`, `cos_rev` and `tan_rev` with a float `c` ran for ever where `x` lies between two far-out neighbouring
  doubles or past the largest one, and raised `OverflowError` for an exact end past it: `sin_rev(0.5,
  MultiInterval(2**1024, 2**1024 + 50))` is `[inf]`.
* `newton` and `solve`:
  * no longer run for ever on int or Fraction ends with no double between them around an irrational or multiple zero; an
    end longer than 256 bits is rounded outward to 128 significant bits (more where `tol` needs them), so no zero is
    lost.
  * split by exponents also where an exact end is below the smallest double or past the largest, and bisect a piece
    wider than the largest double: `newton(lambda x: x ** 3 - x, MultiInterval(-1.7e308, 1.7e308))` gave the whole box
    back.
  

derivatives of an `OutwardMultiInterval` that could miss the true value by an ulp or so, where a nearest `MultiInterval`
met it:

* a quotient: `derivative(lambda x: OutwardMultiInterval(2.3322894908147522) / x, MultiInterval(1.4044386091364718))` is
  `(-1.1824340713781927, -1.1824340713781922)`, was `(-1.1824340713781925, -1.1824340713781922)`.
* a power with a `MultiInterval` constant as base or exponent.

derivatives at extreme arguments:

* `x / c`, `c / x`, `reciprocal()` and `rootn(-n)` where a square leaves the doubles: `derivative(lambda t: t / 1e-170,
  1.0)` is `[1e+170]`, was the empty set. a quotient by a constant is also tighter (`x / MultiInterval(1, 2)` has `[1/2,
  1]`, was `[1/4, 2]`), and `rootn(-n)` nearly always by a few ulps.
* `u ** v` with a set or `Dual` exponent: `derivative(lambda x: x ** MultiInterval(2.0), MultiInterval(1e-170))` is
  `[2e-170]`, was `[0.0]`. `x ** MultiInterval(2)` at 3 has the exact `[6]`, was `[6.0]`, and at 0 an exponent of 1 or
  more has its one-sided derivative, was empty.
* `asinh`, `acosh`, `atan`, `acot` and `acoth` past about 1e154: `asinh` at 1e200 has `[1e-200]`, was `[0]`, and
  `newton` proves a simple zero there.
* `tanh`, `coth`, `asin`, `acos`, `atanh`, `acoth` and `acosh` no longer cancel: `tanh` at 20.0 has
  `[1.6993417021166355e-17]`, was `[0.0]`. `tanh` and `coth` over a set can be an ulp or two wider.
* powers and roots are right to a few ulps (`x ** 0.1` was up to some hundred off), and `exp2`, `2 ** x`, `log10` and
  `log` near the top of the doubles no longer give `[inf]` or `[0]`.
* a derivative of zero stays zero where the op's own derivative overflows: `gradient(lambda x, y: x.exp() + y,
  [MultiInterval(1000.0), MultiInterval(2)])` is `([inf], [1])`, was `([inf], {})`. a further product of an overflowed
  value (`2 * x.exp() + y`) still gives `{}` there. a zero that is only underflow is kept too, with the warning above.
* `atan`, `acot` and `acoth` underflow to 0 far less often before a huge inner derivative multiplies it:
  `derivative(lambda x: (x * 1e200).atan(), MultiInterval(0.3))` is about `[1.11e-199]`, was `[0.0]`. a second
  derivative of `rootn(n)` or a fractional power can still overflow or underflow at the far extremes (`(x *
  1e-200).rootn(5)` at 1e-90 is `[-inf]`).

time sets:

* an int past python's 4300-digit limit on `str` no longer breaks a time set or a `Size`: they are written in hex, as
  `MultiInterval` does, and the methods and constructors raise their documented errors, with a long number shortened,
  not python's `ValueError: Exceeds the limit` (`nums_to_interval` raises `UndefinedOperationError`).
* an aware pandas `Timestamp` whose local year is outside 1 to 9999 is read exactly; was pandas' `NotImplementedError`;
  an error message that names one shows its UTC time.
* the `ValueError` of `to_pandas()` for an end past its range names the range it converts; an end at pandas' `NaT` count
  gives it too, was an `AssertionError` or another `ValueError`. the `OverflowError` past `timedelta`'s or a
  naive `datetime`'s range no longer mentions a display zone.

other:

* `sum_`, `sum_abs`, `sum_sqr`, `dot` and the 1788 layer's take `np.longdouble` and gmpy2's `mpfr` at their exact value,
  not rounded to a double first, which could put an upward sum below its operand; `ieee1788.sum_abs` and `sum_square`
  give `inf` for an infinity beside a nan of any type.
* `round` and `round_ties_away` of a `DecoratedInterval` with a numpy int `ndigits` could give the decoration `com` for
  `dac`, or raise.
* `x // 0` and `divmod(x, 0)` no longer add an `EmptySetPropagationWarning` to the `IndeterminateResultWarning`.
  `fma` gives one `IndeterminateResultWarning`, naming `fma`, not one each for `mul` and `add`.
* `TruthSet` of 1, 0 or a numpy bool holds the python bool: `bool()` of it was a `TypeError`.
* clearer errors, of the same types:
  * `MultiInterval.parse`, `OutwardMultiInterval.parse`, `fmt.parse` and `fmt.parse_value` of a non-str say `expected a
    str, got int`. parse errors shorten a long text and name a stray closing bracket.
  * `MultiInterval.from_pieces` of a wrong item names the documented shapes, `(lo, hi)` and `(lo, hi, lo_closed,
    hi_closed)`.
  * reverse ops with a `DecoratedInterval`, the reductions' `rounding` and `TruthSet` name what is wrong.

### docs

* to nearest, `%` and `//` can leave out python's answer at a closed end, by the rounding of an open end; the README
  says so, with examples.
* `derivative` encloses `f'` at the points where every op of `f` is differentiable at its argument. elsewhere it can be
  missing though `f` is differentiable (`x.cbrt() * x` at 0 gives the empty set).
* what `OutwardMultiInterval` promises for `A ⊆ B` was worded too strongly: `f(A)` lies within `f(B).rounded()`, and
  within `f(B)` itself when every finite end of every operand is a float or no end of `f(A)` was rounded. no result
  changed.
* the README says what works between sets and a pandas `Series` or `DataFrame`, and which functions a `Dual`
  does not have and what the third field of `size` counts.
* the README says that `==` compares sets, so `MultiInterval(1) == 1` is `False`, and names `eq_pointwise` and `in`.

## 2.1.1 (2026-12-13)

- with floats and exact numbers mixed (new in 2.1.0), `%` and `divmod` of an exact value that the divisor leaves as it is no longer split it in two: `MultiInterval(Fraction(-1, 3)) % MultiInterval(-inf, -2.0)` is `[-1/3]` again, was `[-1/3, -0.3333333333333333]` (`OutwardMultiInterval`: `[-1/3]`, was `(-0.33333333333333337, -1/3]`).
- the same rule across the pieces of `%`: a value that both an exact and a float operand end give is exact, one point, not two: `(MultiInterval(Fraction(-5, 2)) | MultiInterval(0.5)) % Fraction(-1, 3)` is `[-1/6]`, was `{[-1/6], [-0.16666666666666666]}` (outward `[-1/6]`, was `(-0.16666666666666669, -0.16666666666666666)`); and an exact point of `cancel_minus`, `cancel_plus` or `hypot` that an exact corner gives at one end stays that exact point (`hypot(Fraction(1, 10**400), MultiInterval(0) | MultiInterval(4.2e-257, 7.0))` starts `[1/10**400]`, was `[0.0, 1/10**400]`; outward was `[1/10**400, 5e-324)`).

## 2.1.0 (2026-12-13)

- `sin`, `cos`, `tan` and `cot` of a set of several pieces, and `x % m` and the remainder of `divmod(x, m)` for an exact scalar `m`, evaluate the cheapest pieces first and stop once the result is the whole range (a piece wider than the period gives it at once): same result and warnings, far faster when a wide piece sits beside pieces with huge ends (`sin` 739 ms to 2 ms, `x % 10` 124 ms to 3 ms, measured 2026-12-11). A `PrecisionLimitWarning` whose end the other pieces cover is dropped, even under an "error" filter for it, since it cannot change the result.
- `pow` settles a power of exact operands that stalls at a double tight and silent when the double it straddles is an exact rational power (for y = a/c, d**c is a perfect |a|-th power), comparing x with that root exactly (`(2 + Fraction(1, 2 ** 2000000)) ** 600`), instead of giving up with a `PrecisionLimitWarning`; an irrational root still gives up. `log` to a base near 1 no longer stalls.
- `ieee1788` reductions: a negative value that underflows to zero (`dot([1e-300], [-1e-300])`) is `-0.0` rounded to nearest or up, as 754 keeps the sign of an underflow; an exact zero is unchanged (1788 12.12.12: `-0.0` rounded down, `+0.0` otherwise).
- the package is typed: it ships a `py.typed` marker and every function and method carries type annotations, so a type checker reads the signatures (operands that the library takes by value are annotated `Any`)
- `fma`, `%`, `//`, `divmod`, `hypot`, `cancel_minus` and `cancel_plus` decide each end from the operand ends that give it, as `+ - * /` do: with floats and exact numbers mixed, an end that only exact numbers give stays exact instead of being rounded (`OutwardMultiInterval(1.5, 2).fma(1, Fraction(1, 3))` is `(1.8333333333333333, 7/3]`, was `(1.8333333333333333, 2.3333333333333335)`). Results only get tighter, never wider; all-float and all-exact operands are unchanged, and fma still rounds once. `f(A)` is a subset of `f(B)` when `A` is a subset of `B` now holds across types for these ops as it does for `+` (`% 3/7` failed on 1996 of 2000 random cases, now 0; 2026-12-12).
- tests: IEEE 754 binary64 vectors (UCBTest's 4840 correctly rounded add, sub, mul, div and sqrt rows, [`tests/ieee754/`](https://github.com/averykhoo/multiinterval/tree/master/tests/ieee754)) run as degenerate intervals in every rounding direction.
- the reverse functions (`sqr_rev`, `abs_rev`, `mul_rev`, `sin_rev`, ...) are typed to return `DecoratedInterval` when an operand is decorated, else `MultiInterval`, and the public constants are annotated
- warning silencing is thread-safe: a warning the library silences inside one thread (`decorated`, `ieee1788`, `solver.newton`) is no longer hidden from another thread running at the same time

## 2.0.0 (2026-12-10; release candidates 2.0.0rc1, 2.0.0rc2)

v2 is a rewrite of the v1 `Interval` / `MultipleInterval` code around one class, `MultiInterval`: a finite union of
disjoint intervals over the affine extended reals, each piece open or closed at either end. the package is now
`multiinterval`. it has no runtime dependencies (`gmpy2` is an optional speed-up, `numpy` and `pandas` are
optional readers); it needs python 3.12 or later. every operation returns exactly the set of values attained.
the guide has the full account of what it does; what changed from v1:

### stability

what 2.x keeps: the names in `multiinterval.__all__` and the methods and properties of those classes, the
`multiinterval.ieee1788` module, the `MULTIINTERVAL_BACKEND` variable and `backend.name()`, the text `str` prints and
`parse` reads, and the `repr`s that evaluate back. every other module's names (`kernel`, `applicator`, `ops`,
`functions`, `elementary`, `rounding`, ...) are internal and may change in any release. provisional, and free to gain
keyword arguments and fields (return types may widen) in a 2.x: the solver stack (`newton`, `solve`, `Root`,
`RootBox`, `Dual`, `derivative`, `gradient`, `jacobian`) and `allen_matrix()` / `allen_relations()`. raising the
python floor is a minor release. `elementary.EXACT_POWER_LIMIT` and `EXACT_RESULT_LIMIT` are constants, not settings, and
so is the work budget past which a value (a power, or a named function's) that cannot be rounded is given up on. a 2.x keeps the name `PrecisionLimitWarning`
and its guarantee (a directed result is a valid bound at most one ulp loose; a nearest result is within one ulp of the
value). it does not keep the budget's value or unit: which inputs warn, and which double they get, may change, and a 2.x
may return the tight double where 2.0.0 gave up.

### new

* **exact or correctly rounded**: `int` and `Fraction` ends stay exact; float results are correctly rounded by a
  pure-python evaluator, with no libm, so they are the same on every platform. `OutwardMultiInterval` encloses.
* **set algebra**: `| & ^ ~`, `difference()`, `issubset()`, `hull`, `interior`, `size`. v1 raised on `|` between two sets.
* **functions**: `exp`, `log(base)`, the trigonometric, hyperbolic and inverse functions, `sqrt`, `pow` and `pown`
  (`**`), `fma`, `minimum`, `maximum`, `mid`, `wid`, `mig`, and the step functions (`floor`, `ceil`, `round`, `trunc`),
  which return the set of values attained.
* **IEEE 1788**: `DecoratedInterval` and its decorations, the standard's constructors and signals, its reverse
  operations (`mul_rev`, `sqr_rev`, ...) and `cancel_minus`; the test suite runs every vendored 1788 vector; and the
  reductions `sum_`, `sum_abs`, `sum_sqr`, `dot`, always a float, also for int and Fraction operands.
* **solvers**: automatic differentiation and `solve`, built on the interval operations.
* **time sets**: `DateTimeInterval` and `TimeDeltaInterval` on the v2 class, with `pandas` `Timestamp` and
  `Timedelta` read exactly.
* **relations**: pointwise `< <= > >=` returning a `TruthSet`, Allen relations, `before after adjoins overlaps`.
* **`MultiInterval.parse(str)`**, and a `repr` that evaluates back to the same set.
* **more operators**: `%`, `divmod` and `round(ndigits)` on a set, and `cancel_plus` beside `cancel_minus`.
* **`multiinterval.ieee1788`**: 1788's own binary64 intervals and answers, a thin layer over the library (not a runtime
  mode of `MultiInterval`).
* **backends and numpy**: `pip install multiinterval[fast]` adds an optional gmpy2 backend (`MULTIINTERVAL_BACKEND`,
  `backend.name()`), which computes the same doubles faster (except a value the pure path gives up on with a `PrecisionLimitWarning`, which gmpy2 may give as the tight double, without the warning); numpy scalars, ufuncs and arrays work with sets, though
  numpy is never imported by the library.
* **warnings**: every lossy or surprising step warns with a subclass of `IntervalWarning` (`DomainClippedWarning`,
  `IndeterminateResultWarning`, `HullWarning`, `EmptySetPropagationWarning`, `PowerLimitWarning` and
  `PrecisionLimitWarning`).

### changed from v1

* **immutable and hashable**: `update`, `intersection_update`, `add`, `discard`, `pop`, `remove`, `clear` are gone;
  `Builder` builds incrementally. `==` is structural and does not coerce scalars.
* **construction**: `merge(...)` is `union(*)`, `intersection(*)`, `from_pieces`, `parse`. the k-overlap mode
  (`n_overlaps`) and mixed-input string parsing are gone.
* **names**: `cardinality` is `size` (a `Size(rays, length, points)`), `contiguous_intervals` is `pieces` (or
  iteration), `infimum` / `supremum` are `inf` / `sup` (`inf_closed`, `sup_closed`), `.interval` of a time set is
  `.seconds`, `overlapping` is `[p for p in A if p.overlaps(B)]`.
* **no distance rule**: `merge_adjacent(distance=)` is gone; `expand(d)` is pure.
* **a 0 bound is a bound**: `A[0:5]` no longer reads 0 as missing.
* **the empty set**: `empty in empty` is True, and `repr` works.
* **comparisons** are pointwise (`TruthSet`); `sort_key` is the old structural order.
* **`reciprocal`** splits at zero, with the direction taken from the sign of each piece; **`//`** is the floor of
  the exact quotient, enumerated.
* **`**`** with an integral exponent is 1788's pown, any other real or interval exponent its pow, and `b ** A`
  works; 3-argument `pow` is refused.
* **`<<` and `>>`** raise `TypeError`; multiply or divide by `2 ** n`.
* **time sets**: an empty set is falsy; `DateTimeInterval(None, t)` raises (write `DateTimeInterval(t)`); a slice step
  raises `TypeError`; `TimeDeltaInterval - datetime` and `infimum` / `supremum` of an empty set are dropped (`inf` /
  `sup` raise `ValueError`; `closed_hull` is the empty set).

### removed

* `INFINITY_IS_NOT_FINITE` and `CONSISTENCY_CHECK`; `apply_monotonic_unary_function` and
  `apply_monotonic_binary_function`; `random_multi_interval` (the tests use hypothesis strategies); the public `apply()`.
* the v1 code itself (`interval.py`, `multi_interval.py`, `time_interval.py` as they were): git history has it.

### since 2.0.0rc1

* a power of exact operands too close to a double to round, too long to build or irrational (`(2 + Fraction(1, 2 ** 2000000)) ** 600`)
  no longer runs for hours: past a work budget (a count of integer work, about 2**36 units or 17 s on one laptop, never a
  clock) `rounded_pow` gives up and returns the outward double (at most one ulp looser than the tight one, still a valid
  bound; to nearest, the even one of the two doubles around the value, which may not be the nearest) with a new
  `PrecisionLimitWarning`, not ignored by default. `PowerLimitWarning` keeps its meaning and stays ignored.
* one work meter for every place the evaluator refines an exact argument until it rounds (the named functions,
  `atan2`, the reverse trigonometric operations, the order of two ends of a piece): a value that needs more than the
  budget (`elementary._WORK_BUDGET`, a private 2**36 units, never a clock or a setting) is given up on with a
  `PrecisionLimitWarning`, as pow's is: a directed bound is the outward neighbouring double (at most one ulp loose,
  `+-inf` only where that is a valid bound at overflow), to nearest the even one of the two around the value, never
  `+-inf` for a finite value; two ends of a piece too close to order give the outer double, closed. before, `sin`, `log`,
  `atan`, `atan2` or a reverse operation of an exact argument within 2**-64000 of a rounding boundary ran 27 s to 74 s,
  and a compare of two such ends 33 s; now each gives up in about 0.3 s to 10 s on this laptop (2026-12-09). the
  message names `MULTIINTERVAL_BACKEND=gmpy2` as the remedy only for a function gmpy2 answers (gmpy2 then gives the tight double at a dyadic argument up to 2**20 bits; atan, acot and atan2 at any rational of that size).
* values near a zero, a pole or an extremum are found first, with no rounding loop: `sin`, `tan` and kin at
  |x| <= 2**-1077, the pole functions at 2**-1025, `cos`, `cosh`, `exp`, ... at 2**-60, logs within 2**-1080 of 1,
  `acos` within 2**-2160 of 1, and an `asin` or reverse-operation branch index `k` past 2**1026 or as large as 10**100000, and an `atan2` just off the positive x axis (`m` = 0, a tiny `q` = y/x), answer in under half a second (the asin at k = 10**100000 0.005 s, sin_rev over k up to 10**100000 0.46 s, that atan2 8e-5 s) where some took over a minute. for an exact trigonometric argument that sits near a multiple of pi/2, even
  millions of bits long, the residual `x - k pi/2` decides a zero, pole or extremum tightly, with no give-up (its cost
  is bounded by the input's length: a tan pole at 4.3e6 bits is tight in about 47 s where it raised `ArithmeticError`).
  elsewhere, results and flags are unchanged.
* faster exact arguments, same doubles and flags: pi by Chudnovsky binary splitting, integer floors for the
  period, Newton integer roots, a short bracket for the log of a number near 1 (`floor_over_pi(10**100000)` 8.1 s to
  0.37 s, `cbrt(10**10**6)` 31.8 s to 0.17 s, `cos` over `[-1/3, 1/3 + 2**-64000]` 59.5 s to 1 ms).
* a 1788 literal end whose magnitude is a power of ten too long to build (`10**k <= |end| < 10**(k + 1)` with
  `|k| > 1048576`, i.e. past `elementary.EXACT_RESULT_LIMIT` bits; `2**k` with `|k| > 2097152` for a hex end; the
  mantissa's zeros and point counted, so `[0x1<524288 zeros>p-2097153]` is still exactly `1/2`) is no longer built: that
  end is its tightest float enclosure, open, as `M(10) ** e` gives (`[1e100000000]` is `(MAX, inf)`), with a
  `PowerLimitWarning` (ignored by default). before, `[1e3000000]` took seconds and `[1e100000000]` did not end;
  `[1e1048577]` was exact and is now the enclosure. a zero mantissa is `0` at once, a `_com` the enclosure made
  unbounded is `_dac`, and an exponent of any length is read, leading zeros too (it no longer hits python's 4300-digit
  limit: `[1e000...05]` was refused and is `[100000]`). the order of two ends is still decided exactly (equal far ends
  of two kinds, `[0x<5**e>p<e>, 1e<e>]`, are a point, as before, and near ties are ordered by integers up to `5 ** |e|`
  of `EXACT_RESULT_LIMIT` bits plus the hex mantissa's length); only a decimal end against a hex one, one not built,
  within about 2**-8000 of each other and past that size, is refused with `UndefinedOperationError` (too close to
  order). a decimal mantissa, `p` or `q`,
  or the radius of the uncertain form, of more than 4300 digits is still refused (now documented); a hex mantissa of
  any length is still read.
* `Root` and `RootBox` are frozen dataclasses, not named tuples: `interval, unique = root` still unpacks, but indexing,
  `len()`, comparison with a tuple and `isinstance(root, tuple)` are gone.
* `Dual` pickles and copies, and has `==` and `hash` (equal value and derivative).
* `Cut`'s `repr` is `Cut(1, Side.BELOW)` and `TruthSet`'s is `TruthSet.BOTH`, both evaluating back (`print` and `str`
  of a `TruthSet` still give `BOTH`); a `TruthSet` pickles and copies.
* `MultiInterval.degenerate_points` is a `frozenset`.
* `multiinterval.__version__` is the installed package's version (its metadata, so `pyproject.toml`'s).
* `ieee1788`'s reductions follow 1788 12.12.12 where the library keeps one rule: `sum_abs` and `sum_square` of an
  infinity operand are `inf` before NaN, and an exact zero rounded down is `-0.0`.

the full v1 to v2 map, and the audit that every v1 capability is possible in v2 (558 rows, 2026-10-04), are in the
repository:
[`v2-implementation-plan.md`](https://github.com/averykhoo/multiinterval/blob/master/docs/archive/v2/v2-implementation-plan.md)
section 4 and
[`v1-parity-2026-10-04/`](https://github.com/averykhoo/multiinterval/tree/master/references/v1-parity-2026-10-04).
