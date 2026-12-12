# IV-7 owner questions (D-132): Q3, Q4, Q9, Q12, Q14, Q16

FROZEN 2026-12-12 (session 2026-12-12b): answers to the owner's D-132 questions on IV-7 entries 3, 4, 9, 12, 14, 16; timings were taken under load, counts are exact.

Reading agent, claude-opus-5-5, session 2026-12-12b. Read-only except this file. Probes run 2026-12-12 under load
(a prepush fuzz run holds the CPU); any timing below is under that load.

## Q3. fma, `%`, hypot, cancel_minus: are the results already exact?

Probes: `.scratch/2026-12-12b/iv7q/q3_probe2.py` (exit 0, 2026-12-12, multiinterval 2.0.0).

**Short answer.** With exact operands (int, Fraction) all four are already exact: `M(1/3, 2).fma(3, 1/7)` is
`[8/7, 43/7]`, `M(0, 5) % 3/7` is `[0, 3/7)`, `cancel_minus` gives exact ends. So the owner is right for the
exact case, and `%` is exact. The looseness is only in the MIXED case: as soon as ANY operand has a float end,
these four round EVERY end of the result, including an end that came purely from exact numbers. `+ - * /` and
the elementary functions do not: they decide end by end (D-29, "each end keeps its own number type"). So in a
mixed case these four can be one double-step (one ulp) wider at an end, and in the outward class that end also
turns open. Code: `multiinterval/ops.py::fma` (`if any(has_finite_float(x) for x in (a, b, c)): return
float_cuts(result, outward)`), `ops.py::cancel_minus` (same test on a, b), `functions.py::hypot`
(`float_operands=has_finite_float(a) or has_finite_float(b)`), `modulo.py::mod` (`rounded = has_finite_float(a)
or has_finite_float(b)`, then `round_piece` on every piece). `//` shares the rule (q19.md §2c lists it).

One probe each (outward class `O`; `M` is the to-nearest class):

