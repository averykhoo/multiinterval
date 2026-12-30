---
type: Decision
id: D-187
title: The cloud archive branch becomes a tag; master is the only branch
actor: owner
refs: [IV-92, IV-124]
decided: 2026-12-30
decision_status: ACCEPTED
session: 2026-12-30a
body_sha: sha256:a12a68ee11948dcb12982fa94f5a13ffbeb40b86b1e6195545f658fedfeb9a1a
---

Asked (2026-12-30) "Shall I save those three findings, push them with the three local commits to GitHub's `master`, then
push the tag `archive-cloud-2026-12-26` and delete the branch `archive/cloud-2026-12-26`?", owner, verbatim:

> Okay I guess we can use a tag, go ahead

So `master` is the only branch kept, and the tag (at `2028f1a`) holds the old notes and drafts. Never merge it.
