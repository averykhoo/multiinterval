---
type: Task
id: IV-112
title: 'Open float ends: get back the speed IV-106 cost (1.4 to 2.6 times slower)'
brief: 'owner: handled separately from 2.3.0; same results, flags included; 2 to 3.3 times slower alone'
pri: LATER
state: open
deps: []
source: session 2026-12-26e
created: 2026-12-26
moved: 2026-12-26e
updated: 2026-12-26e
---

Since IV-106, a to-nearest op on a set with open float ends decides whether each end closes, and pays for it. The
operation alone, new over old: `+ - * /` 2.0, elementary functions up to 2.9, `mul_rev`, `pow_rev1`, `pow_rev2` 3.1 to
3.3. Closed ends 1.08 to 1.21, `expand` 1.55. The table and an idea per op are in
docs/evidence/IV-106-build-2026-12-26.md, "for a follow-up: speed". The main waste is evaluating a value twice, once
to nearest and once directed.

Owner, 2026-12-26: "If speed isn't easily solvable make a task for it and we can handle that separately".

## Traps

Caching `elementary._enclose` as it is changes where a value is given up on: a hit charges no work. A change inside
`elementary` owes the CORE-MATH check.

## Read first

docs/evidence/IV-106-build-2026-12-26.md; multiinterval/functions.py, reverse.py `_close_solutions`

## Log
