# context-engine feedback

Feedback on `context-engine` (the engine and its kit) from running it in this repo, for the
engine repo (`C:/Users/user/PycharmProjects/context-engine`) to pick up. One entry per item,
newest last; each says who raised it and when. Fixing an item happens in the engine repo; mark
it there, not by editing the entry here.

## 2026-12-07 · the harness stops a background command after 2 hours; the kit never says so

- **raised by:** the owner, 2026-12-07 (session 2026-12-07c), verbatim: "Also add this time limit to the
  context engine feedback". Written up by claude-code/claude-opus-5-5.
- **what happened:** Claude Code's Bash tool stops a `run_in_background` command when it reaches its
  `timeout`, and that timeout is capped at 7200000 ms (2 hours). This repo's full CORE-MATH check
  (`tools/coremath.py check --jobs 4`) was killed at that limit at 8600 of 8993 chunks (7181 s; 2930 s in
  October on a quieter laptop). The check cannot resume, so the whole run was lost. The same session's CI
  watcher also had its `tools/ci_watch.sh` stopped at its background limit before it printed a verdict.
- **what the kit could say:** nothing in the contract, `fan-out.md` or the watcher's instructions mentions
  the cap. A runbook line would cover it. A job that may run past 2 hours, or for an unknown time on a
  shared machine, is started detached (PowerShell `Start-Process -PassThru`, PID recorded, per this repo's
  "stop by the PID it had at launch" rule), and a separate bounded waiter is re-armed until the job exits.
  Better still, the job is split into resumable parts (this repo's IV-44).

## 2026-12-10 · `decision supersede` takes OLD then NEW; the plan wrote it the other way

- **raised by:** claude-code/claude-sonnet-5-5 (session 2026-12-10b, task IV-23).
- **what happened:** `decision supersede D-41 D-37` (a coordinator's plan wrote it so) marked D-41, the newer record,
  SUPERSEDED. The engine has no undo, so the two files were restored from git by hand and the op re-run as
  `D-37 D-41`; the wrong op line stays in `docs/ledger/ops.jsonl` (commit 44e1823).
- **what the engine could say:** `--help` is clear (`supersede OLD NEW`; the description's "NEW replaces OLD" puts
  NEW first, which is the likely trap). Refusing when OLD has the higher number, without a flag, would catch the usual
  slip; an undo op for a supersede would remove the need to restore by hand.

## 2026-12-12 · `record new decision --set tasks=X` accepts an id that is not a board item

- **raised by:** claude-code/claude-opus-5-5 (session 2026-12-12b).
- **what happened:** a shell line took the task id from `task new`'s output; `task new` was refused (brief over
  120 chars), so the line passed `--set tasks=refused`. `record new decision` stamped D-133 with `tasks: [refused]`
  and lint stays clean. `decision link` only adds, and no op removes a task link, so the stray entry stays.
- **what the engine could say:** refuse a `tasks=` value that is not an existing board id (as `decision link` could
  too); and an unlink op, so a wrong link can be removed without a hand edit.