| op | input | today | per-end typing would give |
|---|---|---|---|
| fma | `O(1.5, 2).fma(1, 1/3)` | `(1.8333333333333333, 2.3333333333333335)` | `(1.83.., 7/3]` = what `O(1.5, 2) * 1 + 1/3` gives today |
| `%` | `O(0, 5.5) % 3/7` | `[0.0, 0.4285714285714286)` | `[0, 3/7)` (the 3/7 is the exact divisor's) |
| `%` | `O(1/7, 0.25) % 3/7` | `(0.14285714285714285, 0.25]` | `[1/7, 0.25]` |
| hypot | `O(3/7, 1.5).hypot(4/7)` | `(0.7142857142857142, 1.605157503874588)` | `[5/7, 1.605...)`, cf. `O(3/7, 3/2).hypot(4/7)` = `[5/7, 1.605157503874588)` |
| cancel_minus | `O(1/3, 10.5).cancel_minus(O(0, 1))` | `(0.3333333333333333, 9.5]` | `[1/3, 9.5]`, cf. `O(1/3, 21/2)...` = `[1/3, 19/2]` |

How much looser: at most one double-step at each such end (the tightest double cover of the exact end), plus an
open flag in the outward class. Always still a valid enclosure; never wrong, only wider. The real cost is the
isotonicity one q19.md §2c measured: `% 3/7` broke "A inside B gives f(A) inside f(B)" on 59% of random mixed
pairs (1178/2000), `+` and `*` on 0%.

**fma specifically.**
* What it computes: `x*y + z` exactly (rationals, each float read as the exact number it is), then ONE rounding,
  only if an operand is a float (`ops.py::fma` docstring and body). With exact operands it is identical to
  `A * B + C` (probe: both `[8/7, 43/7]`).
* Tighter than multiply-then-add? With ALL-float operands, yes: one rounding instead of two.
  `O(0.1).fma(10.0, -1.0)` is `[5.551115123125783e-17]` (the exact answer, a single point), while
  `O(0.1) * 10.0 + -1.0` is `(0.0, 2.220446049250313e-16)`; to nearest `M(0.1) * 10.0 + -1.0` is `[0.0]`, the wrong
  number, and `M(0.1).fma(10.0, -1.0)` the right one. With MIXED operands (some ends exact), NO: it is looser than
  `*` then `+` at the exact end (first table row). So the owner's expectation "at least as exact as multiply" holds
  for all-float and fails for mixed; per-end typing would make it hold in both.
* Faster? No. It is not a hardware fma: it is pure-python exact arithmetic then one rounding. Timings (UNDER
  LOAD, a fuzz run holding the CPU, 2026-12-12; 2000 calls each, noisy): M exact fma 435 us vs mul+add 385 us; M
  float 798 vs 720; O exact 798 vs 853; O float 1148 vs 2829. Same order of magnitude; no acceleration to keep or
  lose.
* Required by 1788? Yes. IEEE 1788-2015 lists `fma` among the required forward elementary functions (Table 9.1,
  "Required forward elementary functions", row `fma(x, y, z)`: `references/ieee-standard-for-interval-arithmetic.pdf`,
  extracted text `.scratch/2026-12-12b/iv7q/std1788.txt` lines 2623 and 2635). The repo's layer
  exports it (`multiinterval/ieee1788.py::fma`, line 444, and in the name map at line 773), and the vendored
  ITF1788 suite has 569 fma lines in `tests/itf1788/libieeep1788_elem.itl`, which the layer's pass runs. Dropping
  `fma` would remove a required 1788 op and those vectors. **Do not drop fma.**

**Recommendation: TASK (tighten), one task for all four (and `//`, same rule).** Title: "fma, %, //, hypot,
cancel_minus: type each end by its own operands (per corner, as + - * / do)". Not DROP-fma: fma is 1788-required,
already the tighter op on all-float input, and costs nothing to keep. Cost of the task, from the triage: M, medium
risk (outward rounding in the subtlest code), needs a fuzz x10 rerun (~26 min) and the q19 isotonicity probe as
its acceptance check (`%` 59% -> about 0%). If the owner values exactness over effort, this is the one entry-3 op
set worth doing; if not, DROP stays honest (nothing is ever wrong, only up to one ulp wide).

## Q4. Why does `A + 0.0` round? (entry 4, MultiInterval.rounded(), owner: drop but document)

Probe `.scratch/2026-12-12b/iv7q/q4_probe.py` (exit 0, 2026-12-12), `A = M(F(1,3), F(2,3))`:
`A + 0` = `[1/3, 2/3]`; `A + 0.0` = `[0.3333333333333333, 0.6666666666666666]`; `A * 1.0` the same;
`M(1, 2) + 0.0` = `[1.0, 2.0]`; outward `O(1/3, 2/3) + 0.0` = `(0.3333333333333333, 0.6666666666666667)`, the
same as `O(1/3, 2/3).rounded()`. `'rounded' in MultiInterval.__dict__` is False.

**What it does.** It IS the "just coerce to float" the owner expects; coercing 1/3 to float cannot avoid
rounding, because 1/3 is not a double. The sum itself is exact (1/3 + 0 = 1/3); the 0.0 makes the result's
type float, and a float end must be a double, so 1/3 becomes the double nearest 1/3. With ints, `M(1, 2) + 0.0`
is the pure coercion `[1.0, 2.0]`, nothing moves. This is python's own rule: `Fraction(1, 3) + 0.0` is the
python float `0.3333333333333333`, and the library's to-nearest `+` is literally python's `+` on the two ends
(`multiinterval/ops.py::_add` -> `_finite(operator.add, x, y)`); the outward class does the same sum exactly and
rounds down/up (`ops.py::outward`, its `rounded` hook, `round_rational(exact(*args), direction)`).

**Why, and is it intended.** Yes, decided and documented:
* D-31 (owner, 2026-10-08, BUILT), `docs/decisions/D-31-a-result-s-number-type-says-where-its-value.md`:
  "types come only from the operands. `int` and `Fraction` mean exact, never rounded; `float` means on the double
  grid ... a float operand makes a float"; and "`0.0` has no rounding error; the type records the grid, so
  `0.0 + 1/3` rounds where `0 + 1/3` does not". It also names this exact use: "a user who wants floats gives one
  float operand (`M(1.0) / 3`)".
* D-29 (owner, 2026-10-03): the type is decided per end (a float corner makes that end float), so
  `O(1.0, 2) + 1/3` keeps its exact end `7/3]`.
* README "what it does", values bullet (README.md line ~110): "each end keeps its own type: a value computed
  from a float is a float". The README does NOT yet say "to get floats back, add 0.0", although D-31 asked for it
  ("the README should say so where `/` is introduced"): grep of README.md for "want floats", "one float",
  "back to float" finds nothing (2026-12-12). So the owner's "drop but document" closes a D-31 promise that was
  never written.

**Where the note goes.** README.md, right after the quick-start line `>>> print(MI(1) / MI(3))  # int and
Fraction stay exact` (README.md line 18 area, where `/` is introduced, as D-31 asked), or as one more sentence at
the end of the "values" bullet in "## what it does". Optionally the same two lines in the `MultiInterval` class
docstring. Draft (README prose):

> Exact in, exact out: `MI(1) / 3` is `[1/3]`. To work in floats instead, give one float operand
> (`MI(1.0) / 3` is `[0.3333333333333333]`); to turn an exact result into floats afterwards, add `0.0`
> (`MI(Fraction(1, 3), Fraction(2, 3)) + 0.0` is `[0.3333333333333333, 0.6666666666666666]`): the sum is exact,
> and a float operand makes each end the nearest double, as python's `Fraction(1, 3) + 0.0` does. In
> `OutwardMultiInterval`, `A.rounded()` does the same outward, so the result still encloses the exact set.
> Long exact iterations grow their denominators; for heavy numerical work start from floats.

Recommendation: DROP the method (owner agreed), TASK-sized doc edit (S: the paragraph + a doctest of the `+ 0.0`
line), which could ride on any README-touching task.

## Q9. Q20's optional pin: would a combined test add coverage?

Background, plain: in the to-nearest class a piece can come out "crossed": its float end rounds onto a double that
lies a hair past its exact end. Two places produce such a piece: plain arithmetic (the applicator, e.g. `*`) and
the functions (`functions.py::_settled`, e.g. `rootn`). Q20 settled the rule both follow (D-29: the piece between
the two values, each end keeping its own open/closed flag). q20.md §6 suggested "optional, cheap: a pin that the
applicator's `*` sliver and `_settled`'s agree ... so the two producers cannot drift apart again".

Probe `.scratch/2026-12-12b/iv7q/q9_probe.py` (exit 0, 2026-12-12):
`M(1 - 1/10**30, 1.0) * 1/3` = `[0.3333333333333333, 3333.../1000...]`; with the start open, `[0.333.., 3333.../1000...)`;
`M((1/10**30, 1.0000000000000003e-30]).rootn(5)` = `[1e-06, 1/1000000)`; closed start: `[1e-06, 1/1000000]`.
Both follow the rule today.

**What each existing test checks:**
* rootn side: `tests/test_functions.py::test_rootn_ends_crossed_by_rounding` pins the exact text, flags included
  (`'[1e-06, 1/1000000)'`). Strong.
* applicator side: only `tests/test_extreme_floats.py::test_nearest_class_rounds_the_exact_result_to_nearest`
  with its "ends cross (fuzz x10)" `@example`. It checks that each hull end lies between the exact end and its
  nearest double (`min(end, near) <= got <= max(end, near)`) and that sampled values land in the result read
  with every end CLOSED. It deliberately checks no flag ("a rounded end's flag is conservative, not a promise").
  No test anywhere pins the applicator's crossed piece verbatim (grep of tests/ for the `1 - 10**-30` * 1/3 case:
  only `tests/test_outward.py` line 454, the outward class, and a comment in `tests/test_steps.py`).

