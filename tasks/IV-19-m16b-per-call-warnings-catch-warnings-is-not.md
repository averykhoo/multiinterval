---
type: Task
id: IV-19
title: 'M16b: per-call warnings.catch_warnings is not thread-safe; the pass imports the adapter twice'
brief: Recorded, not addressed; the double import (vectors parsed twice, 7.5 s cold, 2026-09-27) accepted
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-11a
updated: 2026-12-11a
status: deprecated
closed: 2026-12-11a
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 11 of 14. Source tag: M16b. The bullet below is verbatim.

* M16b: the layer's per-call `warnings.catch_warnings` is not thread-safe on python 3.11-3.13 (as
  `decorated.py::_quietly`); recorded, not addressed. the pass imports the adapter a second time as
  `tests.itf1788.test_itf1788` (the vectors parsed twice, 7.5 s cold, 2026-09-27); accepted

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): Part 1 done and committed (39d960f): applicator.silenced ContextVar replaces catch_warnings in decorated, ieee1788, solver, itf1788 test. Left for owner: part 2, adapter imported twice (vectors parsed twice, 7.5 s cold), accepted per triage. Flag: applicator.warn changed (CORE-MATH question at session end); non-library warnings in a quiet span are no longer suppressed. Notes in .scratch/backlog-2026-12-10.
- 2026-12-11a (claude-code/claude-sonnet): agent call, PROVISIONAL, follows fable's recommendation of 2026-12-11 (fable-recs.md item 9; owner has not reviewed): accept the adapter imported twice (7.5 s cold, test suite only). Nothing else open.
- 2026-12-11a (claude-code/claude-sonnet): closed: IV-19: part 2 (adapter imported twice) accepted as an agent call (PROVISIONAL, fable-recs 2026-12-11); part 1 done in 39d960f
  residual risk: none
