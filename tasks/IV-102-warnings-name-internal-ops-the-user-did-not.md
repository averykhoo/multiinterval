---
type: Task
id: IV-102
title: Warnings name internal ops the user did not write (div, floor)
brief: 'same files as the dedupe task: one agent'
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

Fable behaviour review item 6: MI(3) // MI(0, 2) warns 'floor:'; derivative(lambda x: x.sqrt(), 0) warns 'div([1], [0])'.

## Traps

## Read first

multiinterval/errors.py; multiinterval/applicator.py

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: warnings name the operation as written; 33a653f; independent check passed; ci, macos and fuzz x10 green at a6f0374
  residual risk: none
