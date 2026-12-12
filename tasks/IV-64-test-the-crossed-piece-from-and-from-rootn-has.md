---
type: Task
id: IV-64
title: "Test: the crossed piece from * and from rootn has the same shape (Q20's pin, side by side)"
brief: test only
pri: LATER
state: closed
deps: []
source: session 2026-12-12b
created: 2026-12-12
moved: 2026-12-12b
updated: 2026-12-12b
status: deprecated
closed: 2026-12-12b
---

From IV-7 entry 9 (D-132). Each side is pinned alone, but nothing checks the open/closed ends of the crossed piece that * produces (the fuzz test checks values only). Build the crossed piece through * and through rootn, for an open and a closed exact end, and assert both give the same shape (float end closed at the nearest double, exact end keeps its flag). Evidence: docs/evidence/IV-7-questions-2026-12-12.md § Q9; references/owner-questions-2026-10-03/q20.md.

## Traps

## Read first

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): closed: 43ee3f1: tests/test_crossed_piece_shape.py; both halves shown to fail on a planted flag change
  residual risk: none
