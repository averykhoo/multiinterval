---
type: Decision
id: D-98
title: 'IV-35: TruthSet pickling is fixed inside IV-35'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-8]
decided: 2026-12-07
session: 2026-12-07a
body_sha: sha256:9bf6107733accd03f6a8e824f54f75d4fbd21d3ed5a4c56be4706bdfa6290139
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Agent call made by the 2026-12-06d builders and verifiers, recorded at the commit (session 2026-12-07a). Source: docs/evidence/IV-8-surface-work-2026-12-07.md, 'Owed before the commit' item 4. TruthSet gets __reduce__ in relations.py as part of the repr work, not as a separate item.