**Failures the combined test would catch that neither pin does:**
1. The applicator changing its crossed-piece shape: closing the exact end that should stay open, or collapsing
   the piece to the single double (Q20's option C). Both pass the applicator's test (the values stay in the
   allowed band, flags unchecked) and the rootn pin does not look at `*`.
2. One producer's rule changed on purpose with its own pin updated, the other left alone (the drift q20.md
   names). Today each side would stay green; only a side-by-side test turns red.
So there is real, if small, coverage: the applicator's flags on a crossed piece are untested today.

**Recommendation: TASK (S, test only, ~15 min; fits into any test-touching task).**
Test, 3 lines: parametrize over open/closed exact end; build the crossed piece once through `*`
(`M(1 - 1/10**30, 1.0) * 1/3`) and once through `rootn` (`M(1/10**30, 1.0000000000000003e-30).rootn(5)`); assert
each result's float end is the closed nearest double, its exact end is the exact value with the operand's flag,
and the two results have the same shape (float end closed, exact end flag = operand flag). Sabotage check: flip
the flag in `applicator.py::evaluate_box`'s crossed case and see it fail.

## Q12. Backend non-dyadic part: a real workload, measured

**What gets declined today** (`multiinterval/_gmpy2.py`): the backend answers "which double" with one MPFR call
only when that call is exactly one correct rounding. It returns None ("declined", the pure-python path then runs)
for:
* a non-dyadic exact input, e.g. `Fraction(1, 3)` (`_gmpy2.py::_operand`: `if d & (d - 1): return None`). Every
  float and int is dyadic, so this hits ONLY the exact class with Fraction inputs. (atan/acot are answered for any
  rational, via atan2 of two ints.)
