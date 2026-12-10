---
type: Task
id: IV-42
title: 'README: say the scalar functions never return -0.0 (D-41)'
brief: Doc only
pri: LATER
state: closed
deps: []
source: session 2026-12-07b
created: 2026-12-07
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

README: say that the scalar functions never return -0.0 (D-41).

Found 2026-12-07 (session 2026-12-07a). `elementary.rounded` returns +0.0 at -0.0 for odd functions (sin, tan, atan, asinh, cbrt and others) in every direction (`rounding.py:51`, `_gmpy2.py:24`). IEEE 754 gives -0.0. That is deliberate under D-41, but the README's text on signed zero (about lines 375-376) talks about interval ends, not scalar results.

## Traps

## Read first
D-41

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: README zero row corrected in eae4b65; doctest passes
  residual risk: none
