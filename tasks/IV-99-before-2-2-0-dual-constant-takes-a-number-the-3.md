---
type: Task
id: IV-99
title: 'Before 2.2.0: Dual.constant takes a number, the 3-tuple from_pieces form undocumented, the changelog summed up and grouped'
brief: no result changes; the 3-tuple is still accepted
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

From the Fable behaviour review (2026-12-24), items 1 to 3. (1) CHANGELOG Unreleased has 83 entries in order of task: it needs a summary and groups. (2) Dual.constant(2.0) raises TypeError while Dual.variable(2) and derivative(f, 2) take a number. (3) from_pieces's 3-tuple (lo, hi, lo_closed) was newly documented by IV-97: (2, 3, False) is (2, 3], easily misread.

## Traps

## Read first

CHANGELOG.md; multiinterval/autodiff.py; multiinterval/multi_interval.py

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: 3143bef, 8d90077, changelog f71c0cc and 42d54b0; independent check passed; ci, macos and fuzz x10 green at a6f0374
  residual risk: none
