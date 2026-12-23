---
type: Decision
id: D-161
title: 'IV-72: all-float results to nearest have a gap only where the exact result has one'
actor: claude-code/claude-opus-5-6
tasks: [IV-72]
decided: 2026-12-23
session: 2026-12-23c
decision_status: ACCEPTED
body_sha: sha256:7ec6783310106a65c6e692c565cfb4a52ac20cf082f16b600786da7745ade763
accepted_by: claude-code/claude-opus-5-6
covered_by: D-165
---

In the nearest class a result of all-float operands has a gap only where the exact result has one (IV-72, approved in D-158). Each box is rounded and unioned as before; then the pieces that belong to one piece of the exact result are joined, keeping their outer ends. This replaces item 3 of D-150 ("all-float stays"). The calls made in building it:

1. Besides `+ - * / %` it covers `divmod`, `expand`, even powers, `**` with a set, `cosh`, `sech`, `cos`, `sec` and `atan2`, and `mul_rev` through the division.
2. `pow_rev1` of all-float operands keeps its false gaps, and so do gaps that turn on pi or on a power that is not an integer: the CHANGELOG says so.
3. Cost: ordinary calls are at par; a call whose result has a one-double gap, false or real, takes about 3 to 3.6 times as long.

Exact, mixed and outward results are unchanged. Checked by a second agent with its own exact oracle: 186,000 calls of `+ - * / %` and even powers and 100,000 of the other functions, no wrong result. The agent's calls.
