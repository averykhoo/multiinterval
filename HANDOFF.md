# Orientation note

LIVING. What is true now, the next session's first steps, and facts not derivable from the code
(FRAMEWORK §5.1). The board is `context-engine task list`; this note keeps no copy of it.

The banner is written at the first clean close by `context-engine banner set --seen none`,
which puts a `## Banner (<session key>)` section before this note's first section. Do not
write that heading by hand.

## Banner (2026-12-26a)

- The context-engine is adopted (`.context-engine/env`, pin `8e253bb`, framework 0.6): the board, the decisions and
  the session ledger go through it; the old board rows are IV-1 to IV-22, found by their old names too.
- 2.2.0 is prepared and on `master` at `9f09e2a` (2026-12-26, ASK-19, used up): CORE-MATH clean, ci, fuzz x10, docs
  and macos results in the last close. The owner pushes the tag `v2.2.0` on that commit from their own machine, the
  cloud cannot. Until `publish.yml` has run, 2.1.1 is the newest on PyPI.
- Once 2.2.0 is live: the installed trial (D-93), then close IV-108.
- Next: IV-106 for 2.3.0 (D-175): to nearest, close an open end when its double is in the exact set.
- Won't do (D-174): IV-103 (`MultiInterval(1) == 1` stays False); IV-75 and IV-107 closed unchanged.
- Left on the board: IV-21 (the gmpy2 3 check only), IV-66, IV-92.
- CI runs the whole gate and the fuzz on a work branch; locally run only the touched tests, lint and the engine's
  lint (D-146).
- Owed to the owner: ASK-26 in context-engine (delete or keep the `intervals-ce-cutover` worktree, the
  rehearsal and the backup).

## Next session

- Take NOW from `context-engine task list`; a task the owner assigns overrides the ranking. The old board
  rows keep their names: `context-engine task show x2-cosh-zero` resolves the alias (so do `H1` and `T1`).
- Rules for gate, commit, push and CORE-MATH are `CLAUDE.md`'s. Before a commit, `tools/gate.py status
  --require commit`; before a push, `tools/prepush.sh` and a CI watcher after it.

## Pushed state (2026-12-24; `git log origin/master..origin/claude/ecstatic-euler-uypenz` regenerates it)

- `master` was fast-forwarded from `b617cc7` to the branch on 2026-12-24 on the owner's go (ASK-12): IV-96 and IV-97.
  ci and fuzz x10 were green on the branch for that code (`198c6c1`).
- `master` up to `9e4d0cc` (all its runs green) holds all work up to session 2026-12-23b: session 2026-12-22a's
  (`b8524f2`) and IV-89's test fix
  (`c097878`), both merged on the owner's go. ci, macos and fuzz x10 were green on the branch for that code (`5cad008`).
  `b8524f2` itself is red in `fuzz` (IV-89, a wrong test oracle). See `master`'s own runs with `tools/ci_watch.sh`.
- A macOS job on 3.14 or 3.12 that ends with 0 steps got no runner; it says nothing about the code (D-148).
- On the owner's machine, to delete or keep (context-engine ASK-26): the worktree `intervals-ce-cutover` (branch
  `ce-cutover`), `C:/Users/user/ce11-rehearsal` and the backup `C:/Users/user/intervals-backup-2026-11-02`.

## Verified figures (dated; re-measure rather than difference)

- Gate on `8f1cbab` (2026-11-03): 27798 + 7188 passed (`tools/gate.py status` says what is green now). The fuzz
  and gate:gmpy2 phases run on 8 pytest-xdist workers (D34); prepush takes about 30 min.
- CORE-MATH full check clean at `20ad57a`, the 2.2.0 release code (2026-12-26): 17959805 inputs, 3 directions,
  0 mismatches, 2606 s at 3 jobs (`tools/coremath.py status`).

## Release

- 2.2.0 is prepared (2026-12-26, IV-108; go: ASK-19): the version, the changelog and the package contents are done.
  The owner pushes the tag `v2.2.0` from their own machine (the cloud cannot), and `publish.yml` uploads it. Until
  then 2.1.1 (2026-12-13) is the newest on PyPI.
- After it is live: the installed trial (D-93), `docs/runbooks/release.md`. Then IV-106 is 2.3.0's main change (D-175).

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
