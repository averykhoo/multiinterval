---
type: Decision
id: D-105
title: 'RISK-2: build the PowerLimitWarning fallback now, an extra ulp instead of converging forever; okay to D-95..D-104'
actor: owner
refs: [IV-8, IV-5, D-103, D-95, D-96, D-97, D-98, D-99, D-100, D-101, D-102, D-104]
decided: 2026-12-08
session: 2026-12-08a
decision_status: ACCEPTED
body_sha: sha256:40639980b2a7ccd7e08fe4d0c77ec80a3a14826097ab02befc5d34eda719daca
---

Owner, 2026-12-08, verbatim (on RISK-2 and D-95..D-104, after the coordinator's review of them):

> i would build the power limit warning now, and give it an extra ulp instead of leave it to converge forever, maybe there should be some threshold of time vs ulps? or we just say as soon as it reaches within an ulp and has run for some timeout we return the extra ulp and stop compute?
>
> okay to all decisions
