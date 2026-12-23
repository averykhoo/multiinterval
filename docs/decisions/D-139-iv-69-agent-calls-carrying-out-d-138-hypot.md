---
type: Decision
id: D-139
title: 'IV-69: agent calls carrying out D-138 (hypot point rule, closure exemption form, % flag tightening)'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
decided: 2026-12-13
session: 2026-12-12b
body_sha: sha256:059f50f56cd4279aad88ab43809052723e1fa025552c12d5a43e8f27b0e6fdc7
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Agent calls made while carrying out D-138 (IV-69, 2.1.1), PROVISIONAL until the owner reviews them:

1. `functions.hypot` gets the same exact-point rule as `ops.round_ends`: a point of the squares with either end kept exact stays exact at both ends. The probe found `hypot(Fraction(1, 10**400), {[0], [4.2e-257, 7.0]})` split into `[0.0, 1/10**400]` on 2.1.0. Undo: revert that 4-line hunk and drop its pin and closure example.
2. The closure test's D-29 exemption (`tests/test_outward.py::crossed_pieces`) allows `[round(e), e]` at each end e of a non-point exact-result piece, read off the normalized exact result, so it also covers a box's crossing merged into a wider piece. It never excuses a point (sabotage: removing the point skip lets a split through).
3. `exact_values` in `%` also tightens the open/closed flag of non-point pieces when another box gives the same value exactly (`[-3.0, 2] % [-0.1, 3]` nearest was `[-0.1, 3)`, now `(-0.1, 3)`, equal to outward). Tighter and correct, slightly wider than "fix only the point split".

Noted, not done (owner asked to finish up): closure-test examples for the `cancel_minus`/`cancel_plus` point rule (only one pin catches its loss); D-29 amendment that crossed pieces lie outside closure(outward).

Evidence: docs/evidence/IV-69-optionA-verify-2026-12-13.md.
