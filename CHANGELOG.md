# changelog

## 2.0.0 (unreleased; release candidate 2.0.0rc1)

v2 is a rewrite of the v1 `Interval` / `MultipleInterval` code around one class, `MultiInterval`: a finite union of
disjoint intervals over the affine extended reals, each piece open or closed at either end. the package is now
`multiinterval`. it has no runtime dependencies (`gmpy2` is an optional speed-up, `numpy` and `pandas` are
optional readers); it needs python 3.12 or later. every operation returns exactly the set of values attained.
what the README calls "what it does" is the full list; what changed from v1:

### new

* **exact or correctly rounded**: `int` and `Fraction` ends stay exact; float results are correctly rounded by a
  pure-python evaluator, with no libm, so they are the same on every platform. `OutwardMultiInterval` encloses.
* **set algebra**: `| & ^ ~`, `difference()`, `issubset()`, `hull`, `interior`, `size`. v1 raised on `|` between two sets.
* **functions**: `exp`, `log(base)`, the trigonometric, hyperbolic and inverse functions, `sqrt`, `pow` and `pown`
  (`**`), `fma`, `minimum`, `maximum`, `mid`, `wid`, `mig`, and the step functions (`floor`, `ceil`, `round`, `trunc`),
  which return the set of values attained.
* **IEEE 1788**: `DecoratedInterval` and its decorations, the standard's constructors and signals, its reverse
  operations (`mul_rev`, `sqr_rev`, ...) and `cancel_minus`; the test suite runs every vendored 1788 vector.
* **solvers**: automatic differentiation and `solve`, built on the interval operations.
* **time sets**: `DateTimeInterval` and `TimeDeltaInterval` on the v2 class, with `pandas` `Timestamp` and
  `Timedelta` read exactly.
* **relations**: pointwise `< <= > >=` returning a `TruthSet`, Allen relations, `before after adjoins overlaps`.
* **`MultiInterval.parse(str)`**, and a `repr` that evaluates back to the same set.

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

the full v1 to v2 map, and the audit that every v1 capability is possible in v2 (558 rows, 2026-10-04), are in
`docs/archive/v2/v2-implementation-plan.md` section 4 and `references/v1-parity-2026-10-04/`.
