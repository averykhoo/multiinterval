---
type: Task
id: IV-76
title: 'Bug hunt 2: newton never returns or gives up on exact ends, derivative of x / c loses 1/c when c squared under- or overflows'
brief: four in solver.py and autodiff.py, one of them wording only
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

Found by the second bug hunt of session 2026-12-22a at a1fbe37, each confirmed by a second agent.

## 1. newton never returns on an exact piece with no double inside when the zero is irrational or multiple; max_steps does not stop it

```python
from fractions import Fraction as Q
from multiinterval import MultiInterval as M, newton
import signal
signal.alarm(30)   # kills the script; without it the call does not come back
s = Q(14142135623730950488, 10**19); w = Q(1, 10**18)   # sqrt(2) is inside [s-w, s+w], no double is
print(len(newton(lambda x: x*x - 2, M(s - w, s + w), max_steps=8)))   # returns at once
newton(lambda x: x*x - 2, M(s - w, s + w), max_steps=30)              # never returns; the same with the default max_steps
# the same with integer-scale ends:
# B = 10**20;   newton(lambda x: x*x - (B*B + 4*B + 5), M(B + 1, B + 5))
# B = 2*10**16; newton(lambda x: x**2 - (B*B + 2*B + 3), M(B + Q(1,2), B + Q(3,2)))
# B = 10**20;   newton(lambda x: (x - B - Q(7,3))**3, M(B + 1, B + 5))
```

Cause: multiinterval/solver.py:222-235: _point_in returns the exact Fraction midpoint when no double is in the piece. The newton loop (about lines 139-165) then has no stop on that path. A unique piece is pushed back while `narrowed != piece`, which stays true with an irrational zero in exact arithmetic. An unproved piece is pushed back while it halves and is wider than tol. The exact ends feed the next exact midpoint, so the sizes multiply every step.

