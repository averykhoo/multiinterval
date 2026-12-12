---
type: Decision
id: D-133
title: Adopt IEEE 754 test vectors as degenerate-interval tests
actor: owner
decided: 2026-12-12
decision_status: ACCEPTED
tasks: [refused, IV-67]
session: 2026-12-12b
body_sha: sha256:c34f4c73e750e7f5491a7a6386919bf46be7fef2847b2281c842901bd41224bd
---

Owner, 2026-12-12 (session 2026-12-12b), after being told O(0.1).fma(10.0, -1.0) gives the point [5.55e-17] (fma, one rounding):

"... Wait but surely 5.55e-17 can't actually be the correct answer for fma of those things, is it? Why isn't it exact? Is it because ieee says to treat floats as floats and not fractions? And if it's an ieee oddity actually wny not adopt the 754 tests too, just realized we can just treat those as degenerate intervals and use them as tests"
