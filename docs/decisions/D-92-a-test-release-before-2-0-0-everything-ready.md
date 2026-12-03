---
type: Decision
id: D-92
title: A test release before 2.0.0; everything ready first
actor: owner
decided: 2026-12-03
session: 2026-12-03c
decision_status: ACCEPTED
body_sha: sha256:e44f3bd13eaf18444834abe0d0008e2349cecfad4e72eb23328d1ba87071e803
---

Owner, 2026-12-03, verbatim, after registering the PyPI pending publisher (project multiinterval, owner averykhoo, repo multiinterval, workflow publish.yml, environment pypi; see IV-3):

"Done registering, let's not release it as 2.0.0 out of the gate, maybe do a test release at 0.0.1 or something. Let's get everything ready before we release. I'm okay to jump straight to 2.0 if that makes more sense since the repo did have a prev version and it was used (by me)"

## Amendments

- **2026-12-03c (claude-code/claude-opus-5-5):** Owner, 2026-12-03, verbatim, choosing the test release's version after the coordinator recommended 2.0.0rc1 over 0.0.1: "Rc1 is good"

- **2026-12-03c (claude-code/claude-opus-5-5):** Owner, 2026-12-03, verbatim, answering the agent's ask for the go to set the version to 2.0.0rc1 and push the tag v2.0.0rc1 (and optionally create the GitHub environment pypi):

  "go for the release candidate, then we'll continue cleaning up for 2.0.0"

  Taken as the go to bump to 2.0.0rc1, push master and the v2.0.0rc1 tag once prepush and CI are green, and publish. Not taken as a go to create the GitHub environment `pypi` by API: GitHub creates it on the first publish run.