Fix tried or proposed: In newton, when the step's point is not a float, round the narrowed piece's exact ends outward to a fixed relative precision and intersect with the piece: `if not isinstance(point, float): narrowed = _coarse(narrowed) & piece`. I used 128 significant bits and left degenerate pieces alone. This stays sound (superset of the step's result, still inside the piece) and `narrowed == piece` is reached.

Tried on a scratch copy with the default max_steps: the four cases return in 4, 3, 2 and 51 ms. The first three are proved unique (widths 3e-39, 2e-19, 5e-23). The triple zero comes out unproved at width 1.7e-13. test_solver, test_solve, test_autodiff and test_gradient pass. Only stopping a proved piece when no double is inside is not enough: it leaves the cube case hanging. Add the four repros as tests with a timeout.

## 2. newton and solve give up on a wide piece when its lower end is an exact number below the smallest double and its upper end is, or bisects down to, 1 or 2

```python
from fractions import Fraction as Q
from multiinterval import MultiInterval as M, newton, solve
tiny = Q(1, 10**400)
R = newton(lambda x: (x - Q(1,2))*(x - Q(1,3))*(x - Q(3,4)), M(tiny, 1))
print(len(R), R[0].unique, float(R[0].interval.wid()))
R = newton(lambda x: x - Q(3,2), M(tiny, 16))
print(len(R), R[0].unique, float(R[0].interval.wid()))
# with Q(1, 10**300) in place of tiny every zero is found and proved
R = solve(lambda x, y: (x - Q(3,2), y - x), [M(tiny, 2), M(0, 2)])   # about 30 s
print(len(R), any(r.unique for r in R), float(R[0].box[0].wid()))
print(len(solve(lambda x, y: (x - Q(3,2), y - x), [M(Q(1,10**300), 2), M(0, 2)])))
```

Cause: multiinterval/solver.py:259: `math.frexp(lo)` converts an exact lo to 0.0, whose exponent reads 0, so the 'middle exponent' of (1e-400, 1] is 2**0 = 1.0 and of (1e-400, 2] is 2**1 = 2.0, the piece's own upper end. _bisect (262-274) then finds the right half empty and returns None. newton (line 166) and solve (_choose, line 674) take None as 'cannot be split' and output the piece. No newton step ran either, because the piece counts as wide.

Fix tried or proposed: One line: clamp lo to the smallest double, as hi is already clamped to the largest: `math.frexp(max(float(lo), 5e-324))[1]`.

Tried on a scratch copy: every newton case finds all zeros proved, and solve returns 1 unique box in 0.02 s (was 5535 boxes in 20 s). The solver and solve tests pass. Optionally also let _bisect fall back to _point_in when a half is empty, as a second guard.

## 3. The derivative of x / c is empty in MultiInterval when c**2 underflows, though the derivative 1/c is an ordinary double; when c**2 overflows it is 0

```python
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, derivative, newton
print(derivative(lambda t: t / 1e-170, M(1.0)))
print(derivative(lambda t: t * (1 / 1e-170), M(1.0)))
print(derivative(lambda t: 1 / t, M(1e-170)))
print(derivative(lambda t: t / 1e200, M(1.0)))
print(derivative(lambda t: t / 1e200, O(1.0)), derivative(lambda t: t / 1e-170, O(1.0)))
print(*newton(lambda x: x / 1e200 - 3e-200, M(-10, 10)))
```

Cause: multiinterval/autodiff.py:259 (Dual.__truediv__) divides by `v ** 2` even when v is a constant, and :270 (Dual.reciprocal) by `self._value ** 2`. The square underflows to [0.0] (then x/[0] is empty, D-7), goes subnormal, or overflows. rootn with a negative n has the same shape through `1 / (n * r ** (n - 1))`.

Fix tried or proposed: For a constant divisor use u'/v: in __truediv__, `if not isinstance(other, Dual)` (tested before _coerce) return `Dual(u / v, self._carried() / v)`. In reciprocal, use `-(self._value ** -2)`, one correctly rounded power, instead of `-1 / self._value ** 2`.

Tried on a scratch copy: the results become [1e+170], [1e-200], [1e+160], with 1-ulp outward bounds, and newton proves the linear zero. test_autodiff, test_gradient, test_solver, test_solve, test_decorated and test_numpy_compat pass.

Not covered by that change: `1 / t` and `t.rootn(-1)` at 1e-170 are still {} instead of [-inf]. For a variable divisor, keep the v**2 form where v may hold 0 (its docstring explains the sign across a pole); `num * v ** -2` or u'/v - (u/v)(v'/v) where 0 is not in v would fix the rest. I did not try those two.

## 4. At a point where a sub-expression has a kink or a vertical tangent but f is differentiable, derivative is empty or a wrong number, against the stated enclosure

```python
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, derivative
print(derivative(lambda x: x.cbrt() * x, O(0)))              # f = x**(4/3), f'(0) = 0
print(derivative(lambda x: abs(x).sqrt() * x, O(0)))         # f = x*sqrt(|x|), f'(0) = 0
print(derivative(lambda x: x.cbrt() ** 3, M(0)))             # f = x, f'(0) = 1
print(derivative(lambda x: abs(abs(x) + x) - (abs(x) + x), M(0)))   # f = 0 everywhere, f'(0) = 0
```

Cause: Wording: multiinterval/autodiff.py:7-15 (module docstring) and README.md:201-204. The mechanism is the chain rule at a point where a sub-expression is not differentiable: cbrt and sqrt divide by [0], giving the empty set, and `abs` uses sign(0) = 0.

Fix tried or proposed: Docs only. State the enclosure for the points where every op of the expression is differentiable at its argument. Add that elsewhere f'(x) can be missing, even if f itself is differentiable there (x.cbrt() * x at 0 gives the empty set; nested abs can give another number), and that decorations of dac or better on both parts rule this out. Same qualifier in the README bullet. No code change.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: built, verified by another agent (PASS-WITH-NOTES), notes applied; CI and the x10 fuzz run on the branch after the push
  residual risk: none
