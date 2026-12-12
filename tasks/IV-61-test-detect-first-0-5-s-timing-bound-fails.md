---
type: Task
id: IV-61
title: 'test_detect_first: 0.5 s timing bound fails under load (fuzz-x10 rest, 0.57 s)'
brief: values were right; only elapsed < 0.5 failed with other agents running tests; passes alone (1.4 s run)
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-12a
created: 2026-12-12
moved: 2026-12-12b
updated: 2026-12-12b
status: deprecated
closed: 2026-12-12b
---

test_detect_first: 0.5 s timing bound fails under load (fuzz-x10 rest, 0.57 s).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): closed: 5fc7e1a: bound is max(0.5, 15 * cal), cal timed in the same subprocess; a planted 1 s sleep still fails
  residual risk: none
