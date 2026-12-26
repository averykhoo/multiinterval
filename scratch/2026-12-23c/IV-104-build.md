# IV-104 build notes (worktree agent-a9a7de8991ce1533b, base 32074b4)

## root cause
`functions.reaching` (IV-85, used by reverse ops since IV-87 / 304a68f): when the float end's nearest double r equals the
exact end's directed enclosure end (both solutions inside one gap), the pre-IV-87 `_settled` closed the point [r]; reaching
replaced it by the open (D, U) or (r, U). Narrow far x: whole branches squeeze like this, so only open gaps were left.
Same in forward functions of a mixed piece.

## fix
In `reaching`: where both ends round to nearest onto r and the piece has r at an open end, close it (the all-float rule, D-26).

## tests that had to change (the coordinator should confirm)
The D-155 / D-157 pins and MPFR oracles said "an open float end stays open" even where both ends round onto one double.
That contradicts IV-104's requirement. Changed: the oracle `_expected` / `_check_ends` gained the squeeze clause; two
pinned examples (sqrt and sqr_rev of [49/5, 9.8)) flip `(` to `[`.
Rejected: hold only strictly solving doubles (still fails the oracle, e.g. sqr_rev (71.99999999999999, 72]); hold only
where |x| >= 2^54 (fits the gap in the old tests, not a rule); close only where the old directed values coincide
(2.1.1 exactly; less than the all-float rule, breaks the same pins).

## counts (MPFR 500 bits; scripts in the session scratchpad: oracle.py, narrow.py, fwd.py)
random reverse calls, 1420: lose a true solution 2.1.1 61 (74 doubles), 32074b4 64 (85), fix 48 (55)
narrow far sin/cos/tan, mixed/all c, 563: 2.1.1 16 (20), 32074b4 34 (56), fix 3 (3)
all remaining losses are at an open end that rounded onto the solution (all-float c: 74 of 1268 calls; all-exact 0 of 1400)
held by 32074b4 and not by the fix: 0. held by 2.1.1 and not by the fix: 0 true solutions; 1 non-solution double (narrow
run seed 353, -8192300229391533.0: 2.1.1 had added it through `_keep_squeezed`).
forward, 6000 mixed adversarial: squeezed pieces not holding their double 2.1.1 680, 32074b4 891, fix 20 (all reciprocal,
which does not use `reaching`); 773 results differ from 32074b4, all by holding more.
identical to 32074b4: outward (500 reverse, 4000 forward), all-float (700, 4000), all-exact (700, 4000).
speed: same within noise.

## runs
touched files and neighbours 1189 passed; lint green. sabotage: old functions.py -> 93 failed; closing line dropped -> 95 failed.
fuzz x10 on the two oracle files: 299 passed. committed a99ea07 by plain `git commit -o` (context-engine commit
refuses a detached HEAD); no ops lines to carry.
