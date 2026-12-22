---
type: Decision
id: D-145
title: Run less locally; let CI's branch runs do the gate
actor: owner
tasks: [IV-26]
decided: 2026-12-22
session: 2026-12-22a
decision_status: ACCEPTED
body_sha: sha256:0e546e83549fbd942ad4bdc745b8a63dedf8f70cb334acccca8b83e3c634b402
---

Owner, 2026-12-22 (session 2026-12-22a), while the local fuzz x10 ran before a branch push:

"Btw we have the full gate in ci so I'm thinking we can run less locally and let the branch tests handle it"

## Context

Applied in this session: the branch `claude/ecstatic-euler-uypenz` was pushed with the local gate green and the fuzz moved to CI (`fuzz.yml` by `workflow_dispatch` on the branch, since it starts by itself only on master and pull requests); the local fuzz was stopped at 26%. CLAUDE.md's gate and push rules are not changed by this record: the owner's wording is tentative, and what they become is the owner's to confirm.
