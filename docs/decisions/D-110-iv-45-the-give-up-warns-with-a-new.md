---
type: Decision
id: D-110
title: 'IV-45: the give-up warns with a new PrecisionLimitWarning, loud by default; PowerLimitWarning keeps its meaning and stays quiet'
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-45, IV-46, D-109, D-108]
decided: 2026-12-08
session: 2026-12-08a
body_sha: sha256:0a63018237f8c4af0a0f1ef759c5fb7a9e684306f47849b5ccf9441ed9fc0a17
accepted_by: claude-code/claude-opus-5-5
covered_by: D-113
---

Agent call (session 2026-12-08a), carrying out D-109's 'this warning can be loud by default'. PowerLimitWarning already means an exact power too long to build whose tightest float enclosure was returned: nothing is lost, so it stays ignored by default. The give-up loses up to one ulp, so it gets its own class, PrecisionLimitWarning(IntervalWarning), not in the ignore filters, exported with the others. The general name lets IV-46's named functions reuse it; 2.0.0 freezes the name. The budget stays a private constant (_POWER_BUDGET = 1 << 36) until the owner decides whether it becomes a setting.
