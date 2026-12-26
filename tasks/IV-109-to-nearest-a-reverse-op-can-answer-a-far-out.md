---
type: Task
id: IV-109
title: To nearest, a reverse op can answer a far-out point of x that is no solution
brief: 'yes, D-176: x first, then round; build after IV-106'
pri: NEXT
state: closed
deps: []
source: session 2026-12-26c
created: 2026-12-26
moved: 2026-12-26e
updated: 2026-12-26e
status: deprecated
closed: 2026-12-26e
---

To nearest, a reverse op given a float operand and a far-out `x` answers a point that is no solution: `sin_rev(0.5, 1e300)` is `[1e+300]`, though `sin(1e300)` is -0.818; `sin_rev(Fraction(1, 2), 1e300)`, the outward class, and `sin_rev(0.5, 1e10)` give `{}`. Also `sqr_rev(2.0, math.sqrt(2))` is the point, `sqr_rev(2, math.sqrt(2))` is `{}`. The cause: a branch's solutions are rounded to doubles and only then met with `x` (`multiinterval/reverse.py`, module docstring). README line 393 and D-77 say `x` is met before rounding. Decide which holds, then make the code or the README agree. Same area as IV-106, so decide them together. Evidence: docs/evidence/IV-108-release-2.2.0-2026-12-26.md C1.

## Traps

## Read first

docs/decisions/D-77-to-nearest-a-reverse-op-meets-x-before-rounding.md, D-26, D-175

## Log

- 2026-12-26d (claude-code/claude-opus-5-6): Asked in chat 2026-12-26, not answered yet: start 2.3.0 with IV-106 and this one, on 'meet x first, then round'? Recommended yes. The catch: sqr_rev(2.0, math.sqrt(2)) becomes {}, since that float is not exactly sqrt 2. Weigh D-26's squeeze (mul_rev(10, (1, 2), [0.1]) is [0.1] because 0.1 is in the exact set).
- 2026-12-26e (claude-code/claude-opus-5-6): Asked again 2026-12-26 with the cost shown (mul_rev(3.0, 1.0, 1/3), sqr_rev(2.0, math.sqrt(2)) and cos_rev(0.0, math.pi/2) would become {}). Owner, verbatim: "Ask fable". A Fable agent reviews the choice; its report: docs/evidence/IV-109-x-first-review-2026-12-26.md.
- 2026-12-26e (claude-code/claude-opus-5-6): Fable's review (2026-12-26): x first, about 65% confident, built as a removal only: at a closed end of x that is a double, keep it only if a solution in x rounds to it. 16 tests change (15 in test_mixed_reverse_ends, 1 in test_far_hull_ends). Independent of IV-106, built after it. Waits for the owner's answer.
- 2026-12-26e (claude-code/claude-opus-5-6): Owner, 2026-12-26: "Okay we'll do what fable says": yes, x first then round, int and Fraction ends too, in 2.3.0. Build it after IV-106 (same function, same oracle).
- 2026-12-26e (claude-code/claude-opus-5-6): closed: Built in b05e5c3: a reverse op answers the rounding of the solutions in x (D-176); ci, macos and fuzz x10 green at a28fc25
  residual risk: RISK-25
