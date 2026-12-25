# Orientation note

LIVING. What is true now, the next session's first steps, and facts not derivable from the code
(FRAMEWORK §5.1). The board is `context-engine task list`; this note keeps no copy of it.

The banner is written at the first clean close by `context-engine banner set --seen none`,
which puts a `## Banner (<session key>)` section before this note's first section. Do not
write that heading by hand.

## Banner (2026-12-22a)

- The context-engine is adopted (`.context-engine/env`, pin `8e253bb`, framework 0.6): the board, the decisions and
  the session ledger go through it; the old board rows are IV-1 to IV-22, found by their old names too.
- 2.1.1 is on PyPI (2026-12-13). Session 2026-12-22a's work is on `master` since 2026-12-23 (`b8524f2`)
  and is not released: that waits for the owner's go. Every publish gets the D-93 installed trial.
- Session 2026-12-23c's work (IV-72, IV-81, IV-88, IV-90, IV-91, IV-95) is on `master` (D-167); the release of
  2.2.0 waits for the owner's go (D-158, D-159).
- IV-95 (approved in D-164): derivatives nest; built and verified.
- IV-96 (D-168): built and verified, on `master` (ASK-12).
- IV-97 (D-169, D-170): the Fable review of the library: built and verified, on `master`
  (ASK-12). 38 of 44 confirmed findings fixed, 6 left on purpose; ci and fuzz green at `198c6c1`,
  the full CORE-MATH check passed (2026-12-24, 0 mismatches). IV-98 came out of it.
- Release 2.2.0: the owner pushes the tag from their own machine, the cloud cannot.
- No decision awaits review: D-166 was accepted with that change (D-168).
- IV-93 (D-171) and the two derivative warnings (D-172; IV-98 closed, IV-92 keeps the real fix): built and verified,
  on `master` (ASK-16).
- Left on the board: IV-75 (NOW only because NOW holds one; item 1, D-26's), IV-94 (after 2.2.0), IV-21 (the gmpy2 3
  check only), IV-66, IV-92.
- ASK-15 / D-173 (the Fable behaviour review): IV-99 to IV-102, IV-104 (a regression on `master` since IV-87),
  IV-105 and the wide-`x` hull end of IV-75 are built and verified, on `master` since 2026-12-25 (ASK-16, used up).
  ci, macos and fuzz x10 were green at `a6f0374`. For 3.0: IV-103.
- 2.2.0 is ready to prepare and needs the owner's go; `CHANGELOG.md`'s Unreleased is written and checked. Before the
  tag: `tools/coremath.py check` (`elementary` changed since `4751a05`, warning names only).
- Owner's choices, not urgent: IV-106 (the solving double at an open end), IV-75 item 1 (D-26).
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
- CORE-MATH full check clean at `4751a05` (2026-12-24): 17959805 inputs, 3 directions, 0 mismatches, 5273 s; the
  evaluator has not changed since (`tools/coremath.py status`). Upstream is 283 commits past the pin.

## Release

- 2.1.1 is the newest on PyPI (2026-12-13). The next one carries everything under `## Unreleased` in
  `CHANGELOG.md`, the Python 3.12.5 minimum (IV-70) among it, and needs the owner's go; `docs/runbooks/release.md`.
- The scalar evaluator itself is unchanged since the last full CORE-MATH check (2026-12-12, `7baff96`, clean): one
  more `tools/coremath.py check` on the release commit is a safeguard; the owner decides.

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
