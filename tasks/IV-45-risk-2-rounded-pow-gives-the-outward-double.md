---
type: Task
id: IV-45
title: 'RISK-2: rounded_pow gives the outward double plus PowerLimitWarning instead of stalling'
brief: before 2.0.0 (owner D-105); a precision cap, never a timeout (D-106)
pri: NEXT
state: closed
deps: []
source: session 2026-12-08a
created: 2026-12-08
moved: 2026-12-08a
updated: 2026-12-08a
status: deprecated
closed: 2026-12-08a
---

RISK-2: rounded_pow returns the outward double with PowerLimitWarning instead of an uncapped ziv

Owner D-105 (2026-12-08); give-up point a precision cap, not a timeout (D-106, PROVISIONAL).

## Traps

- a wall-clock timeout makes results machine-dependent (D-106)

## Read first

- multiinterval/elementary.py::rounded_pow, ::_ziv; tests/test_pown_huge.py; docs/invariants.md RISK-2

## Log

- 2026-12-08a (claude-code/claude-opus-5-5): closed: built in ffe488d; three rounds, each verified; evidence docs/evidence/IV-45-power-give-up-2026-12-08.md
