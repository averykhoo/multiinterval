---
type: Decision
id: D-157
title: To nearest, a reverse op's piece with one float and one exact end holds the solution at both
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-87]
decided: 2026-12-23
session: 2026-12-22a
body_sha: sha256:3d6c3318478e8a2fe7325d0781b995f39b0ed43e218b744bd2b475d796962072
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

To nearest, `sqr_rev`, `pown_rev`, `cosh_rev`, `sin_rev`, `cos_rev` and `tan_rev` of a `MultiInterval` piece with one float and one exact end hold the solution at each closed end, by the rule of D-155 item 1 (IV-87). The calls made in building it:

1. The functions and the reverse ops share one rule (`functions.reaching`), so a later change to D-155's rule changes both.
2. Whether a piece is mixed is asked of the operand's own piece, not of the part inside the function's image: an all-float piece that sin's exact 1 cuts stays all-float and keeps its old ends. A mixed piece that runs past ±1 has the exact 1 as its end, so a far-out hull of it can start one double earlier, which holds its true solution.
3. With an `x`, a float end's solution whose double lies outside `x` is not put back where that part of `x` already has a solution in the result (D-26, D-152 item 3). Unchanged.
4. A piece squeezed onto one double takes the exact type if either cut is exact, also an open one: `pown_rev([0.02040816326530612, 1/49), -2)` is the exact `[7]`, as `(1, 1.0000000000000002].sqrt()` is `[1]`. Unchanged; D-31 does not strictly cover an open exact end, and another rule would be for the whole library.
5. Cost: near ends take 14 to 36% longer, others about the same.

Left: IV-88 (a periodic hull far out, with several pieces). All-float, all-exact, outward and 1788 results are unchanged. Checked by a second agent with its own MPFR oracle: about 129,000 mixed calls, no closed end's solution lost but IV-88's. The agent's call.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** "Left: IV-88" is done: a periodic hull of a mixed c holds the solutions at the closed ends of x (IV-88, D-158, D-163).

- **2026-12-23c (claude-code/claude-opus-5-6):** IV-93 (D-171, 2026-12-24): 'all-float unchanged' no longer holds for the hulls of sin_rev, cos_rev and tan_rev: to nearest they hold each closed end of x that is a solution, with any c.

- **2026-12-23c (claude-code/claude-opus-5-6):** IV-104: by the same exception to D-155 item 1, a branch whose two solutions round onto one double holds it whatever the flags. So a narrow far x keeps the solutions that sin_rev, cos_rev and tan_rev had lost since IV-87. Item 3 is unchanged, and it can now apply where the newly held double is that part's solution: the double at an open end of x is then no longer added.
