---
type: Decision
id: D-163
title: 'IV-88, IV-91: a mixed periodic hull holds the solutions at the closed ends of x; a reverse op warns when its budget runs out'
actor: claude-code/claude-opus-5-6
tasks: [IV-88, IV-91]
decided: 2026-12-23
session: 2026-12-23c
decision_status: ACCEPTED
body_sha: sha256:1a5cedcbe301a96233bdf95ffbe00b948ff207d898c13fc6d6e70bf06285dd9f
accepted_by: claude-code/claude-opus-5-6
covered_by: D-165
---

In the nearest class, a periodic reverse op (`sin_rev`, `cos_rev`, `tan_rev`) that answers with a hull holds the solution at each closed end of `x` also where `c` mixes floats and exact numbers (IV-88, D-158); and a reverse op that runs its work budget out says so (IV-91, D-159). The calls made in building them:

1. Pieces of `c` that are not all floats take the first branch met and the next two; pieces of floats alone take the first only, as before. A closed end of `x` still missing is tested exactly.
2. This is not only for a far `x`: any `x` that is answered with a hull can gain up to a period, as `sin_rev([0.5068854299491697 (open), 9/10], [0, 7000])`, which now ends at 7000.
3. Cost: a mixed hull takes about 1.4 times as long at the median, about 2 times at most.
4. The warning is given once per call, only where the undecided comparison decides the answer. The result is unchanged: a solution the comparison cannot settle is left out, and one that `sin_rev`'s own test cannot settle is kept. Taking the end closed, as in D-116, was looked at and not done: undecided looks the same with the solution just inside and just outside `x`. A deciding give-up in `sin_rev`'s own test takes about twice as long.
5. Left: a far `x` too narrow for a hull can lose the solution at its end; all-float `c` can lose one too (IV-93). The narrow form of IV-75 was not built: it did not follow from IV-88, and only a partial rule was cheap.

All-float, exact and outward results are unchanged. Checked by a second agent with its own python-flint oracle: about 32,000 far mixed calls, no solving end lost from a hull. The agent's calls.