* log to a base, acoth (`_native`: "log to a base, acoth: quotients"), not in `NATIVE`.
* rootn with n <= 0 or n >= 2**31 (`_native`, "n < 0 is a reciprocal: two roundings").
* the periodic reverse ops' branch ends `k*pi + f(v)` with k != 0 (`_gmpy2.py::rounded_inverse_trig`, "None for
  k != 0"), i.e. `sin_rev`, `cos_rev`, `tan_rev` (and atan2's angles) over a range wider than one period.
* operands past 2**20 bits (`BOUND`).

**The fallback** is the pure path: `elementary.py::_ziv` (Ziv's loop: enclose the value in exact Fractions at
growing precision until both bounds round to one double), via `elementary.py::rounded` /
`::rounded_inverse_trig` (`extra = abs(k).bit_length() + 4` bits for the k*pi term).

**Measured** (`.scratch/2026-12-12b/iv7q/q12_probe.py`, exit 0; counts every backend call and its outcome, and
times each top-level rounding as declined or not; `MULTIINTERVAL_BACKEND=gmpy2`, gmpy2 2.3.1; 2026-12-12 UNDER
LOAD, a fuzz run on the CPU, so the times are rough, the counts exact):

| workload | declined / all roundings | time in declined roundings / run |
|---|---|---|
| W1 `newton(x - cos x, [0, 2])` | 0 / 44 | 0 / 0.021 s |
| W2 `newton(exp x - 3, [0, 2])` | 0 / 28 | 0 / 0.020 s |
| W3 `solve` 2 vars (circle and y = sin x) | 0 / 232 | 0 / 0.535 s |
| W4 `sin_rev(O(0.5, 0.6), O(0, 100))` | 68 / 70 | 0.007 / 0.010 s (about 70%) |
| W5 exact class: sin, exp, log of `[1/(3+i), 2/(3+i)]`, 20 sets | 102 / 120 | 0.014 / 0.027 s (about 50%) |
| W6 `log(x, 10)` and `acoth` on float sets, 20 each | 79 / 79 | 0.017 / 0.024 s (about 70%) |

Conclusion: **the solvers never hit the declined path** (they evaluate at float midpoints, `solver.py::_point_in`
returns a float when it can, and floats are dyadic). Only user code that calls the periodic reverse ops over many
periods, log to a base / acoth, or the exact class on Fraction inputs hits it, and there it is most of the
rounding time.

How much a fix could save: an extra probe (`.scratch/2026-12-12b/iv7q/q12_ratio.py`, exit 0, UNDER LOAD) ran
sin/exp/log on 40 dyadic sets under each backend: pure 219 us vs MPFR 160 us per rounded end, whole method call
included. So MPFR saves roughly a quarter of an elementary call where it applies; an MPFR path for the declined
points would give at most about that on W4-W6-like workloads, and nothing on any solver run. (Timings noisy
under load; the order of magnitude holds.)

**Recommendation: SOMEDAY**, with this measurement recorded as the reason: the one real workload the library
ships (the solvers) never reaches the declined path (0 of 304 roundings over W1-W3), and where it is reached the
best case is about a 1.3x gain on those calls, against the risk backend.md C2 named ("a wrong bracket is a wrong
double silently"). Reopen trigger, the owner's own: a user workload (constraint propagation with sin_rev/cos_rev
over wide ranges, or exact-class Fraction pipelines) whose profile shows `elementary._ziv` under a declined
backend call on its critical path. If the owner prefers a board TASK anyway, the plan is: (1) the counter of
q12_probe.py as a tool (`tools/`), (2) run it on the itf1788 layer pass and on a sin_rev-heavy contractor loop,
(3) build only if declined time > 20% of a run that someone actually runs.

## Q14. Vector-mode autodiff: scope for a task

**Where it lives.** `multiinterval/autodiff.py::Dual`: forward mode, a value and ONE derivative (each a set).
`autodiff.py::_passes` makes a gradient/Jacobian as n passes of F, pass j seeding x_j as the variable
(`Dual.variable`) and the rest as constants (derivative `[0]`); `::gradient`, `::jacobian` are the public
wrappers. The solver has its own copy of the loop: `multiinterval/solver.py::_jacobian` ("by n decorated passes"),
called by `solver.py::solve` once per box it tries to step (Krawczyk / Gauss-Seidel). One-variable
`solver.py::newton` uses one pass (`::_evaluate`): vector mode gains nothing there.

