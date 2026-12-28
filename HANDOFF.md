# Orientation note

LIVING. What is true now, the next session's first steps, and facts not derivable from the code
(FRAMEWORK §5.1). The board is `context-engine task list`; this note keeps no copy of it.

The banner is written at the first clean close by `context-engine banner set --seen none`,
which puts a `## Banner (<session key>)` section before this note's first section. Do not
write that heading by hand.

## Banner (2026-12-27d)

- The context-engine is adopted (`.context-engine/env`, pin `8e253bb`, framework 0.6): the board, the decisions and
  the session ledger go through it; the old board rows are IV-1 to IV-22, found by their old names too.
- 2.3.0 is live on PyPI (2026-12-27, tag `v2.3.0` at `f5f6181`) and trialled:
  `docs/evidence/IV-113-release-2.3.0-2026-12-27.md`. It holds IV-106 (D-175) and IV-109 (D-176).
- 2.4.0 is on `master` at `fa37b48`, all green, not published: the desktop session "Interval helper" waits for the
  owner's word to push the tag `v2.4.0` there (D-183); then the trials. It holds IV-115 (D-177), IV-112
  (speed of open ends), IV-110 and IV-117 (short README, the guide in `docs/guide/`, `help()` texts, `llms.txt`;
  D-178, D-179), IV-119 (a crash in third derivatives), IV-118 (newton's tidied, better proved results; D-181) and
  IV-121 (`math.inf` for the time sets' ends, D-182): `docs/evidence/IV-116-release-2.4.0-2026-12-27.md`.
- Won't do (D-174): IV-103 (`MultiInterval(1) == 1` stays False); IV-75 and IV-107 closed unchanged.
- The cloud cannot push a tag or delete a branch (403): the owner's desktop session does.
- The pinned CORE-MATH files are also in this repo's GitHub release `coremath-284b3b0`, for when gitlab.inria.fr is
  down.
- CI runs the whole gate and the fuzz on a work branch; locally run only the touched tests, lint and the engine's
  lint (D-146).
- Owed to the owner: ASK-26 in context-engine (delete or keep the `intervals-ce-cutover` worktree, the
  rehearsal and the backup).

## Next session

- Take NOW from `context-engine task list`; a task the owner assigns overrides the ranking. The old board
  rows keep their names: `context-engine task show x2-cosh-zero` resolves the alias (so do `H1` and `T1`).
- Rules for gate, commit, push and CORE-MATH are `CLAUDE.md`'s. Before a commit, `tools/gate.py status
  --require commit`; before a push, `tools/prepush.sh` and a CI watcher after it.

## Pushed state (2026-12-26; `git log origin/master..origin/claude/intelligent-ritchie-rlqc0v` regenerates it)

- The work branch is `claude/intelligent-ritchie-rlqc0v` since 2026-12-26. It holds all of
  `claude/ecstatic-euler-uypenz` (last commit `7bf8ed3`, its ci green), deleted on the owner's word;
  older records that name that branch mean this history. `archive/cloud-2026-12-26` is kept: the only copy of 409
  scratch notes and scripts and of 48 agent draft commits; never to be merged. The cloud cannot delete a branch (403).

- `master` was fast-forwarded to `20b9576` on 2026-12-27 on the owner's go (ASK-21): IV-110. on the branch, for that
  code: fuzz x10 52087729579 and ci 52087764671 green. 2.4.0 (IV-116) is being prepared on the branch.
- `master` was fast-forwarded to `4a58ba2` on 2026-12-27 on the owner's go: IV-115 (D-177) and IV-112, in `CHANGELOG.md`
  under Unreleased, in no release yet. on the branch, for that code: fuzz x10 52064179553, macos 52064179556 and ci
  52064439677 green. its fuzz run at `f5f6181` (52040615306) is red: IV-115, corrected here.
- `master` was fast-forwarded to `f5f6181` on 2026-12-27 on the owner's go: 2.3.0. its fuzz run at `a0ff6c6` is red: a
  wrong test oracle, corrected in 2.3.0 (the evidence doc above).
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
- CORE-MATH full check clean at `25dc7ac` (IV-112; 2026-12-27): 17959805 inputs, 3 directions,
  0 mismatches, 2450 s at 3 jobs (`tools/coremath.py status`). where gitlab.inria.fr is down, unpack the archive of this
  repo's GitHub release `coremath-284b3b0` into `.scratch/coremath-cache/`.

## Release

- 2.2.0 is on PyPI (2026-12-26, tag `v2.2.0` at `9f09e2a`, IV-108): the installed trial and the fresh-user trial are
  in `docs/evidence/IV-108-release-2.2.0-2026-12-26.md`. The cloud cannot push a tag: the owner's desktop did.
- 2.3.0 is on PyPI (2026-12-27, tag `v2.3.0` at `f5f6181`, IV-113): IV-106 (D-175) and IV-109 (D-176). its checks and
  both trials: `docs/evidence/IV-113-release-2.3.0-2026-12-27.md`.

## Where things live

- Decisions: `docs/decisions/` (records); the pre-import log `docs/decisions.md` stays as the frozen original that
  CONTRIBUTING.md and the code cite by heading. Records of finished work: `docs/records.md`. The v2 plans:
  `docs/archive/v2/`.
- Owner questions Q1-Q27 are all answered (D-n records); their wordings are in git history and, for Q9-Q20, in
  `references/owner-questions-2026-10-03/`. New questions are `ASK-n` on the board.
- Session history: the engine ledger `docs/ledger/session-log.md` from the adoption on; `docs/session-log.md`
  holds the entries of 2026-09-25..2026-10-05 and the banner, rows and bullets retired from the old handoff on
  2026-10-08; the eight newest entries (2026-10-05..2026-10-08, with their commit ids) are only in the archived
  old handoff, `docs/archive/HANDOFF.md`.
- The old handoff, archived whole (its banner, ranked table, still-owed bullets and rotation rules):
  `docs/archive/HANDOFF.md`. Its table rows and bullets are board items IV-1..IV-22; each cites its source row.
