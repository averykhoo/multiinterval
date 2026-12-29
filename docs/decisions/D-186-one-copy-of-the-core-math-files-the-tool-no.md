---
type: Decision
id: D-186
title: One copy of the CORE-MATH files; the tool no longer asks CORE-MATH's site
actor: owner
refs: [D-185, IV-114, IV-123]
decided: 2026-12-29
session: 2026-12-29c
decision_status: ACCEPTED
body_sha: sha256:c6f4343ca4e0c9a2283c4ffd85f13e48f563eb8d5b47d9811a01ff48f51211a9
---

Owner, 2026-12-29, on `tools/coremath.py` still asking gitlab.inria.fr in `status` and `pin`, and `pin` writing an
archive for each new pin's release:

> I think there's limited space in GitHub so we don't need every version of it, maybe make a task to check back in a few months  and just drop the inria site?

So the tool asks nothing of CORE-MATH's site: `pin` and `status`'s upstream line are removed (D-185 kept them). One copy
is kept, the current pin's. IV-123 looks at CORE-MATH again in the spring of 2027.