**What a pass costs and what vector mode would save.** Each pass recomputes the whole value of F (every op, every
`sin`/`exp` of the box) plus one derivative. Vector mode would carry n derivatives in one pass: value computed
once, each elementary function's factor (`cos x` for `sin x`) computed once, then n cheap multiplications. What
it cannot save: the per-variable derivative arithmetic itself (the product rule's `u*dv + v*du` is n times either
way), and that is about half of a pass here.

Measured (`.scratch/2026-12-12b/iv7q/q14_probe.py`, exit 0, 2026-12-12 UNDER LOAD, times rough, ratios
indicative):

| problem | solve | time in `_jacobian` | value eval / one pass | n passes vs vector estimate |
|---|---|---|---|---|
| n=2 circle and y = sin x | 0.74 s | 35% | 1.4 / 3.4 ms | 6.9 vs 5.4 ms (x1.26) |
| n=3 sphere, x = y, z = exp(-x) - 0.5 | 3.76 s | 32% | 6.0 / 12.4 ms | 37.1 vs 25.1 ms (x1.48) |
| n=4 sum of squares, chain, cos | 10.6 s | 40% | 5.2 / 10.6 ms | 42.2 vs 26.7 ms (x1.58) |

The estimate is `value + n * (pass - value)` against `n * pass`; it slightly undercounts the gain for
elementary-heavy F (the elementary factor is inside "pass - value"). So: the Jacobian gets about 1.3x (n=2) to
1.6x (n=4) faster, tending to about 2x for large n (the derivative arithmetic is roughly half a pass); the
whole solve about 1.1x to 1.2x at n = 2-4, since the Jacobian is a third of it. **Not a large win at the sizes
the solver is tested on (IV-15 is about n = 3)**; it grows with n and with how much of F is elementary functions.
A cheaper sibling worth checking in the same task: `solver.py::_values` evaluates F on the box again although
pass 0 of `_jacobian` already computed F on the box's closed hull.

**Proposed task.** Title: "Vector-mode autodiff: measure, then one Jacobian pass instead of n (if worth it)".
Brief:
1. Measure first: profile `solve` at n = 2, 3, 4, 6, 8 on the gate's solver problems plus one elementary-heavy
   one; record the share in `solver._jacobian` and per-pass value vs derivative time (q14_probe.py is the start).
2. Go/no-go: build only if the projected whole-solve gain is >= 1.5x at some n the tests or a user use; else
   record the numbers and close.
