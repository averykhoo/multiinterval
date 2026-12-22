---
type: Task
id: IV-83
title: hypot, fma and % of mixed operands can leave out the value at a closed end by one double
brief: the fault of IV-81 in three more ops, with a tried fix
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

Found while IV-81 was followed up (2026-12-22, at 3b4f322). to nearest, with one float and one exact end, the op at one
closed end alone can lie outside the op over the piece, by one double:

* **hypot** (`functions.py` 1038, 1045): `M(-F(29,10), 2.9).hypot(M(-F(8,5)))` is `[8/5, 3.312099032335839]`, but
  `M(-F(29,10))` alone gives `(3.312099032335839, 3.3120990323358392)`. 8 of 6000 natural calls, 214 of 1500 with
  mirrored ends (157 lose an exact corner, the rest have the end open where the member's image is its double).
* **fma** (`ops.py` 676, `exact_ends` 695): `M(-3.1, -F(31,10)).fma(M(-F(9,2), -F(23,50)), M(F(1,10)))` is
  `[1.526, 14.05]`, the exact corner is 763/500. 7 of 6000 and 132 of 1500.
* cause of both: each end's rounding rule is chosen by a probe rounded outward, whose float corner passes the exact one on
  a tie or a near tie; the end is then rounded inward as a float.
* **% and divmod** (`modulo.py` 154, 297): with quotient 0 the end is the dividend's own exact end, but it is rounded where
  the far end of the divisor is a float: `M(F(34,25), 1.7) % M(F(5,2), 3.0)` is `[1.36, 1.7]`, not `[34/25, 1.7]` (D-31).
  17 of 6000.

tried fix: for mixed operands to nearest only, every corner within 2**-50 of an end is rounded by its own type and the
outermost taken; if equal, the closed one; the exact type only for the same number (`+ - * /` do this, D-150). for `%`,
the values of closed all-exact corners are added to `exact_values`. losses 0 after it; all-float, all-exact and outward
results identical on 32,000 calls each; mixed calls 10 to 60% slower, `fma` of three 4-piece operands 3.3 to 6.7 ms.
`test_each_end_is_exact_or_the_exact_end_rounded` then needs for fma and hypot the exemption it has for `+ - * /`.

by design, by the same follow-up: `**`, `2 ** x`, `pow_rev1`, `pow_rev2` (D-62: a float end makes every end float), `atan2`
(IV-74), asin and acos at a clip (D-32), `round(x, 1)` (D-35), an exact number `%` a set (D-150 item 2). whether `**`
should decide each end by its own operands, as the other ops do since IV-62, is a choice for the owner.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: merged 17550a1 with the verifier's notes; fma, hypot, %, // and divmod of mixed operands hold the value at closed ends (D-153). + and - have the same fault: filed next
  residual risk: none
