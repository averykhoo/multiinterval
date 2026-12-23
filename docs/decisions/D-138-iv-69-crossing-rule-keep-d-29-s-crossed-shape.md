---
type: Decision
id: D-138
title: "IV-69 crossing rule: keep D-29's crossed shape everywhere (option A), revert the stop-at-exact rule"
actor: owner asked
ruled_by: fable
decided: 2026-12-13
decision_status: ACCEPTED
tasks: [IV-69]
session: 2026-12-12b
body_sha: sha256:7a1ad7f82c288eefd0393190e3e2dea3f247426bc13a6333523f2ab08aacc7be
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Owner, 2026-12-13 (D-137), asked for the IV-69 crossing rule to go to fable: "Get fables opinion"

## Ruling

Crossing rule for IV-69 / 2.1.1: option A. The owner asked for fable's opinion (D-137); the fable arbiter (.scratch/2026-12-12b/fable-crossing.md, to move to docs/evidence with the fix) recommended A, matching the coordinator's lean; the coordinator applies it. PROVISIONAL until the owner reviews it.

- Keep D-29 / D-78 (Q20)'s crossed shape everywhere in the nearest class: a piece whose float end rounds past the exact end beside it stays the piece between the two values, each end keeping its flag. The stop-at-the-exact-end rule the IV-69 builders added to cancel, % and hypot is reverted.
- Reasons (arbiter): the stop rule drops python's own float answer (math.hypot(nextafter(3/19), 4/19) = 0.2631578947368421 is not in [5/19]), which is the nearest class's tested promise; it breaks isotonicity for hypot; option C makes a - b and a.cancel_minus(b) disagree; nearest in closure(outward) and agreement with python cannot both hold on a crossed piece, and the charter promises the latter.
- tests/test_outward.py::test_nearest_lies_in_the_closure_of_outward gets a narrow exemption for a crossed piece whose exact piece is not a point; it must still catch the 2.1.0 point split.
- Later, not in 2.1.1: amend D-29 with "a crossed piece lies outside closure(outward) by construction"; put sqrt, cbrt, rootn, exp2, exp10 under the exempted oracle; ask the owner whether an end past the doubles should round to +-inf to nearest; reopen B only if the owner wants nearest in closure(outward) as a contract over python agreement.
