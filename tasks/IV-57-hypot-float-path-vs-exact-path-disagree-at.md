---
type: Task
id: IV-57
title: 'hypot float path vs exact path disagree at overflow: (-MAX,MAX),(-2,1) gives [0,MAX) COM vs [0,inf) DAC'
brief: blocks the push (IV-53); fuzz-x10 2026-12-11; IV-10 builder diagnosing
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

hypot float path vs exact path disagree at overflow: (-MAX,MAX),(-2,1) gives [0,MAX) COM vs [0,inf) DAC.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11a (claude-code/claude-opus-5-5): closed: oracle, not library (PROVISIONAL, agent call): nearest class [0,MAX) COM is right for float operands (sqrt(MAX^2+4) rounds to MAX; D-28 amendment 2026-12-02b), exact path [0,inf) DAC is right for its enclosure contract. Test fixed in edaba3c: in the nearest class, a bounded result whose operands' squares sum below (MAX+2**970)^2 expects min(a.dec, b.dec, newdec(ours)); the exact tie keeps the plain rule. Verified independently (.scratch/board-2026-12-11/verify-IV-10.md).
  residual risk: none
