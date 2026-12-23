---
type: Decision
id: D-152
title: Reverse ops keep the double a solution rounds to; false gaps are closed where the absolute value decides
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-75]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:c011fee1e94a81a5e1be49f3425e90030ddde459a095d2e5092ddc758ffa22c5
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

to nearest, with floats and exact numbers mixed, the reverse ops keep the double a solution rounds to, and the
functions that are not one-to-one lose their false one-double gaps where `|x|` decides them (IV-75, items 2 to 4,
following D-150). the calls made on the way, for the owner's review:

1. **a comparison that runs out of its work budget counts as "no solution", without a warning.** it needs ends of
   some 10,000 digits placed next to an irrational solution; the result is then `{}`, as before this task. such calls
   can take up to about 17 s (they were a few ms, and wrong).
2. **false gaps that turn on pi or on an irrational power are left**: pieces a period apart in the periodic functions,
   a piece of `sec` that holds a pole, `pow_rev2`, irrational powers in `pow` and `pow_rev1`. each needs a proof that
   two irrational ends touch, for a gap one double wide.
3. **item 1 (D-26: a second solution in a part of x that already has one in the result) is not done**: it would change
   an owner decision. it now applies to these ops as well.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** item 1: such a call now gives a `PrecisionLimitWarning` naming the op, unless something else proves a solution; its result is unchanged (IV-91, D-159).
