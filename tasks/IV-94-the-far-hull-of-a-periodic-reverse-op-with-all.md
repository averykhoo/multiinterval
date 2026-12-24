---
type: Task
id: IV-94
title: The far hull of a periodic reverse op with all-float c takes up to a second
pri: SOMEDAY
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-23c
---

The far hull of a periodic reverse op with all-float c is slow by itself: `sin_rev(M(0.5), x)` with x = (-1e300, 1e300) open takes about 1 s, about 60 ms at 1e50; a mixed c takes 3 ms. Older than IV-88.

## Traps

All-float results must stay identical.

## Read first

D-157, D-163; multiinterval/reverse.py (`_periodic_hull`)

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): After 2.2.0 (owner's go). A prototype by a Fable agent, .scratch/2026-12-23c/board_iv94_reverse_prototype.py: _leap verifies a floor_over_pi hint, 1147 ms to 5 ms at 1e300, 650 random far calls without a difference.
