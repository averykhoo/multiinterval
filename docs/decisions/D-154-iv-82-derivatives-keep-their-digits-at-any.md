---
type: Decision
id: D-154
title: "IV-82: derivatives keep their digits at any magnitude, none outside an op's domain, a zero one stays zero"
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-82]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:39248287984aca78f2147bad28075693c538ac55b3d99d2e04431e9903a948bb
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

The calls made in building IV-82 (derivatives in `autodiff.py`):

1. A constant exponent is differentiated as `v u ** (v - 1) u'`, a constant base as `u ** v log u v'`. `x ** M(2)` at 0 has the derivative 0 (com), and an exponent of 1 or more its one-sided derivative, as the number exponent has.
2. A point outside the domain of a log, `acosh`, `atanh` or `acoth` gives no derivative, and trv where something is cut off, as `sqrt` had it.
3. A derivative of zero stays zero where the op's own derivative overflows to inf, not at an infinite operand. Known cost, nearest class only: a derivative that is zero only because it underflowed counts as zero too, so `(1000 + x * 1e-200 * 1e-200).exp()` has `[0.0]`, where it had the empty set. `OutwardMultiInterval` encloses it. A product or a further op of an overflowed value is still empty.
4. Nested derivatives on the outer `Dual` are documented as unsupported. Raising an error by owner tags is left to the owner.
5. Cost at a point: `rootn(n)` from n = 4 on about 1.5 to 1.9 times, `coth`, `atanh`, `acoth`, `acosh`, `asin`, `acos`, `tanh` up to about 1.6; `x ** M(2)` and `2 ** x` faster; `newton` unchanged within noise.

Checked twice by a second agent with an MPFR oracle: on the final code about 70,000 outward sets with 571,000 points and 35,000 decorations, 13,000 boxes of powers and 600 newton and solve problems, no violation, no lost zero. The agent's call.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** item 3 stays as built and documented; telling the two zeros apart is IV-92 (D-159). Item 4 is overtaken: mixing with an outer running derivative raises `NestedDerivativeError` (IV-90, D-159, D-160).
