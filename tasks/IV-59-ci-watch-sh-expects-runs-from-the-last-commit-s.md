---
type: Task
id: IV-59
title: ci_watch.sh expects runs from the last commit's paths, not the pushed range
brief: '135de76: expected 1 run (fuzz paths-ignore matched a records-only tip) but fuzz ran and was awaited'
pri: LATER
state: closed
deps: []
source: session 2026-12-11a
created: 2026-12-11
moved: 2026-12-12b
updated: 2026-12-12b
closed: 2026-12-12b
status: deprecated
---

ci_watch.sh expects runs from the last commit's paths, not the pushed range.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-12a (claude-code/claude-opus-5-5): 2026-12-12, 308b638: with .github/dependabot.yml (IV-60) GitHub starts 'Dependabot Updates' runs on a push; ci_watch.sh counted them and kept printing '4 run(s) seen, 2 open' after ci and fuzz had finished, never exiting (.scratch/ci-watch/308b638.log). It should watch only this repo's workflows (ci, fuzz) by name.
- 2026-12-12b (claude-code/claude-opus-5-5): closed: 5fc7e1a: ci_watch counts only the watched sha's push/workflow_dispatch runs and diffs the pushed range; checked on 308b638 (old script hung)
  residual risk: RISK-19
- 2026-12-12b (claude-code/claude-opus-5-5): reopened: first real use on cf54a21: in-progress runs have conclusion "" (not null), jq's // fallback keeps it, mine()'s NF>=6 drops the line, so ci_watch exited 0 while fuzz still ran; stub tests emitted '-' so missed it
- 2026-12-12b (claude-code/claude-opus-5-5): closed: 1449ac9: an in-progress run's empty conclusion reads '-' (watch stays open); 5fc7e1a: runs filtered by head sha and push/workflow_dispatch event
  residual risk: RISK-21
