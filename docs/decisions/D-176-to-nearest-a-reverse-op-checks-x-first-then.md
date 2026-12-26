---
type: Decision
id: D-176
title: To nearest, a reverse op checks x first, then rounds (IV-109), in 2.3.0
actor: owner
decided: 2026-12-26
session: 2026-12-26e
decision_status: ACCEPTED
body_sha: sha256:07099c52a73d6a349e8de70216ef1850eae6d7ebadc7cb990e2ea47009ccd5cf
---

Owner, 2026-12-26, first, asked whether a reverse op should check `x` first and then round: *"Ask fable"*. Then, shown
Fable's review and its cost: *"Okay we'll do what fable says"*

The question that answered, as put to the owner: "Should I build IV-109 as 'check against `x` first, then round',
including fraction ends, and ship it in 2.3.0?" The review: docs/evidence/IV-109-x-first-review-2026-12-26.md
(option 1; its open call 1, an int or Fraction end of `x`, is included; its open call 2, exact operands inside an
irrational end's enclosure, is left alone). The cost shown: `mul_rev(3.0, 1.0, 1/3)`, `sqr_rev(2.0, math.sqrt(2))` and
`mul_rev(3.0, 1.0, MultiInterval(0.0, 1/3))` become `{}`; the changelog gets a clear upgrade note.
