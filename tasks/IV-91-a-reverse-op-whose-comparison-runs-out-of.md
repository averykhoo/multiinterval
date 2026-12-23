---
type: Task
id: IV-91
title: A reverse op whose comparison runs out of budget warns instead of silently dropping the solution
pri: NEXT
state: closed
deps: [IV-88]
source: session 2026-12-23c
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

When a reverse op's comparison runs out of its work budget it counts as no solution, silently (D-152 item 1). Add PrecisionLimitWarning, as the owner chose for compare (D-116, OQ-2).

## Traps

Comes after IV-88: the same file. Decide with evidence whether the end can also be taken closed, as in D-116; the approved part is the warning.

## Read first

D-152, D-116, D-112; multiinterval/reverse.py

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: one PrecisionLimitWarning where a reverse op's budget runs out (D-163); verified by a second agent
  residual risk: none
