---
type: Task
id: IV-100
title: newton on a continuum of zeros returns thousands of roots, and max_steps runs out, with no signal
brief: 'a signal only: the roots returned stay the same'
pri: NEXT
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

Fable behaviour review item 4: newton(lambda x: abs(x) - x, MultiInterval(-1, 1)) gives 6631 abutting roots, 3302 of them unique=True single points, in 12.6 s. Running out of max_steps says nothing.

## Traps

## Read first

the solver module; D-19

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: StepLimitWarning; 32bd35a, e88e905; independent check passed; ci, macos and fuzz x10 green at a6f0374
  residual risk: none
