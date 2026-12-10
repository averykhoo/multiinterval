---
type: Task
id: IV-40
title: 'ieee1788 reductions: keep -0.0 under round-to-nearest (dot underflow, sum_ of -0.0)'
brief: "Layer only; D-41's single zero in the core stands. Evidence: .scratch/negzero-2026-12-07a/report.md"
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

ieee1788 reductions keep -0.0 under round-to-nearest.

Found 2026-12-07 (session 2026-12-07a, read-only probe). This was the IV-39 planner's open call 8.

- `ieee1788.dot([1e-300], [-1e-300])` gives +0.0 for nearest and for up. IEEE 754 gives -0.0 for an underflow from the negative side. Down gives -5e-324, which is correct.
- `ieee1788.sum_([-0.0, -0.0])` gives +0.0 for nearest. IEEE 754 gives -0.0.
- `ieee1788.py::_reduction` (about line 725) signs only an exact zero rounded down.

## Traps

## Read first
D-41, D-69 (lines 38-44), IV-39's close

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: underflow fix committed in 2bc30be
  residual risk: none
