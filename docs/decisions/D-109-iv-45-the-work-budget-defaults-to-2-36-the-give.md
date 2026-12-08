---
type: Decision
id: D-109
title: 'IV-45: the work budget defaults to 2**36; the give-up warning is loud by default; configurable budget asked'
actor: owner
refs: [IV-45, D-108, D-105]
decided: 2026-12-08
session: 2026-12-08a
decision_status: ACCEPTED
body_sha: sha256:d683ae4319d8dff24db6d81d1adcf05a0a1f93e8a887ca8c3ee1074aeda75b74
---

Owner, 2026-12-08, verbatim, after the coordinator reported Fable's ruling (D-108: a metered work budget of 2**35, with 2**36 as the alternative):

> should the budget be user configurable with a default? and lets give it a bit more and default to 2^36 since people probably won't hit this case anyway (fingers crossed, it but 2^-2200000 is a bit unusual) so we might as give it the leeway, and this warning can be loud by default
