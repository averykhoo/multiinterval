---
type: Task
id: IV-69
title: '2.1.1: % and divmod of an exact point by a divisor with an infinite end split the point (IV-62 regression)'
brief: found by the 2.1.0 install trial; fix ships as 2.1.1; nearest must lie in closure(outward)
pri: NOW
state: closed
deps: []
source: session 2026-12-12b
created: 2026-12-13
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

2.1.0 install trial (2026-12-13): tests/test_outward.py::test_nearest_lies_in_the_closure_of_outward[divmod] fails. Repro (first-hand, repo and installed package): MultiInterval(Fraction(-1,3)) % MultiInterval(-inf, -2.0) gives [-1/3, -0.3333333333333333] (not a point; the exact remainder is the point -1/3, since x % m = x for m <= -2), OutwardMultiInterval gives (-0.33333333333333337, -1/3]. Before IV-62 (d28271a) nearest gave the point [-0.3333333333333333] and outward (-0.33333333333333337, -0.3333333333333333). With the exact divisor (-inf, -2) both classes give [-1/3]. A finite float divisor (-5.0, -2.0) is unaffected. Suspect D-134 call 3 (the limit at an infinite divisor is a float iff the dividend has a finite float end) or the probe pairing ends by corner in modulo.py::mod/_round_tagged: the same value -1/3 is reached by the -inf corner and the -2.0 corner and gets two types. Evidence: .scratch/2026-12-12b/trial-2.1.0.md, trial-2.1.0-divmod-repro.py.

## Traps
- the gate and CI fuzz did not find this in ~8 runs; the property needs an infinite divisor end with an exact point dividend

## Read first
- multiinterval/modulo.py::mod, _round_tagged, _typed_floor; tests/test_outward.py::test_nearest_lies_in_the_closure_of_outward

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): builder (uncommitted): cause = one value, two types: the -inf corner gives an untagged -1/3, the -2.0 corner a tagged one (x - y*0), rounded alone. Fix in modulo.mod (D31 across boxes), plus siblings: nearest crossing an exact end now stops there (ops.crossed; was a swap, put nearest outside closure(outward)), round_ends keeps an exact point exact. Hypot sibling in functions._settled left for the coordinator. Report .scratch/2026-12-12b/iv69.md
- 2026-12-12b (claude-code/claude-opus-5-5): hypot builder (uncommitted): functions.hypot stops a nearest end crossing the exact end beside it there (as ops.crossed); hypot added to test_outward (closure, tightly); pin test_a_hypot_end_crossing_an_exact_one_stops_there. rootn/sqrt/cbrt/exp2/exp10 cross the same way via functions._settled but that swap is owner-decided D-29 (Q20), left; it conflicts with ops.crossed's point rule: owner call. Report .scratch/2026-12-12b/iv69-hypot.md
- 2026-12-12b (claude-code/claude-opus-5-5): option A builder (uncommitted): crossing reverted to D-29's swap at ops.round_ends, modulo._round_tagged, functions.hypot; ops.crossed deleted; exact_values and the round_ends exact-point rule kept; PROVISIONAL: the same exact-point rule in functions.hypot (2.1.0 split hypot(10**-400, {0, [4.2e-257, 7.0]})). test_outward closure test exempts D-29 crossed pieces narrowly (crossed_pieces: never a point). Report .scratch/2026-12-12b/iv69-A.md
- 2026-12-12b (claude-code/claude-opus-5-5): owner 2026-12-13: "We've built enough for the week, hold off on new things and just finish up the current task since I assume it's alr well underway"; then, after the fix was committed (8b35b01) and the 2.1.1 bump was waiting on fuzz x10: "Okay sounds good let's stop here". Paused: 2.1.1 bump, push, tag, publish and install trial are owed (publish go is D-137).
- 2026-12-22a (claude-code/claude-opus-5-6): 1ae0775: IV-69: 2.1.1: version bump
- 2026-12-22a (claude-code/claude-opus-5-6): closed: 2.1.1 published (v2.1.1 at de52378, ci/fuzz/publish green, on PyPI); installed trial: the IV-69 repro gives the exact point; 36159 passed, 4 failed, all four IV-70 (an interpreter bug on 3.12.0-3.12.4), docs/evidence/IV-69-trial-2.1.1-2026-12-22.md
  residual risk: none
