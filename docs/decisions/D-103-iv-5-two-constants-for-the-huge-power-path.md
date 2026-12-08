---
type: Decision
id: D-103
title: 'IV-5: two constants for the huge-power path'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-8]
decided: 2026-12-07
session: 2026-12-07a
body_sha: sha256:24b8fd4f17e8a7139f5a1fca5041bd677edd7dde42565b2e853b93633b2094d3
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Agent call made by the 2026-12-06d builders and verifiers, recorded at the commit (session 2026-12-07a). Source: docs/evidence/IV-8-surface-work-2026-12-07.md, 'Owed before the commit' item 4. _ZIV_EXACT_CAP = 1<<12 for the ziv attempt, then exact_pow(..., 1<<26) plus round_rational; residual: (3+2^-2M)^600 still stalls.
