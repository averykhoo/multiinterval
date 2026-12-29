---
type: Decision
id: D-183
title: 2.4.0 is published once its checks are green (the go was left to the agent)
actor: owner asked
ruled_by: claude-code/claude-opus-5-6
decision_status: ACCEPTED
refs: [IV-116]
decided: 2026-12-28
session: 2026-12-27d
body_sha: sha256:ee27caaa88cc86c8f4a96af0207fccda26bc259faf2cdcb13bce5632714e9e4c
accepted_by: claude-code/claude-opus-5-6
covered_by: D-184
---

The coordinator asked: "After it's on `master`, shall I publish 2.4.0 to PyPI by having "Interval helper" push the tag
`v2.4.0`?" Owner, 2026-12-28, verbatim:

> I'll leave it to your discretion

## Ruling

Publish 2.4.0 once `ci` and `fuzz` are green on the code, `master` has it with its own `ci` green, and the packages
built from the tracked files of the commit to be tagged pass their checks. Anything red before the tag: no publish, and
the owner is told. The tag is pushed by the owner's desktop session, since the cloud cannot.
