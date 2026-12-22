---
type: Task
id: IV-82
title: 'Bug hunt 5: derivatives of u ** v, asinh, acosh, tanh and coth cancel or overflow, values outside a domain, nested derivatives'
brief: five in autodiff.py, each confirmed, three with a tried fix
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

Found by the fifth bug hunt of session 2026-12-22a at 5839773; the verdict under each is a second agent's.

## 1. Derivative of u ** v with a set or Dual exponent is 0, inf or empty in MultiInterval when u ** v leaves the doubles, though the derivative is an ordinary double

```python
from multiinterval import MultiInterval as M, derivative, gradient
for v in (1e-170, 1e170, 1e-320):
    print(derivative(lambda x: x ** M(2.0), M(v)), derivative(lambda x: x ** 2.0, M(v)))
print(derivative(lambda x: x ** M(0.5), M(1e-320)), derivative(lambda x: x ** 0.5, M(1e-320)))
print(*gradient(lambda x, y: x ** y, [M(1e-170), M(2.0)]))
```

Got: [0.0] [2e-170]
[inf] [2e+170]
{} [2e-320]
[inf] [5.0000278322756814e+159]
[0.0] [0.0]

Expected: The first column equal to the second to rounding: 2e-170, 2e+170, 2e-320 and 5.00003e+159. The gradient's x partial should be 2e-170; its y partial, about -3.9e-338, is rightly 0.0.

Real: True. REAL, not a duplicate. Every line reproduces. 60-digit decimal arithmetic gives 2e-170, 2e+170, 2e-320 and 5.0000278322756814e+159, the values of the number-exponent branch, and about -3.9e-338 for the y partial, so 0.0 is right there. This is the defect class of IV-76 item 3 / D-151, but IV-76, the CHANGELOG and D-151 name only quotients, reciprocal and rootn(-n). D-126 does not make it intended: it covers a derivative that itself overflows, and here the derivative is an ordinary double. OutwardMultiInterval still encloses, but uselessly wide: (0, 9.9e-154), (3.6e138, inf), (0, inf). SEVERITY: low to moderate. A plain wrong number or {} in the nearest class, but only for a set or Dual exponent at extreme magnitudes. A small everyday symptom has the same cause: derivative(lambda x: x ** M(2), M(3)) is [6.0], not the exact [6].

