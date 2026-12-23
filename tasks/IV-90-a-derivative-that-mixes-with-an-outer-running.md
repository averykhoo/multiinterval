---
type: Task
id: IV-90
title: A derivative that mixes with an outer running derivative raises instead of giving a wrong answer
pri: NEXT
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

Raise a TypeError subclass where Duals of two running derivatives meet. Today the wrong answer is silent, in 2.1.1 too: derivative(lambda x: x * derivative(lambda y: x + y, 1), 1) gives [2], true 1.

## Traps

Not a blanket ban: an inner function that does not use the outer variable is right today and must stay so. The x.value form stays silently wrong (a bare set carries no tag): keep it documented. About 25 tests pin the wrong answers.

## Read first

.scratch/2026-12-23c/fable2.md section 2; multiinterval/autodiff.py (_Tangent, _Pass)

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: NestedDerivativeError where two running derivatives mix (9db1a7c, 958e61d); verified by a second agent, one regression found and fixed
