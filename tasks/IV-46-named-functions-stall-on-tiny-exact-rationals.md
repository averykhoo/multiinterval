---
type: Task
id: IV-46
title: Named functions stall on tiny exact rationals near a breakpoint (uncapped ziv in rounded)
brief: same shape as RISK-2 (IV-45); owner decides whether it blocks 2.0.0
pri: LATER
state: open
deps: []
source: session 2026-12-08a
created: 2026-12-08
moved: 2026-12-08a
updated: 2026-12-08a
---

Named functions stall on tiny exact rationals near a breakpoint (the uncapped ziv in `rounded`)

Found by the IV-45 builder's survey, 2026-12-08 (pure path): exp(2**-200000) 9 s, cos(2**-200000) 35 s; exp(2**-400000) 44 s, cos timed out; growth about quadratic, so K near 2M means hours. At K=100000 sin, tan, sinh, tanh, log, exp2, expm1 took 0.6-2 s, cos 7 s; atan, asin, acos, log1p instant. pi calls are safe; the inverse-trig ziv is rational only at k=0, which exact() handles. Candidate treatment: IV-45's outward double plus PowerLimitWarning (or a sibling warning) at a precision cap (D-106).

## Traps

- none yet

## Read first

- multiinterval/elementary.py::rounded, ::_ziv; .scratch/2026-12-08a/iv45-build.md (survey)

## Log
