---
type: Task
id: IV-48
title: 'pow: an exact-root side test settles a power stalled at a double tight and silent'
brief: idea only; the (1,0,1) pins in test_pown_huge need a new give-up exemplar first
pri: LATER
state: closed
deps: []
source: session 2026-12-08b
created: 2026-12-09
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

pow: an exact-root side test settles a power stalled at a double tight and silent.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-08b (claude-code/claude-opus-5-5): From the 2026-12-09 bisect (docs/evidence/IV-46-wave4-docs-2026-12-09.md): (2 + 2^-2000000)^600 gives up in both directions because the enclosure cannot separate the value from the double 2^600. In elementary.rounded_pow, after the first _ziv stalls: take the double d the enclosure straddles; with y = a/c, if d^c is a perfect a-th power r^a, compare x with r exactly (x^y is monotone in x), which settles the side in microseconds. Pure path only; gmpy2 untouched. Breaks the (1, 0, 1) pins of test_pown_huge::test_a_power_too_long_and_too_close_gives_the_outward_double and needs a give-up exemplar with no rational root (or a monkeypatch).
- 2026-12-10b (claude-code/claude-sonnet-5-5): Partial, committed 90337f0: pown-huge settles tight; test_backend give-up test stubs _settle_at_a_double. Left for owner: errors.py PrecisionLimitWarning docstring (~lines 57, 74, incl. 7-8 s timing) and README.md:103 cite (2+Fraction(1,2**2000000))**600 as a give-up input, now false; no CHANGELOG unreleased line; a real irrational-root give-up exemplar still wanted. CORE-MATH check question applies (elementary.py touched). Notes in .scratch/backlog-2026-12-10.
- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-48: done: 90337f0 (exact-root side test) and fbebb14 (docs); verified independently
  residual risk: none
