---
type: Task
id: IV-11
title: Run ledger knows local runs only; count floors are recorded, not enforced
brief: A push whose src is unchanged since origin/master trusts master's fuzz run was green on CI; it does not check
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-11a
updated: 2026-12-11a
status: deprecated
closed: 2026-12-11a
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 3 of 14. Source tag: none (an untagged bullet). The bullet below is verbatim.

* the run ledger (2026-10-01) knows local runs only: a push whose src is unchanged since `origin/master`
  trusts that master's fuzz run was green on CI (every push is watched to the end), it does not check.
  count floors (zanzibar's `MIN_TESTS_ALL`) are recorded in each row, not enforced: a gate that
  collected fewer tests would still read green

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): Half A committed: count floor in tools/gate.py (FLOOR_RATIO 0.95, GATE_ALLOW_FEWER=1 override). Left for owner, half B: should the ledger verify origin/master's GitHub CI result (gh, network, credential) or keep trusting watched pushes. Task stays open.
- 2026-12-11a (claude-code/claude-sonnet): agent call, PROVISIONAL, follows fable's recommendation of 2026-12-11 (fable-recs.md item 5; owner has not reviewed): half B, keep trusting watched pushes (push rule: a session watches every run, procedure step 4 re-checks at session start); no gh call in gate.py status. Cheap local form if wanted later: ci_watch.sh writes its verdict as a ledger row. Half A done (50bd41f). Nothing else open.
- 2026-12-11a (claude-code/claude-sonnet): closed: IV-11: half B decided, keep trusting watched pushes, no gh call in gate.py (agent call, PROVISIONAL, fable-recs 2026-12-11); half A done in 50bd41f
  residual risk: RISK-11
