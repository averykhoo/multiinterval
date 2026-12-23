---
type: Decision
id: D-149
title: solve splits by the jacobian and narrows by F's own rows
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-15]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:0c15649b03c133790e16d22dcdce6120a7bfd7391497f635c457f135ec26ad3f
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

`solve` bisects the coordinate that moves F most by the jacobian (a coordinate under 1/8 of the widest goes last), and where the preconditioned step does not halve the box it also narrows the box by F's own rows, reusing the jacobian and F(m) already computed. Two parts of earlier records no longer hold: D-20 (f), "wide components bisected first, round robin, then the widest", and the sentence of D-68 that measured kearfott's smear and did not take it (148 against 146 calls, 345 against 340).

Why it is taken now: those measurements were on small prototypes with no gain to see. On n = 3 systems with two zeros it decides the cost: 6188 to 625 calls and 93 to 12 s on the system of IV-15, 3325 to 363 on another, both call counts reproduced by a second agent. Cost: some systems take up to 1.3x the calls, and corner zeros can leave more unproved slivers about 1e-16 wide. Numbers: `docs/evidence/IV-15-n3-2026-12-22.md`.

Soundness: only outward sets narrow a box, the choice of coordinate never does. An independent check of about 770 random systems with known rational zeros (n = 2 to 4) found no lost zero and no false `unique=True`; the same harness goes red when a sign in the new step is flipped. The output form is unchanged. The agent's call.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** this replaces item (f) of D-20, which the owner had confirmed on 2026-10-03.
