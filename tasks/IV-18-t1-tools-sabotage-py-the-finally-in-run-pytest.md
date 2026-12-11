---
type: Task
id: IV-18
title: 'T1 (tools/sabotage.py): the finally in Run.pytest and the linux kill paths are untested'
brief: The linux kill paths ran but were not sabotaged; on macOS stop trusts the PID alone
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-11a
updated: 2026-12-11a
aliases: [T1]
status: deprecated
closed: 2026-12-11a
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 10 of 14. Source tag: T1 (`tools/sabotage.py`). The bullet below is verbatim.

* T1 (`tools/sabotage.py`): the `finally` in `Run.pytest` that kills the child when the wait itself is
  interrupted is untested; the linux kill paths ran but were not sabotaged; on macOS `stop` trusts the PID
  alone (no creation time)

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): Committed bf2f6e6: 14 tests (Run.pytest finally, kill_tree posix/windows, process_token). Left: item (3), macOS fallback for process_token (ps -o lstart= -p PID), unbuilt; needs a build tested by monkeypatching subprocess.run. Notes in .scratch/backlog-2026-12-10/build-IV-18.md.
- 2026-12-11a (claude-code/claude-sonnet): agent call, PROVISIONAL, follows fable's recommendation of 2026-12-11 (fable-recs.md item 10; owner has not reviewed): no macOS fallback for process_token; developer tooling, nobody here runs macOS; revisit if IV-26 puts macOS in CI and a test needs it. Nothing else open.
- 2026-12-11a (claude-code/claude-sonnet): closed: IV-18: no macOS process_token fallback (agent call, PROVISIONAL, fable-recs 2026-12-11); tests done in bf2f6e6
  residual risk: RISK-10
