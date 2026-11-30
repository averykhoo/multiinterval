# Criteria

LIVING. The definition of correct (FRAMEWORK §3.3). One row per criterion; ids are `AC-n`, never reused
or renumbered. `status` is `planned`, `tested` or `retired`: a criterion moves to `tested` only
when a test claims it and that test has been seen to fail with the behaviour broken.

**How a test claims a criterion.** In a pytest repo, mark the test
`@pytest.mark.criterion("AC-n")` and register the marker in the pytest config
(`markers = ["criterion(id): the AC-n criterion in docs/criteria.md that this test claims"]`).
Elsewhere, put `criterion: AC-n` in a comment on the line above the test. Either way, the trace
check by hand is: every `tested` row has at least one claiming test, and every claimed id has a
row here.

| Id | Criterion | Story | Status | Claimed by |
|---|---|---|---|---|
| AC-1 | A result is the set of values attained: for sampled x in A and y in B, op(x, y) lies in op(A, B), and each closed end of op(A, B) is attained by some pair; exactly so on exact operands, in both classes. | D-40 | planned |  |
| AC-2 | `OutwardMultiInterval` encloses the exact result: the exact value of every sampled point (for the elementary functions, the ball python-flint proves) lies within the result. | D-14, D-40 | planned |  |
| AC-3 | int and Fraction ends are never rounded, in either class, short of the power limit (AC-9): `/` of exact operands is an int when integral, else a Fraction, never a float; `Fraction ** interval` stays exact on python 3.12 and later. | D-29, D-31, D-25, D-73 | planned |  |
| AC-4 | What is known exactly is an exact end, from float operands too: the constants a function reaches and the integers a step function lists (`abs(MI(-1.0, 1.0))` is `[0, 1.0]`, `MI(-1.0, 1.0).cos()` is `[0.5403023058681398, 1]`); and only with no ulp contamination: `sin(OMI(0.0, h))`, h the double below pi/2, stays the float `[0.0, 1.0)`. The operand end 0.0 of `x ** 2` and cosh is IV-1, not built. | D-32, D-35 | planned |  |
| AC-5 | In `OutwardMultiInterval` an end that rounding moved is open: `OMI(0.1) + 0.2` is `(0.3, 0.30000000000000004)`. | D-27 | planned |  |
| AC-6 | Every vendored ITF1788 vector passes, or fails with a reason under one of the categories of `tests/itf1788/test_itf1788.py::REASONS`; a new category is an owner decision. | D-27, D-40 | planned |  |
| AC-7 | The elementary functions, pown included, are correctly rounded with no libm: every input of the pinned CORE-MATH files, in three directions, agrees with MPFR (0 mismatches at `7dd2c0d`, 2026-10-08; the gate runs a sample). The same doubles on every platform is by design; it is tested only where the suite runs, Windows x86-64 locally and Linux on CI; more OSes, Python versions and ARM are IV-26. | D-14, D-28, D-88 | planned |  |
| AC-8 | With the gmpy2 backend, every value is bit-identical to the pure path wherever the backend answers, and it declines elsewhere; the whole suite passes on the forced gmpy2 backend. | D-72, D-24 | planned |  |
| AC-9 | Past the exact-result limit of about 2**22 bits, pown, pow, exp2 and exp10 of exact operands give the tightest open float enclosure in the outward class, with a `PowerLimitWarning` (ignored by default). | D-28 | planned |  |
| AC-10 | In the text syntax (`parse`) each number is something python reads, and items are split by a comma, semicolon, vertical bar or ∪, never by white space alone: `[0.1.2]`, `[1 2]` and `- 5` are refused. | D-86 | planned |  |
| AC-11 | `newton` and `solve` return roots that together hold every zero of f in X; `unique` only when exactly one zero is proved; a function not proved C¹ is bisected, never stepped, so it loses no zero (`tests/test_solver.py::test_not_c1_would_lose_a_zero`). | D-67, D-68 | planned |  |
| AC-12 | Comparisons never guess: `< <= > >=` return a `TruthSet`, `bool()` of `BOTH` raises, and `==` is structural set equality. | D-40 | planned |  |
| AC-13 | `1/[0]`, `[0] * [inf]` and `[inf] - [inf]` are empty with an `IndeterminateResultWarning`, and an empty operand gives an empty result with an `EmptySetPropagationWarning`. | D-7, D-40 | planned |  |
| AC-14 | `-inf` and `inf` are ordinary points: `[1, inf]` and `[1, inf)` are different sets, `[inf]` is a legal point, and an infinite end is closed iff it is attained. | D-40 | planned |  |
| AC-15 | In `OutwardMultiInterval`, `A ⊆ B` gives `f(A) ⊆ f(B)` when both lie on one grid; across grids, `f(A)` lies within `f(B).rounded()`. | D-29 | planned |  |

Filled 2026-11-30 (IV-25) from Fable's review, taken by the owner in D-88. No story exists yet, so the
Story column names the decisions each row comes from. Every row is `planned`: the `criterion` marker is
not registered in `pyproject.toml` yet and no test claims a row. The criterion wording is the agent's,
from the cited records, not the owner's words.

Notes on the rows:

- AC-7: CI runs one OS (`.github/workflows/ci.yml`, Linux, python 3.12 to 3.14); the owner is
  "reasonably certain math works the same in python  across systems" (D-88), and wider CI is IV-26.
- AC-9 claims the outward class only: D-28 says the nearest class gives the value rounded to nearest
  past the limit, but the README ("power") and the build give the open enclosure in both classes
  (probed 2026-11-30); which one is meant is open.
- Dropped from the draft, on Fable's review: linear-time parsing and constant-time attainment (regression
  pins, not the definition of correct; no time budget while IV-5 is open) and the fuzz profile's
  database (it pins the test harness, D-76, not the library).
