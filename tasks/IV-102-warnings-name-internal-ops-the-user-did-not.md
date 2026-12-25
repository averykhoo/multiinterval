---
type: Task
id: IV-102
title: Warnings name internal ops the user did not write (div, floor)
brief: 'same files as the dedupe task: one agent'
pri: NEXT
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-23c
updated: 2026-12-23c
---

Fable behaviour review item 6: MI(3) // MI(0, 2) warns 'floor:'; derivative(lambda x: x.sqrt(), 0) warns 'div([1], [0])'.

## Traps

## Read first

multiinterval/errors.py; multiinterval/applicator.py

## Log
