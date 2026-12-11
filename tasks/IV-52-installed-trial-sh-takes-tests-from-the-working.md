---
type: Task
id: IV-52
title: 'installed_trial.sh takes tests from the working tree: refuse a dirty tree or take a ref'
brief: "found in the 2.0.0 trial: another session's uncommitted edits made the trial stall; it passed from git archive v2.0.0"
pri: LATER
state: closed
deps: []
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-11a
updated: 2026-12-11a
status: deprecated
closed: 2026-12-11a
---

installed_trial.sh takes tests from the working tree: refuse a dirty tree or take a ref.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11a (claude-code/claude-opus-5-5): closed: installed_trial.sh takes tests/, README, pyproject, tools/coremath.py and tools/ci_watch.sh from git archive <ref> (MI_TRIAL_REF, else tag v<installed version>, else HEAD), never the working tree; import must resolve to site-packages (exit 3, checked before pytest); MI_TRIAL_DRY_RUN=1; set -u -o pipefail; test_typed checks py.typed on the installed package. e05c08e. PROVISIONAL (agent call, fable-recs 2026-12-11 item 4). Verified independently twice (.scratch/board-2026-12-11/verify-IV-52.md). Owner, optional: CLAUDE.md § publish could add '(its tests come from the tag v<version> by git archive; MI_TRIAL_REF overrides)'.
  residual risk: RISK-14
