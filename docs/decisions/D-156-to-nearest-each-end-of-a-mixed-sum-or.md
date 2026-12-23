---
type: Decision
id: D-156
title: To nearest, each end of a mixed sum or difference is the outermost corner of its own piece
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-84]
decided: 2026-12-23
session: 2026-12-22a
body_sha: sha256:5709238c76ed8c7f5c7721be5ab65717244923cd0bf5693e67cc5ddaf9751ecd
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

With floats and exact numbers mixed, to nearest, each end of `+`, `-` and `expand` is the outermost of the corners, each rounded by its own type, as D-153 has it for `fma` and `hypot` (IV-84). The calls made in building it:

1. A corner counts only for the piece its own box lies in, and only at its own side of it: a start is no end. So a number the exact result leaves out between two pieces stays out, unless a float end rounds past it: `{[-8/5, -3/5), [0.0, 3.0]} + (8/5, 11/5]` is `(0, 8/5) | (1.6, 5.2]`. This also repairs `fma` and `hypot`; the gap `fma` filled was in the code since before IV-84.
2. `expand` takes the outermost of its two closed ends. Where a float distance overflows, `[0, 1.0].expand(10**400)` is `[-inf, inf]`; decorated results that overflow go from `com` to `dac`.
3. For `+` and `-` an open corner inside a box does not count; for `fma` it does. So `a + b` and `a.fma(1, b)` can differ in an end.
4. An end that was closed only because a large float absorbed the other operand is open: `[-1e23, 0] + (30, 1e22)`. All-float operands keep the old flag.
5. A float end that rounds onto another piece's exact end is a float (D-31).
6. `%` types differently: an end that is a number of the exact result is exact (D-150), across pieces too, so in `{[1, 6/5), (6.0, 7]} % 24/5` the second piece starts at the exact 6/5. Left as it is.
7. Cost: mixed `+` and `-` take a third to a half of the time, up to 1.8 times as long where a float and an exact end lie within a rounding of each other; mixed `expand` 1.1 to 1.5 times as long, up to 2.6 there; mixed `fma` 10 to 20% more than after IV-83, still under half of the time before it.

Known and left: `[0].fma([-inf] | [0.0], 0)` is the exact `[0]`, though only `0 * 0.0` gives it.

All-float, all-exact and outward results are unchanged. Checked by a second agent with its own exact oracle: 122,000 calls of `+`, `-` and `expand`, 230,000 of `fma`, 180,000 of `hypot`, more than half with such a gap, no wrong end but the one above. The agent's call.
