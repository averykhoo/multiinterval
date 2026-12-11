---
type: Task
id: IV-59
title: ci_watch.sh expects runs from the last commit's paths, not the pushed range
brief: '135de76: expected 1 run (fuzz paths-ignore matched a records-only tip) but fuzz ran and was awaited'
pri: LATER
state: open
deps: []
source: session 2026-12-11a
created: 2026-12-11
moved: 2026-12-11a
updated: 2026-12-12a
---

ci_watch.sh expects runs from the last commit's paths, not the pushed range.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-12a (claude-code/claude-opus-5-5): 2026-12-12, 308b638: with .github/dependabot.yml (IV-60) GitHub starts 'Dependabot Updates' runs on a push; ci_watch.sh counted them and kept printing '4 run(s) seen, 2 open' after ci and fuzz had finished, never exiting (.scratch/ci-watch/308b638.log). It should watch only this repo's workflows (ci, fuzz) by name.
