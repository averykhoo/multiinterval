---
type: Decision
id: D-106
title: RISK-2 fallback gives up at a precision cap, not a timeout; outward double plus PowerLimitWarning
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [D-105, D-103, IV-5, IV-45]
decided: 2026-12-08
session: 2026-12-08a
body_sha: sha256:241354e2cd3ab5083a52435d4d16f188ba3e41f736fc07f1bf8ae0845dafc8cf
accepted_by: claude-code/claude-opus-5-5
covered_by: D-113
---

Agent call (session 2026-12-08a) on D-105's open question, "some threshold of time vs ulps? or ... some timeout".

**The give-up point is a precision cap, not a wall-clock timeout.** Once the capped attempts fail (ziv past its cap and exact_pow past its limit), `rounded_pow` stops at the last enclosure, which already rounds to two adjacent doubles, returns the outward one (the lower for DOWN, the upper for UP), and warns `PowerLimitWarning`. The result is still a valid bound, at most one ulp looser than the tight one.

Why not a timeout: the library's answers would then depend on the machine and its load, so the same call could give different bounds on two runs, and the fuzz profile, CI, the pinned tests and the gmpy2 backend comparison could not pin them. A precision cap costs a bounded, measurable amount of work and gives the same answer everywhere. The cap's value is set by measuring the worst case (the builder reports seconds per cap).

Cheap to undo: a timeout can be added on top later without changing the result type.
