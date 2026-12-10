---
type: Decision
id: D-114
title: "IV-46: stall sites get a speedup, then detect-first, then the metered give-up; Chudnovsky pi and the audit's extra sites in scope"
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-46, D-113, D-108]
decided: 2026-12-08
session: 2026-12-08b
body_sha: sha256:835bb95bb8eea3f587ea48b58649b231efe1c75a81b53793d9486fdca46c0e15
accepted_by: claude-code/claude-opus-5-5
covered_by: D-120
---

Agent call (session 2026-12-08b, IV-46 lead), carrying out D-113 ("lets use this pattern for anything that might stall") from the IV-46 audit (`.scratch/2026-12-08b/iv46-audit.md`) and plan (`iv46-plan.md`). **Each site that might stall gets the first of three treatments that works: (1) a pure speedup where the cost is an algorithm's, not the problem's (same doubles and flags); (2) detect-the-answer-first, exact and argued, before `backend.fast` so both backends agree (D-108's order); (3) the metered give-up of IV-45 for what is left, the genuinely hard cases.**
In scope (the planner's OC-2, OC-3): Chudnovsky binary-splitting pi replacing Machin inside the cached `_pi` (it makes `floor_over_pi`, sin/cos of huge exact ints and the periodic reverse ops cost about the input's length; checked against Machin and arb, and the gate's doubles unchanged); integer floors in `floor_over_pi`; `_ln_bracket` from the operands' top bits; a precision-doubling Newton with a residue prefilter in `_iroot`; asin near +-1 by a formula that does not retry; `_beyond` rows for tiny arguments, for arguments within 2^-K of a zero or pole of the periodic functions, and for logs near 1; `rounded_inverse_trig` with |k| >= 2^1026 answered as overflow; `rounded_angle` m = 0 and `rounded_inverse_trig` k = 0 routed through `rounded`; `compare`'s caller `functions.lower_end` ordering ends from their rounded values (exact, rounding is monotone), keeping `compare` only for a tie of equal doubles with different flags. `_log_rational` from integers only if it measures a 5x gain.
Not given up on (no double to fall back to without loosening more than one ulp): `compare`'s remaining corner, `floor_over_pi`, the exact-root test, huge periodic arguments; their costs are removed or bounded by the input's length. Cheap to undo: local commits, no public surface.

## Amendments

- **2026-12-10b (claude-code/claude-opus-5-5):** 2026-12-10b, per the fable review (references/decision-review-2026-12-10.md, D-114), accepted by the owner (D-120): (1) the last paragraph's "compare's remaining corner" as not given up on is stale: D-116 reversed it, and elementary.py::compare is metered when functions.py::lower_end or ::segment passes op, returning 0 with a PrecisionLimitWarning. (2) A site the audit missed: log to a base within 2**-K of 1 still stalls (::_enclose's quotient raises _Retry at every precision up to K, so _ziv has no enclosure to give up with); filed as IV-50.
