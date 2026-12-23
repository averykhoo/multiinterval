---
type: Decision
id: D-151
title: Exact boxes in newton and solve are rounded outward; quotient derivatives are taken by sides
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-76]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:e3db52aaf09eb342db79291df8647e009a30dd22a3428e9e5b4cecb9dec3439b
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

`newton` and `solve` on boxes whose ends are exact numbers no longer run without end, and the derivative of a
quotient is right where a square would leave the doubles (IV-76). the calls made on the way, for the owner's review:

1. **a step's long exact end is rounded outward, within the piece** (over 256 bits, to 128 significant bits, or to
   `tol / 2 ** 20` where finer). no zero is lost and the uniqueness proof is made before the rounding. the cost: with
   `tol=0`, a proved zero about 2 ** 128 times farther from 0 than its piece is wide is no longer narrowed.
2. **a derivative over several pieces, or across 0, is taken side by side with the warnings of the sides silenced.**
   so `derivative(lambda x: x.rootn(-2), M(0) | M(1))` drops the derivative at 0 without the
   `IndeterminateResultWarning` it used to give. letting the sides warn was tried on 6000 random cases: it gave that
   warning back but added 341 false ones for this function alone, so the loss was kept.
3. **what the decorations prove is worded with its exception**: dac or better on value and derivative proves `f` C¹
   except at an isolated point of the input, where every function is continuous (`abs` at `[0]` alone is dac). the
   behaviour is older than this task; only the documents changed.

left as it is: `tol=0` on an exact box with a multiple zero ends only through `max_steps` (14 to 60 s at the default
10,000, measured by the verifier).
