---
type: Task
id: IV-58
title: 'gmpy2 backend: test_sound_float_identity_rounding[add] red: [-5e-324,0) + [-2,-1) nearest gives [-2.0,-1], oracle value an exact Fraction below -2'
brief: blocks the push (IV-53); gate:gmpy2 2026-12-11 on e05c08e; library or oracle?
pri: NEXT
state: closed
deps: []
source: session 2026-12-11a
created: 2026-12-11
moved: 2026-12-11a
updated: 2026-12-11a
status: deprecated
closed: 2026-12-11a
---

gmpy2 backend: test_sound_float_identity_rounding[add] red: [-5e-324,0) + [-2,-1) nearest gives [-2.0,-1], oracle value an exact Fraction below -2.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11a (claude-code/claude-opus-5-5): closed: oracle, not library (PROVISIONAL, agent call): [-5e-324,0) + [-2,-1) is [-2.0,-1) in the nearest class on both backends (corner rounded to nearest, README 'rounding'); the oracle sampled an exact point (no double inside the piece), so the all-exact pair's value sat just below -2.0. check_float_identity_rounding now also accepts the pair value's nearest double (rounding is monotone); its only callers are nearest-class tests. Pin test_float_identity_rounding_past_a_pair_with_no_float (add, sub mirror). 3824505. Not gmpy2-specific. Verified independently (.scratch/board-2026-12-11/verify-IV-58.md).
  residual risk: RISK-15
