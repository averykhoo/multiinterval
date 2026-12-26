# Rerank proposal, step 1 (ranking agent, session 2026-12-23b)

The charter has no "Next milestone" and no "Last rerank:" line, and its goals are G-1..G-6 (not GOAL-n): reasons cite G-n only.
Rerank is due: NEXT is empty. No item is on HOLD. Items have no open deps recorded.

| Item | Verdict | Tier now -> proposed | Buildable now without the owner | Reason |
|---|---|---|---|---|
| IV-88 | promote | LATER -> NOW | yes | G-1: a closed end's solution is left out; the only item with nothing to ask |
| IV-72 | demote | NOW -> NEXT (first) | no | G-1, the largest hole left (loses 0.0 + 1.0), but only the owner-gated all-float part remains |
| IV-81 | promote | LATER -> NEXT (second) | no | G-1: cos of a mixed piece omits the value at a closed end; fix tried, waits on D-116 |
| IV-75 | keep | LATER | no | G-1, weakly: only item 1 left, recommended answer is to leave D-26 as is |
| IV-15 | keep | LATER | output form no; proved-box split yes, but no natural case found | G-2, weakly (test coverage of proofs); the output form is presentation and serves no goal directly |
| IV-21 | keep | LATER | deferred by the owner (D-128) | G-4: same doubles on every backend build; its speed re-measure serves no goal |
| IV-66 | keep | SOMEDAY | not wanted until its trigger (a user profile) | FLAG: speed only, serves no goal |

No drops recommended. NOW 1, NEXT 2.

Checks (2026-12-23, working tree at 834533c):
- IV-88 repro still live. Prototype (monkeypatched, union of the first three branches in walk) repairs it. The item's open question,
  flags of all-float operands: 0 changes in 1418 random all-float calls, 0 in 7500 calls over float/exact c with every x and float c with exact/mixed x.
  Mixed c (random, |x| 1e15.5..1e18): changed 28 of 1500 (float x) and 41 of 1477 (exact x); mixed x not finished, stopped.
  Wider than the item says: ONE piece of c is enough, and a closed float end or interior values can be lost. Two changed cases checked, both real losses:
  sin_rev((-41177544417338073253631583408267/41943040000000000000000000000000, 0.8677429623035371),
  (-1.789153555724227e+17, -1.7891535316976224e+17]) excludes x's own closed end, whose sin is -0.506..; the all-float c includes it.
  Needs still: tests, own oracle, CHANGELOG's named limit removed.
- IV-81's three repros still live.
- IV-72's own + repro is fixed; the all-float % one is live, and + has an all-float one:
  (-1e-20, 1.0) + {0.0, 1.0} = { (-1e-20, 1.0), (1.0, 2.0) }, without 1.0 though 0.0 + 1.0 is 1.0.
- D-134 item 1 (all-float unchanged) is an agent's PROVISIONAL call; D-26 and D-116 are the owner's own.
