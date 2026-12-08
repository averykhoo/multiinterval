---
type: Task
id: IV-48
title: 'pow: an exact-root side test settles a power stalled at a double tight and silent'
brief: idea only; the (1,0,1) pins in test_pown_huge need a new give-up exemplar first
pri: LATER
state: open
deps: []
source: session 2026-12-08b
created: 2026-12-09
moved: 2026-12-08b
updated: 2026-12-08b
---

pow: an exact-root side test settles a power stalled at a double tight and silent.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-08b (claude-code/claude-opus-5-5): From the 2026-12-09 bisect (docs/evidence/IV-46-wave4-docs-2026-12-09.md): (2 + 2^-2000000)^600 gives up in both directions because the enclosure cannot separate the value from the double 2^600. In elementary.rounded_pow, after the first _ziv stalls: take the double d the enclosure straddles; with y = a/c, if d^c is a perfect a-th power r^a, compare x with r exactly (x^y is monotone in x), which settles the side in microseconds. Pure path only; gmpy2 untouched. Breaks the (1, 0, 1) pins of test_pown_huge::test_a_power_too_long_and_too_close_gives_the_outward_double and needs a give-up exemplar with no rational root (or a monkeypatch).