Cause: multiinterval/autodiff.py:533-537, _pow: value * (v' log u + v u' / u). u ** v under- or overflows (or v u' / u overflows) before the two factors cancel. Naming u twice also makes it wider than needed on sets.

Fix: Tried on a scratch copy: a helper _pow_rule(u, v, value, du, dv), applied part by part to a _Tangent as _quotient_rule does. If dv is exactly [0], return v * u ** (v - 1) * du. If du is exactly [0], return value * (dv * u.log()). Otherwise keep the present formula while _in_range((value,), (v, du), (u,)), else use value * dv * u.log() + v * u ** (v - 1) * du. All four derivatives and the x partial (2e-170) come out right, x ** M(2) at 3 is exactly [6], and the outward results are tight. test_autodiff, test_gradient and test_solver pass (375, together with the fixes for the asinh/acosh and tanh/coth reports). On 150 random decorated outward boxes per function, x ** x, x ** (x + 1) and 2 ** x were unchanged and set exponents were the same or tighter, none wider. One behaviour change: x ** M(2) at u = 0 now has derivative 0 (com), where it was empty (trv), as x ** 2.0 already has. The case where both u and v vary and the product is out of range was not tested separately.

## 2. Derivative of asinh and acosh is exactly [0] for abs(x) > 1.35e154, and newton cannot prove a simple zero there

```python
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, derivative, newton
print(derivative(lambda x: x.asinh(), M(1e200)), derivative(lambda x: x.acosh(), M(1e200)))
print(derivative(lambda x: x.asinh(), O(1e200)))
print(*newton(lambda x: x.asinh() - 461, M(1e199, 1e201)))
print(*newton(lambda x: x.log() - 461, M(1e199, 1e201)))
```

Got: [0] [0]
(0, 7.458340731200208e-155)
Root(interval=OutwardMultiInterval.parse('(8.104498789632487e+199, 8.104498789632489e+199)'), unique=False)
Root(interval=OutwardMultiInterval.parse('(1.6208997579264974e+200, 1.6208997579264978e+200)'), unique=True)

Expected: [1e-200] [1e-200], an outward enclosure a few ulps wide, and unique=True for the simple zero of asinh(x) - 461, as log gets at the same scale. acosh(x) - 461 also comes out unproved.

Real: True. REAL, not a duplicate (IV-76 and D-151 cover only quotients). All reproduced. The independent value of both derivatives at 1e200 is 1e-200, and sinh(461) = 8.104498789632489e+199, so the root is right and only the uniqueness proof is lost. acosh(x) - 461 is unproved too. The outward enclosure (0, 7.5e-155) is sound but far too wide. The nearest class returns an exact int 0, which reads as certain. No decision or document makes this intended. SEVERITY: low. It needs abs(x) above about 1.3e154; newton loses only unique=True, never a zero. CORRECTION to the report: the side example (x.asinh() * 2).exp() at 1e155 is not cured by this fix. It goes from {} to [inf], because the value itself, about 4e310, overflows; that is the ordinary nearest-class overflow D-126 accepts. SIBLING: Dual.atan and Dual.acot (autodiff.py:413 on) square u too, and atan at 1e160 gives an exact [0] where the truth is the subnormal 1e-320. That matters much less.

Cause: multiinterval/autodiff.py:441-442 (asinh, 1 / (u ** 2 + 1).sqrt()) and :444-445 (acosh, 1 / (u ** 2 - 1).sqrt()): u ** 2 overflows to inf, although the root of it is an ordinary double.

Fix: Tried: asinh as 1 / u.hypot(_constant(u, 1)). acosh keeps the present form while _in_range((u, u)), else uses 1 / ((u - 1).sqrt() * (u + 1).sqrt()). Keep that guard: used everywhere, the split form would lose exact results such as acosh'(5/3) = 3/4. Results: [1e-200] for both, outward (9.999999999999998e-201, 1.0000000000000001e-200), and newton proves both zeros unique. The three test files pass; on random ordinary boxes acosh was unchanged and asinh the same or tighter, decorations unchanged.

## 3. Derivative of tanh and coth is [0.0] in MultiInterval from about abs(x) = 19 up, though the true value is an ordinary double

```python
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, derivative
print(derivative(lambda x: x.tanh(), M(20.0)), derivative(lambda x: x.coth(), M(20.0)), M(20.0).sech() ** 2)
print(derivative(lambda x: x.tanh(), M(18.0)), M(18.0).sech() ** 2)
print(derivative(lambda x: x.tanh(), O(20.0)))
```

Got: [0.0] [0.0] [1.6993417021166355e-17]
[8.881784197001252e-16] [9.278091320974275e-16]
(0.0, 2.220446049250313e-16)

Expected: tanh'(20) = 1.6993417021166355e-17, coth'(20) = -1.69934...e-17 and tanh'(18) = 9.278091320974275e-16, with the outward result a few ulps wide.

Real: True. REAL, not a duplicate. Reproduced; independent 60-digit values are tanh'(20) = 1.6993417021166355e-17, coth'(20) = -1.6993417021166355e-17 and tanh'(18) = 9.27809132097427e-16. The library gives 0.0, 0.0 and 8.88e-16 (4% off). The nearest class is documented as not an enclosure, so no soundness promise is broken, but 'to nearest' does not lead a user to expect total cancellation, and no document mentions it. OutwardMultiInterval encloses, as (0.0, 2.2e-16). SEVERITY: moderate, and the most likely of the five to be met: abs(x) near 19 is an ordinary argument, accuracy already decays below that, and a zero slope can mislead a caller.

Cause: multiinterval/autodiff.py:425-427 (tanh) and :429-431 (coth): the factor is 1 - r ** 2 with r already rounded to 1 or next to it, so all digits cancel.

Fix: Tried: tanh's factor is self._value.sech() ** 2, coth's is -(self._value.csch() ** 2). Results: [1.6993417021166355e-17], [-1.6993417021166355e-17] and [9.278091320974275e-16], and the outward tanh'(20) is an ulp or so wide. coth at 0, at inf and on sets across the pole gives the same sets as before to an ulp or so. The three test files pass. On 150 random boxes coth was never wider; tanh was tighter in 14 and wider by more than 5% in 8, the one looked at being a point box one ulp wider (3 ulps for 2); decorations unchanged. Add a nearest-class accuracy test, since the present tightness tests use only the outward class.

## 4. Outside the domain of log, log2, acosh, atanh, log1p and acoth the derivative is a number, while sqrt and x ** 0.5 give {}

```python
from multiinterval import MultiInterval as M, derivative
print(derivative(lambda x: x.log(), M(-1)), derivative(lambda x: x.sqrt(), M(-1)), derivative(lambda x: x ** 0.5, M(-1)))
print(derivative(lambda x: x.log(), M(-2, 1)))
print(derivative(lambda x: x.acosh(), M(-3)), derivative(lambda x: x.atanh(), M(3)), derivative(lambda x: x.log1p(), M(-3)), derivative(lambda x: x.acoth(), M(0)))
```

Got: [-1] {} {}
{ [-inf, -1/2] , [1, inf] }
(0.35355339059327373, 0.3535533905932738) [-1/8] [-1/2] [1]

Expected: {} at points outside the domain, and [1, inf] for log over [-2, 1] (log' is never negative). Otherwise the docstring should say that values from outside the domain can be included.

Real: True. REAL as a wording and tightness defect, not a duplicate. All outputs reproduced. The result is still a superset of f' where f is differentiable, so the README's 'encloses' holds, and the value is empty or decorated trv there, so newton and solve are not misled. What is false is the module docstring's 'a derivative formula is undefined exactly where its op is not differentiable': 1/u is defined at u = -1. IV-76 removed such a wrong-signed value from rootn(-2) (the comment in Dual.rootn says so), so the functions are inconsistent, but no decision promises removal in general. SEVERITY: low. The practical harm is a bare derivative such as [-1] for log at -1 with nothing to show that f is undefined there, and a needless negative piece for log over [-2, 1].

Cause: multiinterval/autodiff.py:19-20 (the docstring sentence), and the factors that ignore the op's domain: log (:369), log2 and log10 just below it, log1p (:382), acosh (:444), atanh (:447), acoth (:450).

Fix: Docs, the smallest: replace 'is undefined exactly where its op is not differentiable' with 'is undefined, or not continuous, where its op is not differentiable inside its domain; at points outside the domain (log at -1) the formula may still give values, so the set can hold values that belong to no point of f; the value is empty or trv there'. One such sentence in the README bullet would help. Optional code fix, not tried: clip u to the op's closed domain before computing the factor, with decoration trv when something was cut off. That gives {} at -1 and [1, inf] over [-2, 1], but touches seven methods and needs a decorated-aware helper.

## 5. A nested derivative that uses the outer variable counts the outer's derivative as its own, and no user document says so

```python
from multiinterval import derivative
# the inner function is y -> x + y, whose derivative in y is 1; so f(x) = x and f'(1) = 1
print(derivative(lambda x: x * derivative(lambda y: x + y, 1), 1))
```

Got: [2]

Expected: [1], or an error, or a sentence in the README or in the docstring of derivative or gradient saying to use x.value inside an inner derivative.

Real: True. REAL (perturbation confusion). f(x) = x * d/dy(x + y) = x, so f'(1) = 1, and the library gives [2]. The behaviour is known to the maintainers only in docs/evidence/IV-65-vector-jacobian-2026-12-22.md:30-31 and the comment at tests/test_gradient.py:416-418. tests/test_gradient.py pins it as 'what the plain passes give'. No README, CHANGELOG, docstring, task or decision tells a user or rules it intended, and gradient's docstring speaks of using 'the Dual inside another gradient's function' as if it were supported. So the missing documentation is not a duplicate. SEVERITY: more than a pure docs matter, though rare. It is silently wrong in the certified class as well, and it can lose a root: with an inner point chosen to match x's kind (one(x) = DecoratedInterval(O(1)) for a Dual or DecoratedInterval, else O(1)), newton(lambda x: x * derivative(lambda y: x + y, one(x)) - 3, M(0, 10)) returns () although the function is x - 3 with its zero at 3. That breaks newton's promise to hold every zero. Written naively, newton raises TypeError for mixing kinds, so it takes deliberate effort to reach. CORRECTION to the proposed remedy: 'use x.value inside' is not a safe general recipe. It cures this repro ([1]), but it drops the inner result's dependence on x: derivative(lambda x: x * derivative(lambda y: x.value * y, 1), 1), where f = x * x, gives [1] and the truth is 2.

Cause: multiinterval/autodiff.py:219 (_coerce returns any Dual as it is) and derivative() at :540: a Dual carries no tag saying which variable its derivative belongs to, so an outer Dual (x' = 1) used inside an inner function is added to the inner derivative. The inner result is also a bare set, so the outer derivative through it is lost.

Fix: Docs, the smallest: say in the docstrings of derivative and gradient and in the README's autodiff bullet that nested derivatives are not supported when the inner function uses an outer Dual: the outer's derivative is counted as the inner's, the result is wrong and not an enclosure, and newton and solve over such a function can lose zeros. Mention x.value only as giving the right inner value while its dependence on x is lost. Better, as a separate task needing the owner's call: raise an error when Duals of two different running derivative calls meet, by an owner tag like the one _Tangent has for one-pass gradients. That changes the results pinned by test_nested_gradients_are_the_plain_passes. Neither was tried.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: merged b3a3c06 and ab2be20 with the verifier's notes (D-154); an error for nested derivatives is the owner's call
  residual risk: none
