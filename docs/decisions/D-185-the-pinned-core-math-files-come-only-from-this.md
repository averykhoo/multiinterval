---
type: Decision
id: D-185
title: The pinned CORE-MATH files come only from this repo's GitHub release
actor: owner
refs: [IV-114]
decided: 2026-12-29
session: 2026-12-29a
decision_status: ACCEPTED
body_sha: sha256:53884432902251c007b0332053278e55cff676946b40e7d080aa5569d123501d
---

Owner, 2026-12-29, on IV-114 (fall back to this repo's GitHub copy of the CORE-MATH files when gitlab.inria.fr is down):

> Might as well only use the GitHub copy?

So `tools/coremath.py fetch` takes the pinned files only from this repo's release `coremath-<pin>`, each checked against
the manifest's sha256. gitlab.inria.fr stays only where newer files are asked about: `status` and `pin`.
