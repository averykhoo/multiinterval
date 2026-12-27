---
type: Task
id: IV-119
title: 'Third nested derivative of a power with a tiny or huge base crashes: AttributeError _value'
brief: in 2.3.0 too; found by the fuzz at e53e2fe; goes into 2.4.0
pri: NEXT
state: closed
deps: []
source: session 2026-12-27d
created: 2026-12-27
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

Third nested derivative of a power with a tiny or huge base crashes: AttributeError _value.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-27d (claude-code/claude-opus-5-6): closed: autodiff._with_slope takes an inner derivative that is no Dual as it is; pinned, checked against arb's closed form
  residual risk: none
