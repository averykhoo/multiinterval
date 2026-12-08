---
type: Decision
id: D-116
title: 'IV-46 owner answers: OQ-2 closed and warn; OQ-5 no give-up; OQ-1 refuse or coerce undecided; OQ-4 ask fable'
actor: owner
refs: [IV-46, IV-8, D-114, D-115, D-112]
decided: 2026-12-08
session: 2026-12-08b
decision_status: ACCEPTED
body_sha: sha256:2a1e13524b9757de71765e08993660e6852da496b10cf8c165482d079bc58e71
---

Owner, 2026-12-08, verbatim, answering the IV-46 lead's owner questions as the coordinator put them in chat (OQ-1 a huge decimal literal such as '[1e100000000]': refuse / outward bounds with a warning / leave; OQ-2 compare's last corner: meter it and take the end closed with PrecisionLimitWarning, or leave it unmetered; OQ-5 give huge periodic arguments up to the whole range past some size, or no give-up; OQ-4 does IV-46 block 2.0.0). OQ-3 (a public budget setting) was not asked again: D-112 already answers it.

> OQ-1: Hmmm I'm not sure, between outright refusal and coercion with a warning
>
> OQ-2: Closed and warn is fine but when would it be open? Is it only the input is open? And do we not need the extra ulp (which is good I guess)
>
> OQ-5: No give up is good, but maybe it's possible to skip compute entirely by checking the ranges of the input modulo 2pi? But yes not giving up is good (although we can use the compute budget and precision limit warning if it applies)
>
> OQ-4: Let's ask fable I'm not sure what the tradeoff is, but tbh I'm in no rush for 2.0 since I still have no users
