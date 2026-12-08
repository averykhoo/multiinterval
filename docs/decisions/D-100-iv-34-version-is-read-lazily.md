---
type: Decision
id: D-100
title: 'IV-34: __version__ is read lazily'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-8]
decided: 2026-12-07
session: 2026-12-07a
body_sha: sha256:e5662ac419d766c84baf6bf130b03a452fe7be720e96cf8b65d445271a59f3d2
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Agent call made by the 2026-12-06d builders and verifiers, recorded at the commit (session 2026-12-07a). Source: docs/evidence/IV-8-surface-work-2026-12-07.md, 'Owed before the commit' item 4. __init__.py uses a module __getattr__ so the version is read from metadata on first access.
