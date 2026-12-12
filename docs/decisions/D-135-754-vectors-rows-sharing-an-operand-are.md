---
type: Decision
id: D-135
title: '754 vectors: rows sharing an operand are squashed into multi-piece tests (x op {y, z})'
actor: owner
decided: 2026-12-12
decision_status: ACCEPTED
tasks: [IV-67]
session: 2026-12-12b
body_sha: sha256:96f86c7d4e77b60c3bf7626163f4b9c7c799fc02c94c75115385bd4f8e1a8036
---

Owner, 2026-12-12 (session 2026-12-12b), on the IEEE 754 vectors adopted as degenerate-interval tests (IV-67, D-133):

"Btw if there are any x op y and z op y in the 754 vectors, or x op y and x op z, we can squash that into a multiinterval test x op {y, z} and so on."
