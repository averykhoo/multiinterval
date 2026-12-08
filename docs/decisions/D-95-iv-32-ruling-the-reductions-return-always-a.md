---
type: Decision
id: D-95
title: 'IV-32 ruling: the reductions return always a float, documented'
actor: owner asked
ruled_by: claude-fable-5-2
decision_status: ACCEPTED
refs: [IV-32, D-94, D-50]
decided: 2026-12-06
session: 2026-12-06d
body_sha: sha256:29a9cdd150a43db4e0768f63f92acde344da500d550b1869199a0fdce3026498
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Owner, 2026-12-06, verbatim (D-94, item 2, on IV-32's return type for the reductions):

> 2 check w fable

## Ruling

Ruled by claude-fable-5-2 (reader agent a49a017e400aead1a), 2026-12-06; full text `.scratch/fable-rulings-2026-12-06d/rulings.md` Call 1.

**Keep `sum_`, `sum_abs`, `sum_sqr` and `dot` always-float and document it; docs plus one named test pin, no behaviour change.** If an exact result is ever wanted, it arrives later as a separate additive name or keyword, never as a type that depends on the operands.

Reasoning: IEEE 1788-2015 12.12.12 defines these as correctly rounded operations returning a datum of the float format; 12.13.5 keeps the exact reductions under different names. The `rounding=` keyword is the function: returning a Fraction for exact operands would silently ignore the direction. The exact answer for exact operands is already python's `sum`. D-50 names the reductions as the deliberate exception to "int and Fraction are never rounded" and D-32 left it alone; this confirms D-50 rather than superseding it. Semver: only this option closes nothing.

Confidence: about 90%; it would change only if the owner wants the top-level reductions to be the library's exact sums rather than 1788's.
