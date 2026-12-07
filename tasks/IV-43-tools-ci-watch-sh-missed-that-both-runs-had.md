---
type: Task
id: IV-43
title: tools/ci_watch.sh missed that both runs had finished on 2839798
brief: Suspect gh calls failing silently under 2>/dev/null; see it fail before trusting a fix
pri: LATER
state: open
deps: []
source: session 2026-12-07b
created: 2026-12-07
moved: 2026-12-07b
updated: 2026-12-07b
---

tools/ci_watch.sh missed that both runs had finished on 2839798.

Seen 2026-12-07 (session 2026-12-07b). CI for 2839798 finished green: ci was run 47769340780 (about 15:38) and fuzz was run 47769340802. `tools/ci_watch.sh` printed nothing until about 17:40, long after both runs had finished. The watcher took the verdicts from a direct `gh run list` instead. Suspected cause, not proven: the script's `gh` calls fail silently under `2>/dev/null`, possibly because the token isn't in its environment. The watcher's notes are in `.scratch/ci-watch/28397982.md`.

## Traps

## Read first
tools/ci_watch.sh

## Log
