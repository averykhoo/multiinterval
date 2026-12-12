---
type: Task
id: IV-63
title: 'README: how to get floats back from Fractions (A + 0.0), the note D-31 asked for'
brief: doc only; no MultiInterval.rounded() method (dropped in D-132)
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

From IV-7 entry 4 (D-132: 'okay to drop but document it'). A + 0.0 is the int-to-float conversion: the sum is exact, the float operand makes each end the nearest double (D-31, D-29). D-31 asked for a README note; it was never written. A 5-line draft, to go after README's MI(1) / MI(3) example, is in docs/evidence/IV-7-questions-2026-12-12.md § Q4.

## Traps

## Read first

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): closed: 43ee3f1: README quick-start doctest shows + 0.0 giving floats back (D-31, D-132)
  residual risk: none
