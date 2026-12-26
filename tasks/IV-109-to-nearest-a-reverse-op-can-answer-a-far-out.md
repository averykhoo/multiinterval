---
type: Task
id: IV-109
title: To nearest, a reverse op can answer a far-out point of x that is no solution
brief: decide with IV-106; the README and the code disagree
pri: LATER
state: open
deps: []
source: session 2026-12-26c
created: 2026-12-26
moved: 2026-12-26c
updated: 2026-12-26d
---

To nearest, a reverse op given a float operand and a far-out `x` answers a point that is no solution: `sin_rev(0.5, 1e300)` is `[1e+300]`, though `sin(1e300)` is -0.818; `sin_rev(Fraction(1, 2), 1e300)`, the outward class, and `sin_rev(0.5, 1e10)` give `{}`. Also `sqr_rev(2.0, math.sqrt(2))` is the point, `sqr_rev(2, math.sqrt(2))` is `{}`. The cause: a branch's solutions are rounded to doubles and only then met with `x` (`multiinterval/reverse.py`, module docstring). README line 393 and D-77 say `x` is met before rounding. Decide which holds, then make the code or the README agree. Same area as IV-106, so decide them together. Evidence: docs/evidence/IV-108-release-2.2.0-2026-12-26.md C1.

## Traps

## Read first

docs/decisions/D-77-to-nearest-a-reverse-op-meets-x-before-rounding.md, D-26, D-175

## Log

- 2026-12-26d (claude-code/claude-opus-5-6): Asked in chat 2026-12-26, not answered yet: start 2.3.0 with IV-106 and this one, on 'meet x first, then round'? Recommended yes. The catch: sqr_rev(2.0, math.sqrt(2)) becomes {}, since that float is not exactly sqrt 2. Weigh D-26's squeeze (mul_rev(10, (1, 2), [0.1]) is [0.1] because 0.1 is in the exact set).
