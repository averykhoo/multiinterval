---
type: Task
id: IV-79
title: minimum, maximum and cos let the order of the operands decide a tie between an exact and a float end
brief: two confirmed bugs with tried fixes
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

Two older bugs of one kind, found and confirmed while IV-78 was built and verified (2026-12-22): where an exact and a
float value tie, the order of the operands or of the ends decides.

## 1. minimum and maximum

`M(1.0).minimum(1)` is `[1.0]`, `M(1).minimum(1.0)` is `[1]`; against D-31, D-32 and README's values section. values never
differ, only the type (2095 of 15445 random pairs for minimum, 2159 for maximum). also in OutwardMultiInterval,
DecoratedInterval, np.minimum, maximum, fmin, fmax. cause: `ops.py` `MIN` and `MAX` use python's min and max, which return
the first argument on a tie. a tie-aware `fn` is not enough: it makes an end exact that only the float reaches (608 cases).

tried fix: the set identity, as D-32 does for abs, with the `apply_binary` call kept for an empty operand (its warning):
minimum is `union(intersection(a, (low, b[-1])), intersection(b, (low, a[-1])))` with `(low, high) = kernel.REALS`,
maximum the mirror. order-free and value-equal on all 15445 pairs; 0.17 ms against 59 ms for 100 x 100 pieces.

## 2. cos over a piece `[-a, a]`

`M(-1.0, 1).cos()` is `[0.5403023058681398, 1]`, `M(-1, 1.0).cos()` is `(0.5403023058681397, 1]`: here an end moves. cause:
`functions.py` `lower_end`, `return self.end(a, a_closed or b_closed, want)` under `a == -b` always evaluates the first end.
tried fix: `x = a if a_closed > b_closed or a_closed == b_closed and not is_float(a) else b`, then `self.end(x, ...)`.
sign asymmetries fell from 2469 to 0 over 35296 pieces.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: both fixed, verified by another agent (PASS-WITH-NOTES), its CHANGELOG note applied; what it found besides is a new task
  residual risk: none
