---
type: Task
id: IV-122
title: 'Small gaps from the 2.4.0 trial: dead links in the API page, two error messages, a test deprecation'
brief: docs and messages only; no result changes
pri: LATER
state: open
deps: []
source: session 2026-12-27d
created: 2026-12-29
moved: 2026-12-27d
updated: 2026-12-27d
---

From the fresh-user trial of 2.4.0 (`docs/evidence/IV-116-release-2.4.0-2026-12-27.md`). None gives a wrong result.

1. the published API page has nine links to anchors that are not there: `Roots.stopped_early`,
   `RootBoxes.stopped_early`, `Cut.value` and `OutwardMultiInterval.{difference,cancel_plus,cancel_minus,inf,parse,
   finite}`. So `.stopped_early` has no entry on that page (`help()` and the guide have it).
2. `DateTimeInterval(noon, math.inf).sup - noon` raises a `TypeError` that names the private `_InfiniteEnd` (2.3.0 named
   `_Infinity`): say that the end is infinite.
3. `newton(lambda t: math.cos(t), MI(0, 1))` raises "must be real number, not Dual" from `math`: a hint to write
   `t.cos()`, if one can be given.
4. hypothesis warns that `data.draw(strategy, 'label')` with a positional label is deprecated (238 warnings in the
   suite, `tests/test_reverse.py:1855` for one): use `label=`.

## Traps

- none yet

## Read first

- none yet

## Log
