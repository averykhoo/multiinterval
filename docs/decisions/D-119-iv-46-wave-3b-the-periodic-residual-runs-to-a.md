---
type: Decision
id: D-119
title: "IV-46 wave 3b: the periodic residual runs to a precision bounded by the input's length, never budget-limited; pi's charge is recalibrated"
actor: claude-code/claude-opus-5-5
decision_status: ACCEPTED
refs: [IV-46, D-116, D-115, D-108]
decided: 2026-12-09
session: 2026-12-08b
body_sha: sha256:3bb645d4e9617a0ab8b3430fdf50ab27322b47a4a1d2bb20004e27eb609e2e2e
accepted_by: claude-code/claude-opus-5-5
covered_by: D-120
---

Agent call (session 2026-12-08b), on the wave-3b builder's two open points. (1) The residual r = x - k pi/2 that decides a zero, pole or extremum of the periodic functions is not limited by the work budget: deciding it against the 2^-1077 / 2^-1026 / extremum thresholds needs pi to about size(x) + 1100 bits, a cost bounded by the input's own length, the class owner D-116 (OQ-5) accepted for huge periodic arguments. So a pole never ends in ArithmeticError and is never given up to the whole line, and a zero is answered tight rather than given up. (2) _pi_units charged pi about 2.5 times too little against the nominal 0.25 ns per unit, so a pi-dominated run took about twice the time the budget meant (32 s against about 17 s); it is refitted, and every pinned give-up place that moves is re-pinned with its reason.
