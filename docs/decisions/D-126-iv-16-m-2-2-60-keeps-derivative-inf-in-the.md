---
type: Decision
id: D-126
title: 'IV-16: M(2)**2**60 keeps derivative [inf] in the nearest class, (MAX, inf) in the outward; RISK-5 accepted'
actor: claude-code/claude-sonnet
tags: [iv-16]
decided: 2026-12-11
session: 2026-12-11a
decision_status: ACCEPTED
body_sha: sha256:0adaaf39eeb582d85a9c4bc143d529d258ce8949ac3c3cb94812ca65400f6a49
tasks: [IV-16]
refs: [D-28]
code: [multiinterval/autodiff.py]
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Agent call, PROVISIONAL, following fable's recommendation of 2026-12-11 (`.scratch/owner-brief-2026-12-11/fable-recs.md`, item 3). The owner has not reviewed it. Relates to IV-16, RISK-5 and D-28 (ASK-1).

## The call

`Dual.variable(M(2)) ** 2**60` keeps its derivative `[inf]` in the nearest class. Checked first-hand 2026-12-11 with the intervals env: `MultiInterval` gives value `(1.7976931348623157e+308, inf)` and derivative `[inf]`; `OutwardMultiInterval` gives value `(MAX, inf)` and derivative `(MAX, inf)`.

The derivative is r * u**(r-1) = 2**60 * (MAX, inf), and nearest multiplication of that set is `[inf]` like any nearest overflow (`M.parse('(MAX, inf)') * 2` and `M(1e308) * 10` are both `[inf]`). The odd one out is the value, which is the open enclosure only because ASK-1 says so for exact operands past the limit (D-28). A caller who needs a certified derivative uses the outward class. No library change. RISK-5 is accepted. The README says this where nearest-class overflow is documented.
