---
type: Task
id: IV-62
title: 'Mixed exact/float fma, %, //, hypot, cancel_minus: decide each end from its own operands, as + - * / do'
brief: fma stays (1788 Table 9.1 requires it); tighten only, never widen; ITF1788 fma rows must stay green
pri: LATER
state: closed
deps: []
source: session 2026-12-12b
created: 2026-12-12
moved: 2026-12-12b
updated: 2026-12-12b
status: deprecated
closed: 2026-12-12b
---

From IV-7 entry 3 (D-132). Today any float operand rounds every end of the result, even ends that came only from exact operands: O(1.5,2).fma(1,F(1,3)) gives (1.833.., 2.3333333333333335) while O(1.5,2)*1+F(1,3) gives (1.833.., 7/3] (checked 2026-12-12). Exact-only and float-only inputs are already right; fma is tighter than * then + when all are floats (one rounding) and no faster. Evidence: docs/evidence/IV-7-questions-2026-12-12.md Q3.

## Traps

## Read first
- docs/evidence/IV-7-questions-2026-12-12.md § Q3; ops.py::fma, ops.py::cancel_minus, modulo.py::mod, functions.py::hypot; how + - * / type ends per corner

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): closed: d28271a: mixed-operand ends typed per corner for fma, %, //, divmod, hypot, cancel_minus/plus; verified 39,946 random cases (docs/evidence/IV-62-64-67-verify-2026-12-12.md); calls in D-134
  residual risk: RISK-22
