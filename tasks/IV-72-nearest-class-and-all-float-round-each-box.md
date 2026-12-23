---
type: Task
id: IV-72
title: 'Nearest class: + - * / (and all-float %) round each box before the union and can show a gap the exact result lacks'
brief: all-float results change only if the owner agrees (D-134 item 1)
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

Found building IV-68 (session 2026-12-22a). The applicator (`+ - * /`) rounds each box before the union, as `%` did, so the nearest class can show a gap the exact result does not have. Repro: `MultiInterval.parse('(0.0, 1.0)') + (MultiInterval(0) | MultiInterval(1 - Fraction(1, 10**20)))` is `{ (0.0, 1.0) , (1.0, 2.0) }`; the exact result is one piece. IV-68's text assumed these ops union first; only fma, hypot and cancel do.

All-float `%` has the same hole and was left alone (D-134 item 1: all-float results stay bit for bit unless the owner agrees): `MultiInterval.parse('(-2.0, 4.244776083817099e-257)') % MultiInterval.parse('(-inf, -2.0)')` is `{ (-inf, -2.0) , (-2.0, 0.0] }`.

Nearest class only; OutwardMultiInterval is sound. Whether all-float results may change is the owner's call.

## Traps
- "union, then round" loses python's own float answers (`[-1e-20, 5.0] % 3` must keep 3.0, D-138): see modulo.py::_nearest_union for the rule used there

## Read first
- multiinterval/modulo.py::_nearest_union; multiinterval/ops.py (the applicator)

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): 2026-12-22: also, an exact end can keep the wrong type (old code the same, D-134 item 4): [-46/9, -2.5) % {[0.49999999999999994, 1/2), (3, 3 + 10**-20)} to nearest ends its first piece at exact 1/2, open, where the true end is 1/2 + 10**-20 (float 0.5). tests/test_mixed_operand_ends.py's oracle rejects this input, as the old one did, so a fuzz run can find it. The oracle does not see a filled real gap or a moved interior float end.
- 2026-12-22a (claude-code/claude-opus-5-6): 2026-12-22: mixed + - * / built (f0f6d97 in a worktree, after a first build failed its check), being verified. Still open after it: ** has the same false gap, {(-1.1, 0], (Fraction(1.1) - 10**-20, 9)} ** 2 leaves out a sliver just above 1.2100000000000002; the wrong exact type of a % end in the entry above (sharing the code with % lost finite values in 3 of 31,000 calls, so % was left alone); all-float results (owner, D-134).
- 2026-12-22a (claude-code/claude-opus-5-6): 2026-12-22: + - * / with mixed operands built and verified (D-150). Left: the same false gap in ** ({(-1.1, 0], (Fraction(1.1) - 10**-20, 9)} ** 2), the wrong exact type of a % end, and all-float results (owner).
- 2026-12-22a (claude-code/claude-opus-5-6): 2026-12-22: ** (even and set exponents), expand and the % end type built and verified (D-150 amended). Left: only whether all-float results should change too (owner, D-134 item 1).
- 2026-12-23b (claude-code/claude-opus-5-6): rerank: NOW to NEXT. G-1, but what is left (all-float + - * / %) waits for the owner's word; the rule in the way, D-134, is an agent's PROVISIONAL call
- 2026-12-23c (claude-code/claude-opus-5-6): closed: all-float gaps close to nearest (ba12962, D-161); verified by a second agent, a missing pin added (1b57747)
  residual risk: none
