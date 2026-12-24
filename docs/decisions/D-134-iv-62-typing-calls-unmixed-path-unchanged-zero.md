---
type: Decision
id: D-134
title: 'IV-62 typing calls: unmixed path unchanged; % zero follows python; // interior integers need both ends exact'
actor: claude-code/claude-opus-5-5
decided: 2026-12-12
decision_status: ACCEPTED
tasks: [IV-62]
session: 2026-12-12b
body_sha: sha256:b36da122057c90a0c8345d9eb331130204330f1a5d56f9eb08d4e53ea08f4029
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Agent calls made building IV-62 (builder claude-code/claude-opus-5-5, coordinator session 2026-12-12b); PROVISIONAL until the owner reviews them. Evidence: docs/evidence/IV-62-64-67-verify-2026-12-12.md.

1. All-float operands keep the old path bit for bit. Strict per-corner typing would also make an exact 0 at a split point exact (as D-32 would suggest); left out.
2. `%`: the 0 a box reaches is a float when the box has a float end, as in python (`0 % 2.5` is `0.0`); a value computed only from exact ends stays exact. So `O(0, 5.5) % F(3,7)` is `[0.0, 3/7)` and `[10/3] % [1/2, 1.5]` is `[0.0, 10/9)`. The verifier notes this is not consistent with itself nor with fma's "only all-exact corners stay exact"; options: (a) keep, (b) make that 0 exact too, (c) round everything a float touches (D-32 read literally). Coordinator recommends (a) for now.
3. `//`: an integer stays exact if it is the floor of an exact quotient end; an integer strictly between the two ends needs both ends exact (D-31); the limit at an infinite divisor is a float iff the dividend has a finite float end.
4. Nearest class: when a nearest-rounded piece merges onto an exact end, the kernel's tie rule gives it the exact type with the union's flag; values unchanged.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** item 1 is overtaken by D-158: all-float `+ - * / %` to nearest no longer keep a gap the exact result lacks (IV-72, D-161). Outer ends of all-float results are still as before; IV-93 lists closed ends that can be missing by one double.

- **2026-12-23c (claude-code/claude-opus-5-6):** IV-93 (D-171, 2026-12-24): an approved exception to item 1: all-float sin, cos and the periodic reverse hulls to nearest now keep a closed end's own answer. % and // stay as they were, documented.
