- The context-engine is adopted (`.context-engine/env`, pin `8e253bb`, framework 0.6): the board, the decisions and
  the session ledger go through it; the old board rows are IV-1 to IV-22, found by their old names too.
- 2.1.1 is on PyPI (2026-12-13). Session 2026-12-22a's work is on `claude/ecstatic-euler-uypenz`, not on `master`
  and not released: both wait for the owner's go. Every publish gets the D-93 installed trial.
- Decisions D-148 to D-157 are PROVISIONAL and wait for the owner's review.
- What is left on the board mostly waits for an owner's decision: IV-72 (all-float results), IV-75 item 1 (D-26),
  IV-81 (D-116), IV-15's output form, IV-21 (deferred, D-128). IV-88 can be built as it is.
- CI runs the whole gate and the fuzz on a work branch; locally run only the touched tests, lint and the engine's
  lint (D-146).
- Owed to the owner: ASK-26 in context-engine (delete or keep the `intervals-ce-cutover` worktree, the
  rehearsal and the backup).
