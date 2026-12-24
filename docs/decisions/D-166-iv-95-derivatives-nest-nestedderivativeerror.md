---
type: Decision
id: D-166
title: 'IV-95: derivatives nest; NestedDerivativeError only where the result cannot be told'
actor: claude-code/claude-opus-5-6
tasks: [IV-95]
decided: 2026-12-23
session: 2026-12-23c
decision_status: ACCEPTED
body_sha: sha256:8653b7b354c299d60874defe137b4dae9a677ad8725d86f993d63019cea8a2cc
supersedes: [D-160]
accepted_by: claude-code/claude-opus-5-6
covered_by: D-168
---

Derivatives nest to any depth (IV-95, approved in D-164): the function of a `derivative`, `gradient` or `jacobian` may use the `Dual` of an outer one that is still running, and may be taken at it. This replaces D-160's error for all but the cases below. Each run has its own tag; an op on Duals of two runs belongs to the one that began last, to which the other is a constant that carries its own derivative along.

The calls made in building it, for the owner's review:

1. An inner derivative that uses an outer `Dual`, or is taken at one, returns a `Dual`, not a set.
2. An inner derivative at a plain number takes the kind of the run it is in: Outward in `newton` and `solve` and under an `OutwardMultiInterval`, a `DecoratedInterval` under a decorated one. By itself it stays at a `MultiInterval`.
3. A `Dual` made outside a derivative, or kept from one that is over, is a constant in a later one. With `u = Dual.variable(5)`, `derivative(lambda x: x * u, 2)` was `[7]` in 2.1.1 and is a `Dual` of value `[5]`. This is a change without nesting too.
4. The Duals of a running derivative equal no others, so a function memoised with `lru_cache` gets each derivative its own answer.
5. The second derivative of `abs` at 0 is the empty set, trv.
6. `newton` and `solve` confirm a zero at a point by decorated values where the function takes derivatives, so none is claimed unique where the function is undefined.

Still `NestedDerivativeError`: `newton` or `solve` whose function uses an outer `Dual`; a `Dual` made by hand that may be of either derivative (the check is cautious and can refuse a harmless one); returning a `Dual` of a derivative that is still running in another thread.

Known limits, documented: an outer `x.value` used as a bare set in the inner function is silently wrong; an `lru_cache` shared between `MultiInterval` and `OutwardMultiInterval` calls can make `newton` lose zeros (the same in 2.1.1 without nesting; `typed=True` avoids it). Not documented, both rare: a worker process or an asyncio task first started inside a derivative keeps its kind for later derivatives there; and a hand-written cache keyed by `x.value` that keeps Duals gives a second derivative of `[0]`, `[27]` in 2.1.1.

Checked by a second agent in two rounds: the first failed it (lost zeros at plain numbers, memoised functions, a false unique), the second passed it with the notes above.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** accepted with one change (D-168, IV-96): a Dual kept from a derivative that is over raises NestedDerivativeError in a later one, where call 3 has it a constant; one made by hand outside stays a constant
