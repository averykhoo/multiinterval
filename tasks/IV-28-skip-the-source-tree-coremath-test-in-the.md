---
type: Task
id: IV-28
title: Skip the source-tree coremath test in the installed trial
brief: installed_trial.sh deselects test_coremath.py::test_the_scalar_closure_is_read_from_the_source; before 2.0.0
pri: NEXT
state: closed
deps: []
source: session 2026-12-03d
created: 2026-12-03
moved: 2026-12-07a
updated: 2026-12-07a
status: deprecated
closed: 2026-12-07a
---

Skip the source-tree coremath test in the installed trial.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-03d (claude-code/claude-opus-5-5): Found by the D-93 installed trial of 2.0.0rc1 (2026-12-03, IV-8 log): 34912 passed, 1 failed. test_the_scalar_closure_is_read_from_the_source reads the repo's multiinterval/ source, which the trial leaves out on purpose; it passes in the repo. Fix: add it to the deselects in tools/installed_trial.sh beside the two tooling tests, then re-run the trial on the next publish.
- 2026-12-07a (claude-code/claude-opus-5-5): closed: done: installed_trial deselects the scalar-closure test
  residual risk: none
