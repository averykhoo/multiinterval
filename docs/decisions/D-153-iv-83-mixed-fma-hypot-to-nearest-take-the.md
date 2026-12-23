---
type: Decision
id: D-153
title: 'IV-83: mixed fma, hypot, %, // to nearest take the outermost of the corners, each rounded by its own type'
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-83]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:c86bce481a6c64b7fb965cb4a108dc910c72508a35cd911e94ef53959b18e80e
accepted_by: claude-code/claude-opus-5-6
covered_by: D-164
---

With floats and exact numbers mixed, to nearest, each end of `fma`, `hypot`, `%`, `//` and `divmod` is the outermost of the corners, each rounded by its own type (IV-83). The calls made in building it:

1. Of equal ends closed wins, and the type is exact only if the end is the exact result's own number (D-31). An isolated point that exact ends give stays that number alone (D-150 item 2), so python's double of it can be missing.
2. `%` counts its closed exact corners as ends. This narrows item 3 of D-144: an exact end inside the exact result is an end again where the exact result's own end is a float that rounds inward past it. `[0.6, 3/5] % [-3, 3]` starts at `-12/5`, which is `3/5 % -3`; it started at `-2.4`.
3. `fma` with a `{0}` factor types the end by the float operand where the exact and the float call give the same value: `[0.2, 1] * 0 + [-4/5, 8]` starts at `-0.8` as an fma, since `fma(0.2, 0, -4/5)` alone is a float. `a * b + c` keeps `-4/5`.
4. `//` types an end by the exact quotient (D-134 item 3); past 2**53 the floors at closed ends count as ends too.
5. An exact dividend end below a divisor piece that runs to infinity stays exact (IV-69), for any such end, not only a point.
6. Cost: mixed `fma`, `hypot`, `//` and `cancel_*` are faster, mixed `%` takes 10 to 40% longer.

All-float, all-exact and outward results are unchanged. Checked by a second agent with its own exact oracle: about 96,000 mixed `fma` and `hypot` calls and 102,000 of `%`, `//` and `cancel_*`, no wrong end. The agent's call.
