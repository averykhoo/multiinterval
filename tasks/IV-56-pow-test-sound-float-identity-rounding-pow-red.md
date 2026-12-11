---
type: Task
id: IV-56
title: 'pow: test_sound_float_identity_rounding[pow] red: (-inf,15.240327737333516]**3 upper end 3539.834187370439 below the exact cube'
brief: blocks the push (IV-53); library or oracle? found by gate:rest 2026-12-11 on 73c1c3c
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

pow: test_sound_float_identity_rounding[pow] red: (-inf,15.240327737333516]**3 upper end 3539.834187370439 below the exact cube.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11a (claude-code/claude-opus-5-5): closed: oracle, not library (PROVISIONAL, agent call): the nearest-class cube ...439 is correctly rounded (E is 2.2736e-13 above it, 2.2739e-13 below the next double; README 'pown to nearest is correctly rounded, not libm'); Python's x**3 is libm and gave ...394. Not an IV-48 regression (same at 24117c2). Fix: tests/oracles.py::_float_power = float(Fraction(x)**n); pin test_float_identity_rounding_pow_is_correctly_rounded (nearest-below and nearest-above rows). Built in a worktree, verified independently (.scratch/board-2026-12-11/verify-IV-56.md: arithmetic recomputed, 200k-draw oracle sweep, sabotage table), cherry-picked as 3dd0975.
  residual risk: RISK-12
