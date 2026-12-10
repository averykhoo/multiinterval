---
type: Task
id: IV-41
title: 'ieee1788 sum_abs/sum_square: -0.0 when rounding down a non-negative sum?'
brief: Decide whether IEEE 754 6.3 wants +0 here; IV-39 applies the exact-zero-down rule to every reduction
pri: LATER
state: closed
deps: []
source: session 2026-12-07b
created: 2026-12-07
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

ieee1788 `sum_abs` and `sum_square`: should a non-negative sum rounded down give -0.0?

Found 2026-12-07 (session 2026-12-07a). Since IV-39, `sum_abs([])`, `sum_square([0])` and `sum_square` rounded down give -0.0, though those sums cannot be negative. Read IEEE 754 §6.3 and IEEE 1788's reduction clause, then keep the rule or special-case these two.

## Traps

## Read first
IV-39's close, `ieee1788.py::_reduction`

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: no change: 1788 12.12.12 says an exact zero is -0 rounded down and +0 otherwise; HEAD already does it; test pins it (2bc30be)
  residual risk: none
