# Orientation note

LIVING. What is true now, the next session's first steps, and facts not derivable from the code
(FRAMEWORK §5.1). The board is `context-engine task list`; this note keeps no copy of it.

The banner is written at the first clean close by `context-engine banner set --seen none`,
which puts a `## Banner (<session key>)` section before this note's first section. Do not
write that heading by hand.

## Banner (2026-12-09a)

- The context-engine is adopted and merged: `master` was fast-forwarded from `fa4cf12` to `ce-cutover` (`8f1cbab`)
  on the owner's go (context-engine DEC-147). The board, the decisions and the session ledger go through
  `context-engine` (`.context-engine/env`, pin `8e253bb` since 2026-12-03g (OKF v0.3), framework 0.6; was `39edf65`).
- Orient at session start, the procedure skills, the MCP server and the default subagent type come from the
  context-engine Claude Code plugin, installed at local scope (2026-11-27a, context-engine CE-263);
  `.claude/settings.local.json` holds no orient hook of its own any more.
- The old board rows and still-owed bullets are IV-1..IV-22, found by their old names too (`task show
  from-cuts-reason`).
- 2.0.0rc2 is on PyPI (2026-12-09, tag `v2.0.0rc2` at `8aa5707`; rc1 2026-12-03 at `bcd9ded`); 2.0.0
  is IV-8. Every publish gets the D-93
  installed trial (`tools/installed_trial.sh`, CLAUDE.md § publish).
- Owed to the owner: ASK-26 in context-engine (delete or keep the `intervals-ce-cutover` worktree, the
  rehearsal and the backup).

## Next session

- Take NOW from `context-engine task list`; a task the owner assigns overrides the ranking. The old board
  rows keep their names: `context-engine task show x2-cosh-zero` resolves the alias (so do `H1` and `T1`).
- Rules for gate, commit, push and CORE-MATH are `CLAUDE.md`'s. Before a commit, `tools/gate.py status
  --require commit`; before a push, `tools/prepush.sh` and a CI watcher after it.

## Pushed state (2026-12-23; `git log origin/master..origin/claude/ecstatic-euler-uypenz` regenerates it)

- `origin/master` is `de52378` (2026-12-14). All work of session 2026-12-22a is on the branch
  `claude/ecstatic-euler-uypenz`, about 100 commits ahead, not merged: `master` needs the owner's go.
- The branch's code is that of `616a6d6`; CI's runs on it say whether ci and fuzz x10 are green
  (`tools/ci_watch.sh 616a6d6`). Later commits hold records only.
- A macOS job on 3.14 or 3.12 that ends with 0 steps got no runner; it says nothing about the code (D-148).
- On the owner's machine, to delete or keep (context-engine ASK-26): the worktree `intervals-ce-cutover` (branch
  `ce-cutover`), `C:/Users/user/ce11-rehearsal` and the backup `C:/Users/user/intervals-backup-2026-11-02`.

## Verified figures (dated; re-measure rather than difference)

- Gate on `8f1cbab` (2026-11-03): 27798 + 7188 passed (`tools/gate.py status` says what is green now). The fuzz
  and gate:gmpy2 phases run on 8 pytest-xdist workers (D34); prepush takes about 30 min.
- CORE-MATH full check clean at `7baff96` (2026-12-12): 17959805 inputs, 3 directions, 0 mismatches, 4458 s; the
  scalar evaluator has changed since (`tools/coremath.py status`).

## Release

- 2.1.1 is the newest on PyPI (2026-12-13). The next one carries everything under `## Unreleased` in
  `CHANGELOG.md`, the Python 3.12.5 minimum (IV-70) among it, and needs the owner's go; `docs/runbooks/release.md`.
- The scalar evaluator changed since the last full CORE-MATH check (2026-12-12, `7baff96`, clean): the owner
  decides whether `tools/coremath.py check` runs first.

## Where things live

- Decisions: `docs/decisions/` (records); the pre-import log `docs/decisions.md` stays as the frozen original that
  the README and the code cite by heading. Records of finished work: `docs/records.md`. The v2 plans:
  `docs/archive/v2/`.
- Owner questions Q1-Q27 are all answered (D-n records); their wordings are in git history and, for Q9-Q20, in
  `references/owner-questions-2026-10-03/`. New questions are `ASK-n` on the board.
- Session history: the engine ledger `docs/ledger/session-log.md` from the adoption on; `docs/session-log.md`
  holds the entries of 2026-09-25..2026-10-05 and the banner, rows and bullets retired from the old handoff on
  2026-10-08; the eight newest entries (2026-10-05..2026-10-08, with their commit ids) are only in the archived
  old handoff, `docs/archive/HANDOFF.md`.
- The old handoff, archived whole (its banner, ranked table, still-owed bullets and rotation rules):
  `docs/archive/HANDOFF.md`. Its table rows and bullets are board items IV-1..IV-22; each cites its source row.
