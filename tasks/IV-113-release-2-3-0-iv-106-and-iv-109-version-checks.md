---
type: Task
id: IV-113
title: 'Release 2.3.0: IV-106 and IV-109; version, checks, tag, then the installed trial'
brief: master, the tag and PyPI wait for the owner's go
pri: NOW
state: closed
deps: []
source: session 2026-12-26e
created: 2026-12-26
moved: 2026-12-26e
updated: 2026-12-26e
status: deprecated
closed: 2026-12-26e
---

Release 2.3.0: IV-106 and IV-109; version, checks, tag, then the installed trial.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-26e (claude-code/claude-opus-5-6): Checks before the tag: docs/evidence/IV-113-release-2.3.0-2026-12-27.md. master's red fuzz (a0ff6c6) is a wrong test oracle, corrected in d09eff1. Worth pinning that sin_rev case as an example with the next code change.
- 2026-12-26e (claude-code/claude-opus-5-6): Owner, 2026-12-27, asked about the CORE-MATH check and the release (master, then the tag v2.3.0 from the desktop, which publishes to PyPI): "Yes test everything then push to master then release".
- 2026-12-26e (claude-code/claude-opus-5-6): closed: 2.3.0 is on PyPI (tag v2.3.0 at f5f6181); installed trial 38234 passed, 0 failed; fresh-user trial: nothing broken
  residual risk: none
