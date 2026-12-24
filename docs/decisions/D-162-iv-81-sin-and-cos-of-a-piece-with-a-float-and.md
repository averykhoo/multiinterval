---
type: Decision
id: D-162
title: 'IV-81: sin and cos of a piece with a float and an exact end take the outer of the two end values'
actor: claude-code/claude-opus-5-6
tasks: [IV-81]
decided: 2026-12-23
session: 2026-12-23c
decision_status: ACCEPTED
body_sha: sha256:c3c83e9fa2084659f95017960a751c1b9b7182b226aacc6dbf954a8957a097fb
accepted_by: claude-code/claude-opus-5-6
covered_by: D-165
---

In the nearest class, `sin` and `cos` of a piece with one float and one exact end and one extremum inside take as the end opposite the extremum the outer of the two ends' own values, each rounded by its own type; of equal ones the closed wins, then the exact (IV-81, approved in D-158). The calls made in building it:

1. The two true values are no longer compared, so there is no `PrecisionLimitWarning` there. "Closed and warn" (D-116) stays for `cot`, `sec` and `csc`, and for two float ends, which never run the budget out.
2. The result can be one double wider than before, never narrower.
3. This replaces the sin and cos part of item 5 of D-155.
4. Left: an all-float piece can still lose a closed end whose double equals that of an open end that reaches further (D-134 item 1): `cos` over `(0.0, 2 * math.pi]` is `[-1, 1.0)`.

Exact, all-float and outward results are unchanged; mixed pieces are 30 to 50% faster. Checked by a second agent with its own arb oracle on 89,311 mixed pieces, no wrong result. The agent's calls.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** IV-93 (D-171, 2026-12-24): item 4 is done. Where the two ends of a piece round to one double the closed one wins; sin and cos no longer compare values there, and all-float sin/cos results to nearest change by a flag.
