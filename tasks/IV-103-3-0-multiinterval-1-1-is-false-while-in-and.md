---
type: Task
id: IV-103
title: '3.0: MultiInterval(1) == 1 is False while in, | and < take a number'
brief: 'breaking: 3.0 only, with the MultiInterval == OutwardMultiInterval question'
pri: SOMEDAY
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-26a
updated: 2026-12-26a
status: deprecated
closed: 2026-12-26a
---

Fable behaviour review item 7. == is structural by D-40.

## Traps

## Read first

D-40

## Log

- 2026-12-26a (claude-code/claude-opus-5-6): closed: Won't do: == compares sets, eq_pointwise compares values (D-174); the objections are in the log; a README note goes into 2.2.0
  residual risk: none
