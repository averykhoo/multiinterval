---
type: Task
id: IV-65
title: 'Vector-mode autodiff: measure, then one Jacobian pass instead of n (if worth it)'
brief: build only if a whole solve gains >= 1.5x at n = 2-8; measure first
pri: LATER
state: open
deps: []
source: session 2026-12-12b
created: 2026-12-12
moved: 2026-12-12b
updated: 2026-12-12b
---

From IV-7 entry 14 (D-132: owner still interested if there is a significant perf gain). autodiff.py::Dual is forward mode, one derivative per pass; a Jacobian takes n passes (autodiff.py::_passes, solver.py::_jacobian). Rough first numbers (2026-12-12, under load): the Jacobian is 32-40% of a solve; vector mode ~1.26x on the Jacobian at n=2, ~1.58x at n=4, tending to ~2x; whole solve ~1.1-1.2x. Step 1: profile solve at n = 2-8 on an idle machine; step 2 build only if the gate above is met, else close with the numbers. Evidence: docs/evidence/IV-7-questions-2026-12-12.md § Q14.

## Traps

## Read first

## Log
