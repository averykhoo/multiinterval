---
type: Task
id: IV-75
title: 'Reverse ops and atan2 to nearest: solutions beside an end of x, a one-double gap, a slow far x'
brief: small corners left by IV-74; item 1 would change D-26
pri: NOW
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-26a
updated: 2026-12-26a
status: deprecated
closed: 2026-12-26a
---

All to nearest, all there before IV-74, found while building and checking it (2026-12-22a).

1. A solution that rounds onto a double x does not hold is kept only when nothing else of that part of x is in the result (`reverse._keep_squeezed`, D-26). So a larger x can give a smaller answer: `sin_rev(0.5, M(10**20+1, 10**20+16383))` has 1e20 and the next double, `sin_rev(0.5, M(10**20, 10**20+16383))` only 1e20. Adding the double for every part repairs it but breaks five pins (`test_trig_rev_far_end_of_x[*-10**400-*]`, which want no `inf`): a change of D-26, not a bug fix.
2. The non-periodic reverse ops lose a solution beside an exact end of x that is not a double: by reading, `sqr_rev(2.0, x)` with exact ends tightly around sqrt 2 gives `{}`. Not reproduced.
3. `atan2` can show a gap of one double between a float pair and an exact pair of pieces: `{[-inf], (-1e300, inf]}` with an exact `(0, 2**1030)` has one at -pi/2 (the kind IV-72 fills for + - * /).
4. `sin_rev(0.5, M(0, 10**10000))` takes over 20 s, 10**3000 about 2.7 s: `_leap` searches that many branches.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): 2026-12-22: also cosh (and by the same argument sech) leaves the false gap IV-72 filled for even powers, mixed operands: comparing |x| would fix it the same way. Periodic functions, atan2 and pow_rev1/2 not looked at for it.
- 2026-12-22a (claude-code/claude-opus-5-6): items 2 to 4 are built, verified by another agent (PASS-WITH-NOTES) and merged, with cosh, sech, cos, sec and pow_rev1 besides (D-152). left: item 1, the owner's (D-26), and the gaps that turn on pi or an irrational power, which D-152 leaves on purpose
- 2026-12-23c (claude-code/claude-opus-5-6): 2026-12-23: the narrow form was not built with IV-88 (D-158 step 2): it did not follow easily. pown_rev(c, 2, x) with c = (1, 1.0000000000000002] and x = [1 + 1e-40, inf] shows it is not only periodic, and mul_rev and pow_rev keep no results per piece of c. A partial rule for periodic ops with a very far x would be cheap and would fix the 10**400 example (D-163 item 5).
- 2026-12-23c (claude-code/claude-opus-5-6): Seen in IV-97: over x wider than the branch limit (about 2008 branches) the hull of sin_rev, cos_rev and tan_rev takes the first branch met from each end; a neighbour can reach one double further, be closed there, or hold the exact 0 (type of the end). Below the limit the union of all branches has it right. A likely fix: the hull of the first and last five branches, cut to x.
- 2026-12-23c (claude-code/claude-opus-5-6): Items 2, 3 and 4 are done (checked 2026-12-24): sqr_rev(2.0, x) with exact ends around sqrt 2 gives [1.4142135623730951]; the atan2 gap is pinned gapless in tests/test_functions.py; sin_rev(0.5, M(0, 10**10000)) takes 0.27 s. The branch-limit hull note: 270 random calls, 0 mismatches. Left: item 1 only, which would change D-26.
- 2026-12-23c (claude-code/claude-opus-5-6): The wide-x note is done (2026-12-25): for a float c reaching 1 or -1 the far hull was open at a double a later branch holds; closed now, values unchanged; checked by another agent (0 of 55 left). Left: item 1 only (D-26).
- 2026-12-26a (claude-code/claude-opus-5-6): closed: Closed unchanged (D-174): items 2 to 4 done; item 1 loses no solution inside x, the double left out is one x excludes (2607 of 5215 solutions of the example round to it), and adding it always would put back ends x excludes. A larger x can still give fewer doubles.
  residual risk: none
