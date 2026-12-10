---
type: Task
id: IV-50
title: Give up on log to a base within 2**-K of 1 (missed IV-46 stall site)
brief: "owner's call: before 2.0.0 (rc3, touches the evaluator) or 2.0.1; detect-first row, doubles unchanged"
pri: NEXT
state: closed
deps: []
source: session 2026-12-10a
created: 2026-12-10
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Give up on log to a base within 2**-K of 1 (missed IV-46 stall site).

elementary.py::_enclose's log-with-base quotient raises _Retry at every precision up to K, so _ziv has no enclosure to give up with: rounded('log', 3, DOWN, base=1+2**-K) took 1.28 s at K=16000 and 11.6 s at K=32000 (about 9x per doubling, both backends); the answer is a plain overflow. Found by the fable review of D-114..D-119, references/decision-review-2026-12-10.md. Not a correctness bug: time only.

## Traps

## Read first
references/decision-review-2026-12-10.md (D-114 section)

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: fixed in f55717c: _enclose gives log-with-base near 1 extra bits (no false ArithmeticError past the cap); base-overflow bound direction pinned
  residual risk: RISK-4
