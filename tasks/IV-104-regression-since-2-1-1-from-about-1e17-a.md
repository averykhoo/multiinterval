---
type: Task
id: IV-104
title: 'Regression since 2.1.1: from about 1e17, a periodic reverse op with one float and one exact end of c loses solutions'
brief: nearest only; on master since 304a68f (IV-87); fix before 2.2.0
pri: NOW
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

To nearest, cos_rev(MultiInterval(Fraction(-4, 5), 0.3, end_closed=False), MultiInterval(1e17, 1.000000000000004e17)) was all of x in 2.1.1 (26 of its 26 doubles, 10 of them true solutions) and is now only the open gaps between the doubles (0 of 26, none of the 10). The same with 0.9 for 0.3 (15 true solutions lost). An all-float or all-exact c keeps its true solutions. Bisected to 304a68f (IV-87) by the changelog's checker; reproduced by the coordinator against gmpy2 at 400 bits, 2026-12-25. In the checker's sample 13 of 60 narrow far x at 1e17 and 6 of 60 at 1e18 lost true solutions, none at 1e14 to 1e16 or at 1e20.

## Traps

IV-87's own repair (the solution at both closed ends of a mixed piece) must stay.

## Read first

multiinterval/reverse.py branch_preimage, _keep_squeezed; multiinterval/functions.py reaching; D-155, D-157, D-163

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: cc4d676; the sharp-end oracle in a6f0374, which ci found stale; D-155 and D-157 amended; independent check passed; ci, macos and fuzz x10 green at a6f0374
  residual risk: none
