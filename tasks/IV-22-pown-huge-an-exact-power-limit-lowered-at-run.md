---
type: Task
id: IV-22
title: 'pown-huge: an EXACT_POWER_LIMIT lowered at run time, after import, still stalls'
brief: ops._check_marker_premises guards import only; O(0.5, 1.0) ** 1074 passes a 60 s timeout (review SAB-3); not guarded
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-07a
updated: 2026-12-07a
status: deprecated
closed: 2026-12-07a
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 14 of 14. Source tag: pown-huge. The bullet below is verbatim.

* pown-huge: `ops._check_marker_premises` refuses at import an `EXACT_POWER_LIMIT` below the
  marker proof's floor (36550 bits), but a limit lowered at run time, after import, still stalls
  (`O(0.5, 1.0) ** 1074` past a 60 s timeout; review SAB-3). recorded, not guarded

## Log

- 2026-12-03f (claude-code/claude-opus-5-5): IV-33 (document the limits as constants) settles this as a contract matter for 2.0; the stall itself stays here.
- 2026-12-07a (claude-code/claude-opus-5-5): closed: close only: settled by IV-33
  residual risk: none
