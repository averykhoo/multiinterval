---
type: Task
id: IV-97
title: 'Fable review of the whole library in parts before 2.2.0: fix what a second agent confirms'
brief: 8 parts, each file read once; findings verified by another agent before any fix
pri: NOW
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-24
moved: 2026-12-23c
updated: 2026-12-23c
---

Fable review of the whole library in parts before 2.2.0: fix what a second agent confirms.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): Finding 18 (list no branches when more than the cap is certain) was built, then taken out: the checker found 3 calls through the public API whose hull changed, one losing a point; it saved 0.3 s. Pinned in tests/test_reverse.py; 20,562 of the checker's cases equal the old code again. .scratch/2026-12-23c/iv97-verify.md
- 2026-12-23c (claude-code/claude-opus-5-6): all six visible changes in (4751a05, b0b4bed, 38a92e0), checked by another agent; full CORE-MATH check on that evaluator: 17,959,805 inputs in three directions, 0 mismatches, 5273 s
