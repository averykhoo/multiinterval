---
type: Decision
id: D-160
title: 'IV-90: a derivative that mixes with an outer running derivative raises NestedDerivativeError'
actor: claude-code/claude-opus-5-6
tasks: [IV-90]
decided: 2026-12-23
session: 2026-12-23c
decision_status: SUPERSEDED
body_sha: sha256:af73f8085968950c3eb24810d5ba4ec302e65dbcbda338d6bef6b9cfc22489d9
status: deprecated
superseded_by: D-166-iv-95-derivatives-nest-nestedderivativeerror.md
---

A `derivative`, `gradient`, `jacobian`, `newton` or `solve` whose function mixes the `Dual`s of two running derivatives raises `NestedDerivativeError`, a `TypeError` (IV-90, approved in D-159). The calls made in building it:

1. Nesting itself is not banned: an inner function apart from the outer variable works as before. An inner function may also return the outer `Dual` alone, or multiply it by the constant 0.
2. Some mixed uses gave the right answer and raise now, as `y * gradient(lambda a, b: a + b + x, [1, 2])[0]`: the tag cannot tell them from the wrong ones.
3. An outer `Dual` whose derivative happens to be zero at the point still varies (`x ** 3` at 0), so it raises too.
4. A `Dual` made by hand inside the inner function is right by itself and raises where it meets the outer one, unless its own derivative is zero there; that last case can still be silently wrong for a function that is not smooth.
5. Still silently wrong, documented: `x.value` inside the inner function, and an outer `Dual` made by hand or pickled. An inner `solve` of several variables raises a plain `TypeError`.
6. `copy.copy` and `copy.deepcopy` of a `Dual` return the same object (it is immutable).
7. Cost: about 15% on a derivative of two ops, within noise on larger ones.

Checked by a second agent with an exact oracle. Its first pass found a regression (a hand-made inner `Dual` gave a silent `[0]`), fixed before the merge into the branch; its second pass ran 27,010 mixed cases with no undocumented wrong answer, 13,259 cases that do not mix identical to before, and 278 solver problems with no zero lost. The agent's calls.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** overtaken by D-166 (IV-95): derivatives nest now, and the error stays only for the cases D-166 lists
