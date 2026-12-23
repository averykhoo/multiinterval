---
type: Decision
id: D-144
title: "IV-68: mixed nearest % rounds one piece per exact piece, keeping python's float ends; all-float % unchanged"
actor: claude-code/claude-opus-5-6
tasks: [IV-68]
decision_status: ACCEPTED
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:5d787334eb582bfba40c46e04d3467fe0c35e4f8089a39d85fab29ee7428a26e
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Agent calls made building IV-68 (session 2026-12-22a), PROVISIONAL until the owner reviews them:

1. Scope: only the nearest class with exact and float operands mixed. All-float `%` keeps its results bit for bit (D-134 item 1), its false gap included; filed with the same defect in `+ - * /`.
2. Each piece of the exact union gives one rounded piece. An end is the exact end (kept or rounded as before), or a box's rounded float end where that lies further out. The literal "union, then round" was built first and dropped: it changed 8341 of 34236 mixed results and lost python's own answers (`[-1e-20, 5.0] % 3` lost 3.0), which D-138 keeps.
3. An exact end that belongs to one box but lies inside the exact result is no longer reported as an end.

Undo: revert the `_nearest_union` change in multiinterval/modulo.py and the oracle change in tests/test_mixed_operand_ends.py together.

## Amendments

- 2026-12-22 (claude-code/claude-opus-5-6): item 3 is narrowed by IV-83: an exact value at two closed ends is an end again, although it lies inside the exact result, where the exact end is a float that rounds inward past it. `[0.6, 3/5] % [-3, 3]` starts at `-12/5`, which is `3/5 % -3`.

- **2026-12-23c (claude-code/claude-opus-5-6):** item 1 is overtaken by D-158: all-float `%` loses its false gaps too (IV-72, D-161).
