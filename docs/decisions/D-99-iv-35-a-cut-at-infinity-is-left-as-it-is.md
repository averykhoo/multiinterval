---
type: Decision
id: D-99
title: 'IV-35: a Cut at infinity is left as it is'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-8]
decided: 2026-12-07
session: 2026-12-07a
body_sha: sha256:062d38cca6c41848d3c61898b8e779e78a9c72aeb8ec2da0aa0281af4533062a
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Agent call made by the 2026-12-06d builders and verifiers, recorded at the commit (session 2026-12-07a). Source: docs/evidence/IV-8-surface-work-2026-12-07.md, 'Owed before the commit' item 4. Cut.__repr__ prints Side.BELOW; the repr of a cut at an infinity is not changed further.
