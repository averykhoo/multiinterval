---
type: Task
id: IV-66
title: 'Backend: MPFR ziv for the points gmpy2 declines (Fraction non-dyadic, log base, acoth, rootn n<=0, reverse-trig k!=0)'
brief: reopen only when a user workload's profile shows the declined path on its critical path
pri: SOMEDAY
state: open
deps: []
source: session 2026-12-12b
created: 2026-12-12
moved: 2026-12-12b
updated: 2026-12-12b
---

From IV-7 entry 12 (D-132: 'measure it, or move it to someday'). Measured 2026-12-12 (counts exact, timings under load): the solvers never hit the declined path (0 of 304 roundings); user code with sin_rev over many periods, log base 10 or exact Fractions spends ~50-70% there, falling back to elementary.py::_ziv; MPFR would save ~a quarter of each such call (219 vs 160 us). Evidence: docs/evidence/IV-7-questions-2026-12-12.md § Q12.

## Traps

## Read first

## Log
