---
type: Task
id: IV-95
title: 'Nested derivatives: give the true value, not an error; second derivatives'
pri: NOW
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

Make nested derivatives right instead of an error: a derivative, gradient, jacobian, newton or solve whose function uses the Dual of an outer running one gives the true value, and second derivatives work. The owner approved it for before 2.2.0 (D-164): the error of IV-90 only stops wrong answers.

## Traps

Start with a small working version and report if it hits a wall. The chain rules read sets: the magnitude guards, the quotient rule near 0, abs and sign, `.cuts`, decorations. A rule that cannot be nested safely keeps raising NestedDerivativeError, never a silent wrong value. Outward soundness: an enclosure of the true derivative; newton and solve must lose no zero. Un-nested results and their speed must not change. x.value inside stays outside of what can be seen.

## Read first

D-154, D-160; IV-90; multiinterval/autodiff.py; `.scratch/2026-12-23c/iv90-verify.md`

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: derivatives nest to any depth (D-166); verified in two rounds by a second agent; CI and fuzz run on the push
  residual risk: none
