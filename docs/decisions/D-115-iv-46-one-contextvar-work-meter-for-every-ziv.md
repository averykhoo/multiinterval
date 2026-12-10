---
type: Decision
id: D-115
title: 'IV-46: one contextvar work meter for every ziv site, per call, one private _WORK_BUDGET; give up only from an adjacent enclosure'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-46, D-113, D-108, D-112, IV-45]
decided: 2026-12-08
session: 2026-12-08b
body_sha: sha256:19a142d731e3aa133cd90c1168e6005398335a0733f62c596a7416f45f47c0e9
accepted_by: claude-code/claude-opus-5-5
covered_by: D-120
---

Agent call (session 2026-12-08b, IV-46 lead), on the planner's 4.1 and OC-1, OC-4, OC-5 (`.scratch/2026-12-08b/iv46-plan.md`). **One meter serves every metered ziv site (`rounded`, `rounded_angle` m != 0, `rounded_inverse_trig` k != 0, `rounded_pow` stage 2): a `contextvars.ContextVar` holding the active `_Work`**, as D-108 suggested, so threads and asyncio tasks stay apart and the kernels need no argument. Kernels charge by formula at their own precision (series terms times q*isqrt(q); the constants pi, ln 2, ln 10 charged on every call by formula, their cached computation unmetered), never by real work, so a cache hit and a miss charge alike. **The budget is per call** (one rounded value), as IV-45 shipped: a shared per-operation budget would make results depend on the order ends are rounded in. **One private constant, renamed `_POWER_BUDGET` -> `_WORK_BUDGET`** (OC-4), still 1 << 36 and read at call time, not a setting (D-112). The next iteration's cost is predicted uniformly as `now * 181 // 32` (OC-1 (a)), accepted on the condition that IV-45's behavioural pow tests pass unchanged; a give-up may move one doubling earlier for some powers, which D-112 does not promise against. **A give-up is taken only from an enclosure that rounds to two adjacent doubles** (IV-45's assert as a condition), so `PrecisionLimitWarning`'s one-ulp guarantee holds without exception. One helper `_give_up` factored out of `rounded_pow` (pow's texts unchanged); the warning names the operation (OC-5: the reverse ops' monotone branches name the elementary function), no numbers, and names the gmpy2 remedy only where gmpy2 returns the tight double. Cheap to undo.
