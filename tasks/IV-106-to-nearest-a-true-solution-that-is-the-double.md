---
type: Task
id: IV-106
title: To nearest, a true solution that is the double at an open rounded end is left out of a reverse op's result
brief: "all-float c too, 2.1.1 the same; would change the rule for open ends: the owner's call"
pri: NOW
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-26e
updated: 2026-12-26e
status: deprecated
closed: 2026-12-26e
---

Where an end of the exact result is open and rounds onto a double that itself solves the equation, the end stays open and the double is left out: 74 of 1268 random all-float calls, 0 of 1400 all-exact (IV-104's builder, gmpy2 at 500 bits, 2026-12-25; .scratch/2026-12-23c/IV-104-build.md). Not from IV-87: 2.1.1 does it too. Repairing it changes how open ends round to nearest (D-26, D-31).

## Traps

## Read first

D-26, D-31, D-155; multiinterval/functions.py reaching, _settled

## Log

- 2026-12-26a (claude-code/claude-opus-5-6): Owner, 2026-12-26 (D-175): do it, after 2.2.0, as 2.3.0's main change. The rule at fault is D-47's 'an open end stays open' to nearest, not D-26. It is forward too: M.parse('(1.0, 2.0)') / 10 is (0.1, 0.2) though the double 0.1 is above 1/10. Fable's prototype (.scratch/2026-12-25-rules/protoB.py): close an open float end when its double is in the exact set; 12000 of 12000 forward calls right, no double outside the exact set added in reverse; 115 tests in 8 files encode the old rule. Not checked: periodic reverse, pow, atan2, modulo against an independent oracle, the cost.
- 2026-12-26d (claude-code/claude-opus-5-6): The study and prototype are now tracked: docs/evidence/IV-106-open-end-rule-study-2026-12-25.md. Every .scratch path of 2026-12-22 to 2026-12-26 named on the board is on the branch archive/cloud-2026-12-26, as scratch/<same path>.
- 2026-12-26e (claude-code/claude-opus-5-6): Owner, 2026-12-26, on the slowdown of open ends: "If speed isn't easily solvable make a task for it and we can handle that separately". So the cost does not hold IV-106; what the fix round leaves becomes its own task, with the measured figures.
- 2026-12-26e (claude-code/claude-opus-5-6): closed: Built in d09eff1 (test oracle fix 4c8841c): an open rounded end closes when its double is in the exact result; ci, macos and fuzz x10 green at a28fc25
  residual risk: none
