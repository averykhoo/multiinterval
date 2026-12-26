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
