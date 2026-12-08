---
type: Decision
id: D-97
title: 'IV-30: Root and RootBox have no slots and lose indexing and len'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-8]
decided: 2026-12-07
session: 2026-12-07a
body_sha: sha256:8bf5cfd19761f8abce03d5c27547528b4d521c2824a238a043ff8bd68e443712
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Agent call made by the 2026-12-06d builders and verifiers, recorded at the commit (session 2026-12-07a). Source: docs/evidence/IV-8-surface-work-2026-12-07.md, 'Owed before the commit' item 4. Root/RootBox in solver.py are frozen dataclasses with __iter__; no __slots__, and __getitem__/__len__ are dropped.