3. If go: a tangent tuple in `Dual` (or a `VectorDual` beside it, leaving `Dual`'s public API alone), every chain
   rule taking the elementary factor once; `_passes` and `solver._jacobian` become one pass; decorations must still
   prove C1 per partial.
4. Acceptance: Jacobians equal (set-identical) to the n-pass ones on the autodiff and solver tests; fuzz x10;
   the measured speedup recorded with its date.
Size M, risk medium (every chain rule touched), as the triage said.

## Q16. 1788 text and interchange conversions: would they unlock other people's tests?

**Short answer: no.** No public suite we know of has portable test data for these conversions, and nothing we
vendor is skipped for want of them.

Evidence:
* The vendored ITF1788 suite (`tests/itf1788/`, every `.itl` file of oheim/ITF1788 at `b6ee1e2` plus cuinterval's
  `custom.itl`; `tests/itf1788/README.md`) has NO vector for `intervalToText`, `intervalToExact`,
  `exactToInterval` or the interchange encodings (grep of `*.itl`, 2026-12-12). Its only text op is the input
  side, `b-textToInterval` 91 and `d-textToInterval` 91 lines (in `ieee1788-constructors.itl` and others), and those
  already run (`multiinterval/ieee1788.py::text_to_interval`).
* Nothing is skipped: `tests/itf1788/test_itf1788.py::test_nothing_is_skipped` asserts no statement of any file is
  skipped, and `tests/itf1788/test_ieee1788.py` lists its exclusions as 94 keys in three categories, none about
  text output or encodings: "no NaI: invalid input raises" 76, "tighter than the vector" 11, "exact parsing
  decides validity" 7 (`test_ieee1788.py` line ~226).
* The repo's survey of every public source, `references/test-vector-sources.md` (verified 2026-09-29), finds text
  I/O tests in one place only: libieeep1788 (C++, last commit 2015), whose io tests were never converted into
  ITF1788: `test_mpfr_bin_ieee754_flavor_io.cpp` 586 `BOOST_CHECK*`, `io/test_io_manip.cpp` 41, integration io 28
  (§2d: "relevant only if/when we implement 1788 text I/O ... C++ Boost syntax -> hand/regex conversion, moderate
  effort. MAYBE"). They test libieeep1788's own output format and stream manipulators. Octave's interval package,
  IntervalArithmetic.jl, inari, MPFI: no text-output or interchange vectors (§2a-2e).
* Why so little: the standard leaves most of the text OUTPUT format to the implementation (1788-2015 §13.3,
  `intervalToText`: layout and precision are the implementation's choice, "should"), so outputs differ between
  libraries and cannot be shared as vectors. The exact form is tested by a round trip, not by data: §13.4 "For any
  T-datum x, the value s = T-intervalToExact(x) is a string, such that y = T-exactToInterval(s) is defined and
  equals x". The interchange encoding (§14.4) is a fixed bit layout (two IEEE doubles plus a decoration octet),
  checkable against the standard's own worked example and by round trip.

One fact for the record (checked here, the triage's open call 3): 1788-2015 does make these REQUIRED for a
conforming implementation: §13.4 "For any supported bare interval type T, an implementation shall provide
operations intervalToExact and exactToInterval"; §14.4 "A 754-conforming implementation shall provide an
interchange encoding for each supported IEEE 754 interval type" (source: `references/ieee-standard-for-interval-
arithmetic.pdf`, text extracted to `.scratch/2026-12-12b/iv7q/std1788.txt`, lines 5468 and 5808). The layer's
docstring already lists them as "not here" (`multiinterval/ieee1788.py` line 52), and the layer is presented as
"1788's answers", not as a conforming implementation, so this is a documented gap, not a broken claim.

**Recommendation: DROP** (the owner's "if not then nvm"): no external data is unlocked. Reopen only if the
library ever wants to claim 1788 conformance; then the work is the three conversions plus round-trip tests and
the §14.4 example, about M size, and libieeep1788's io checks would be a hand-translation reference at most.

## Summary

| Q | answer in one line | recommendation |
|---|---|---|
| Q3 | Exact inputs: all four are already exact (`%` included). Any float input: every end gets rounded, including ends that came only from exact numbers, so up to 1 ulp wider and open (`O(1.5,2).fma(1,1/3)` = `(1.833.., 2.3333333333333335)` while `*` then `+` gives `(1.833.., 7/3]`). fma is one exact rounding, so on all-float input it beats `*` then `+` (`[5.55e-17]` against `(0.0, 2.2e-16)`). It is no faster (pure python, about the same time). 1788 requires it (Table 9.1, 569 ITF1788 lines) | TASK: type all four, and `//`, per corner. Do NOT drop fma |
| Q4 | `A + 0.0` IS the int-to-float coercion: the sum is exact, the float operand makes each end a float, and 1/3 as a float has to be the nearest double, as python's `Fraction(1,3) + 0.0` is. Intended, by D-31 and D-29. D-31's promised README note was never written | DROP the method; write the doc note (draft in file) |
| Q9 | Yes, a small real gain: nothing checks the applicator's crossed piece flags (its fuzz test checks values only), and only a side-by-side test catches one producer drifting from the other | TASK (S, test only) |
| Q12 | Declined: Fraction (non-dyadic) inputs, log to a base, acoth, rootn n<=0, `k*pi` reverse-trig branches. Measured: solvers 0 of 304 roundings declined; sin_rev, log base 10, exact-Fraction workloads spend 50-70% of their time there; MPFR would save about a quarter of those calls | SOMEDAY (reopen on a profiled user workload) |
| Q14 | Forward mode, n passes (`autodiff.py::_passes`, `solver.py::_jacobian`). Jacobian is 32-40% of a solve; vector mode makes it about 1.3-1.6x faster at n=2-4 (tending to 2x), the whole solve about 1.1-1.2x | TASK: "Vector-mode autodiff: measure, then one Jacobian pass instead of n (if worth it)", measurement first with a go/no-go at 1.5x |
| Q16 | No: ITF1788 has no text-output, exact-text or interchange vectors, and nothing is skipped for want of them. Only libieeep1788's C++ io checks exist, and they test its own format. 1788 does require these conversions (§13.4, §14.4). The gap is already documented | DROP |

DONE
