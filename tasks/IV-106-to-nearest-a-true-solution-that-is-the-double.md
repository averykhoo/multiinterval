---
type: Task
id: IV-106
title: To nearest, a true solution that is the double at an open rounded end is left out of a reverse op's result
brief: "all-float c too, 2.1.1 the same; would change the rule for open ends: the owner's call"
pri: LATER
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-23c
updated: 2026-12-23c
---

Where an end of the exact result is open and rounds onto a double that itself solves the equation, the end stays open and the double is left out: 74 of 1268 random all-float calls, 0 of 1400 all-exact (IV-104's builder, gmpy2 at 500 bits, 2026-12-25; .scratch/2026-12-23c/IV-104-build.md). Not from IV-87: 2.1.1 does it too. Repairing it changes how open ends round to nearest (D-26, D-31).

## Traps

## Read first

D-26, D-31, D-155; multiinterval/functions.py reaching, _settled

## Log
