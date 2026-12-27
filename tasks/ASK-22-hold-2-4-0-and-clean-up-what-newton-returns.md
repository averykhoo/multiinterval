---
type: Question
id: ASK-22
title: Hold 2.4.0 and clean up what newton returns first?
pri: NEXT
state: closed
deps: []
source: session 2026-12-27d
created: 2026-12-27
moved: 2026-12-27d
updated: 2026-12-27d
last_asked: 2026-12-27d
status: deprecated
closed: 2026-12-27d
answered: {on: 2026-12-27, session: 2026-12-27d, decision: D-180}
---

2.4.0 is ready on `master`. `newton` returns slivers beside a proved zero and thousands of abutting unproved pieces, and
the guide explains how to unite them.

## Options

- Hold 2.4.0 and clean up what `newton` returns first.
- Publish 2.4.0 as it is, the cleanup later.

## Recommendation

Hold: the guide would otherwise ship a workaround that is soon out of date. It costs one more ci and fuzz run.

## Log

- 2026-12-27d (claude-code/claude-opus-5-6): answered by the owner: D-180
