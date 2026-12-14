---
type: Decision
id: D-141
title: '2.1.1: local prepush waived once under machine load; push and let CI decide'
actor: owner
tasks: [IV-69]
decided: 2026-12-14
session: 2026-12-14a
decision_status: ACCEPTED
body_sha: sha256:a755a0024d129fa0f3b2f524f0996adc688509a6042144a173f85dac5a366bf0
---

Owner, 2026-12-14 (session 2026-12-14a), answering: "The 2.1.1 pre-push checks cannot pass while other sessions keep the CPU at 60-100% (no three quiet samples in a row in nearly 3 hours). The 13 timing failures pass in isolation (17 cases, 98.6 s); gate and lint are green on 1ae0775. How should I proceed?" Options: push and let CI decide (waive the local prepush once; tag and publish only if ci and fuzz pass) / rerun prepush now / pause until quiet.

Chosen: "Push, let CI decide"
