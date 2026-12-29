# IV-69: the ruling on crossed ends (D-138)

FROZEN 2026-12-29 (session 2026-12-29d): the arbiter's notes, copied whole from `.scratch/2026-12-12b/fable-crossing.md`, which D-138 names. The probe scripts were not kept.

# fable-crossing (arbiter, D-137)

## progress
- read git diff, starting on iv69 notes, q20, D-29/D-78
- read iv69.md, q20.md (owner's Q20 analysis: crossing => both ends round to the SAME double d; C1 "point at d" drops an
  attained exact end; F hull rejected). Note: d is outside closure(outward) by construction (d < e, outward low end is e),
  so "nearest-double-in-result" and "nearest in closure(outward)" cannot both hold on a crossed function piece.
- probes: .scratch/2026-12-12b/fable/p1.py, p2.py (working tree and a `git archive HEAD` copy in fable/head), both exit 0.

## verdict: A for 2.1.1 (keep D-29 everywhere)

measured 2026-12-13 (p2.py), same operands `[-5e-324, 10^-400)` and `[-7/3]`:
| | working tree (C) | HEAD 2.1.0 |
|---|---|---|
| M `a - b` | `(7/3+10^-400, 2.3333333333333335]` | same |
| M `a.cancel_minus(b)` | `[7/3+10^-400]` | `(7/3+10^-400, 2.3333333333333335]` |
| O `a - b` | `(2.333333333333333, 2.3333333333333335)` | same |
| O `a.cancel_minus(b)` | `(2.333333333333333, 7/3+10^-400)` | same |
| M hypot([3/19, next(3/19)], 4/19) | `[5/19]` | `[0.2631578947368421, 5/19]` |
| M hypot([next(3/19)], 4/19) | `[0.2631578947368421]` | same |
| M `(-1, 0.5) % -10^400` first piece | `[-10^400]` | `(-inf, -10^400)` |
| M `[10^400] - [0, 0.5]` (applicator, crossed by overflow) | `[10^400, inf]` | same |

reasons
1. C makes one class answer the same question two ways: `a - b` and `a.cancel_minus(b)` on the same operands differ
   (row 1-2). that is the least defensible state.
2. the stop rule drops python's own answer: math.hypot(next(3/19), 4/19) = 0.2631578947368421 is not in `[5/19]`, and
   f({x}) = [d] is not within f([3/19, x]) = [5/19]: it breaks isotonicity toward the float end's point, which D-29
   keeps ([d] within [d, 5/19]). "nearest double of every image value is in the closure" is the nearest class's tested
   promise (tests/test_extreme_floats_functions.py::_nearest_holds); stop-at-exact fails it wherever it is applied.
3. the two oracles cannot both hold on a crossed function piece: d = round(v) < e and outward's low end is e, so any
   shape that holds d is outside closure(outward). one must give; the charter promises "to nearest as python's float",
   not "inside outward". the closure test's docstring premise ("one of the two doubles outward rounding brackets the
   exact end with") is false exactly at a crossed piece: outward's end there is the exact e, no bracketing double.
4. Hausdorff: stop is nearer (v-e against max(e-d, v-e)), both under one ulp; honest point for B. on overflow stop is
   finite and D-29 infinite, but the uncrossed mirror and `-` are `[10^400, inf]` either way, so that is the overflow
   rule's question, not the crossing's.
5. D (point at d) drops an attained exact end; hull to up(v) is a two-ulp piece: both weighed and rejected in q20.md
   (C1, F). no better D found.
6. patch discipline: A is 2.1.0's crossed shape unchanged; C/B change result sets in a patch release.

cost of A: revert three sites to the swap (ops.py::round_ends, modulo.py::_round_tagged, functions.py::hypot; drop
ops.py::crossed); keep the IV-69 fixes proper (`exact_values` in mod, the exact-point rule in round_ends). rewrite two
pins to the D-29 shape (test_a_nearest_end_crossing_an_exact_one_stops_there, test_a_hypot_end_crossing_...).
closure test needs an exemption, and it must be NARROW: "float end == round(exact end beside it)" alone would also
pass the IV-69 bug itself (`[-1/3, -0.3333333333333333]` has exactly that form). require also that the exact result's
piece is not a point (two distinct exact ends e != v with round(v) past e). sabotage: drop `exact_values`, see the
closure test go red on `-1/3 % (-inf, -2.0)`.

later (2.2.0 / owner): amend D-29 with the sentence that a crossed piece lies outside closure(outward) by
construction; put sqrt/cbrt/rootn/exp2/exp10 under the exempted closure oracle; ask separately whether an end past
the doubles should round to nearest ±inf (`(-inf, -10^400)`), which is where the shape is really ugly.
