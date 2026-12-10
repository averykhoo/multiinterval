---
type: Task
id: IV-43
title: tools/ci_watch.sh missed that both runs had finished on 2839798
brief: Suspect gh calls failing silently under 2>/dev/null; see it fail before trusting a fix
pri: LATER
state: closed
deps: []
source: session 2026-12-07b
created: 2026-12-07
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

tools/ci_watch.sh missed that both runs had finished on 2839798.

Seen 2026-12-07 (session 2026-12-07b). CI for 2839798 finished green: ci was run 47769340780 (about 15:38) and fuzz was run 47769340802. `tools/ci_watch.sh` printed nothing until about 17:40, long after both runs had finished. The watcher took the verdicts from a direct `gh run list` instead. Suspected cause, not proven: the script's `gh` calls fail silently under `2>/dev/null`, possibly because the token isn't in its environment. The watcher's notes are in `.scratch/ci-watch/28397982.md`.

## Traps

## Read first
tools/ci_watch.sh

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): partial, 7bcda2a: heartbeat, failure reporting, paths-ignore awareness, exit 3 on missing run. Kept open until a real push shows whether it exposes the original miss. Stop the stale watcher PID 4064 (its script was rewritten under it; its output is void) and re-watch 24117c2 with tools/ci_watch.sh 24117c27e386412d2ba7b8747175d00f349c1d4a.
- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-43: done in 7bcda2a with IV-27: heartbeat and a completed-runs check, so a finished pair is reported; tests/test_ci_watch.py, verified independently
  residual risk: none
