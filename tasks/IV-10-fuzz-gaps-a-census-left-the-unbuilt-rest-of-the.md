---
type: Task
id: IV-10
title: 'Fuzz gaps a census left: the unbuilt rest of the 2026-10-03 shortlist'
brief: No @given test for DecoratedInterval.log(base), decorated reflected ops and divmod, slow decorated functions, and more
pri: LATER
state: open
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-11-02a
updated: 2026-12-10b
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 2 of 14. Source tag: fuzz gaps a census left (2026-10-03; the rest of its shortlist is built). The bullet below is verbatim.

* fuzz gaps a census left (2026-10-03; the rest of its shortlist is built): no @given test for `DecoratedInterval.log(base)` (random base), the decorated reflected ops and divmod (examples only), the slow decorated functions (pow, hypot, trig) on float operands, exact-operand equality of the outward and nearest classes for about 25 more functions, `Builder` (low value)

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): Built in e089d04: log base, reflected ops/divmod, number ** set, float operands, hypot extremes, 24 more functions. No test falsified the library. Left for owner: the optional Builder property in test_kernel.py was skipped; slow float-operand tests (sin/cos/tan/cot/sec/csc/pow) have no sabotage showing them red (they compare float path with exact path, so an edit hitting both survives). Accept as regression nets or ask for a float-specific guard. Notes in .scratch/backlog-2026-12-10.
