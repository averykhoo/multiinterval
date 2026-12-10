---
type: Task
id: IV-17
title: Re-run sabotage rows that were red in their first run; recheck M15's table for stale bytecode
brief: tools/sabotage.py could re-run either now (M16a closing tests; the stale-bytecode hazard M16c found)
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 9 of 14. Source tag: none (an untagged bullet). The bullet below is verbatim.

* sabotage rows red in their first run were not re-run after the closing tests were added (M16a:
  the four closing tests and the review's, which only add red paths); M15's table was not re-checked
  for the stale-bytecode hazard M16c found (`tools/sabotage.py` could re-run either now)

## Log

- 2026-12-10b (claude-code/claude-opus-5-5): 2026-12-10b: owner, verbatim: "Lemme turn on /fast mode for now, try to get the current tasks done by midnight"
- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: M15/M16a sabotage rows re-run on current solver/autodiff (90 rows, 87 RED, 1 TIMEOUT, 2 own too-small); one gap closed by test_inflate_refuses_an_unbounded_box, 6961861
  residual risk: RISK-9
