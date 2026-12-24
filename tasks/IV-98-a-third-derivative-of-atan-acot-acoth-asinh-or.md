---
type: Task
id: IV-98
title: a third derivative of atan, acot, acoth, asinh or acosh of a huge multiple at a tiny point is empty to nearest
brief: nearest only (outward answers all the reals); older than IV-97
pri: NOW
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-24
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

`(t*1e200).atan()` nested three derivatives deep at 1e-60 gives `{}` for a `MultiInterval`; the true value is about 6e40. An empty set reads as "no derivative here". `acot`, `acoth`, `asinh` and `acosh` do the same; an `OutwardMultiInterval` gives `(-inf, inf)`, so nothing is lost there. The same in 2e7aeda, before the split products of IV-97 (found by its checker, 2026-12-24).

## Traps

## Read first

`multiinterval/autodiff.py` `_times_far`

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: D-172: a warning and documentation, not a repair; 939be3c, 9522eef, 4f60cea; independent check passed on the third round; ci, macos and fuzz x10 green at 4f60cea
  residual risk: RISK-24
