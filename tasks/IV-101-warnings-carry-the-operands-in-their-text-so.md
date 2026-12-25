---
type: Task
id: IV-101
title: Warnings carry the operands in their text, so python's once-per-line filter never dedupes them
brief: 'warnings only: no result changes'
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

Fable behaviour review item 5: 1000 different x / [0] in a loop print 1000 warnings.

## Traps

## Read first

multiinterval/errors.py; multiinterval/applicator.py

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: constant warning texts, operands on the warning; 33a653f; independent check passed; ci, macos and fuzz x10 green at a6f0374
  residual risk: none
