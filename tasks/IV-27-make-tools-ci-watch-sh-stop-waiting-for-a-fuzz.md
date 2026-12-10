---
type: Task
id: IV-27
title: Make tools/ci_watch.sh stop waiting for a fuzz run that paths-ignore skipped
brief: "a docs-only push (fuzz.yml paths-ignore) has no fuzz run: ci_watch waited 90 min for 1978854's"
pri: LATER
state: closed
deps: []
source: session 2026-12-02b
created: 2026-12-02
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Make tools/ci_watch.sh stop waiting for a fuzz run that paths-ignore skipped.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-07c (claude-code/claude-opus-5-5): 2026-12-07c: again on 4186590 (records-only push): fuzz skipped by paths-ignore, tools/ci_watch.sh waited until the harness's 2-hour background limit stopped it with no verdict; the watcher got the verdict from gh run list (ci 47795457605 success, no fuzz run).
- 2026-12-10b (claude-code/claude-sonnet-5-5): done in 7bcda2a with IV-43 (tools/ci_watch.sh + tests/test_ci_watch.py, 10 tests, sabotaged). Exit 3 when a wanted run never appeared. Left open for the owner's call on closing; paths-ignore vs fuzz.yml agreement test not added (minor).
- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-27: done in 7bcda2a with IV-43: ci_watch.sh knows fuzz.yml's paths-ignore and exits 3 when a wanted run never appeared; tests/test_ci_watch.py (10 tests, sabotaged), verified independently
  residual risk: RISK-7
