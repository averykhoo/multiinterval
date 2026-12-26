# Second opinion on five recommendations (fable2), 2026-12-23c. Read-only on the repo; written as I go.
Scripts: /tmp/claude-0/s/345733957110/scratchpad/f2/ ; v2.1.1 exported to .../scratchpad/v211 ; prototype copy .../scratchpad/proto

## 2. nested derivative: REAL, old (same on v2.1.1). RAN (f2/nest.py, f2/n2.py; both trees give the same):
- derivative(lambda x: x * derivative(lambda y: x * y, 1), 3.0) -> [4.0]; the function is x*x, true 6.  (the review's "4 for 6")
- smallest: derivative(lambda x: x * derivative(lambda y: x + y, 1), 1) -> [2], true 1 (in the module docstring and pinned by
  tests/test_autodiff.py::test_a_nested_derivative_is_not_supported)
- the coordinator's shape, inner not using the outer x: x * derivative(lambda y: y**3, 1.0) at 1.0 -> [3.0], RIGHT. correct nested use exists.
- second fault, no Dual of the outer meets the inner: x * derivative(lambda y: y*y, x.value) at 3 -> [6], true 12 (x.value is a bare set).
- a true second derivative already raises: derivative(lambda y: y**3, x) -> TypeError (Dual is not a point).
- PROTOTYPE of the error (RAN; scratchpad/proto/multiinterval/autodiff.py, +27 -7 lines, not in the repo): derivative() and the
  n plain passes seed a one-part `_Tangent` with its own `_Pass` (the owner tag gradient's one pass already has); a tangent
  meeting another running pass's, or returned to the wrong pass, raises a TypeError subclass. Result: all five "outer Dual in
  the inner function" cases raise; the constant-inner cases still give [6] and [3.0]; `x.value` cases unchanged (still wrong:
  [6] for 12, no tag can see a bare set).
  tests: `pytest tests/test_autodiff.py tests/test_gradient.py tests/test_solve.py tests/test_solver.py -n 3` on the prototype:
  25 failed, 789 passed; every failure is a test that pins the wrong nested answer (test_a_nested_derivative_is_not_supported,
  22 of test_nested_gradients_are_the_plain_passes, ..._cost_about_the_plain_passes, test_solve::test_a_gradient_inside_a_system).
  speed (f2/bench.py, noisy shared cores, two runs each): derivative of a 6-op function 680-1000 us before, 665-680 after; a 2-op
  one 129-137 -> 147-152 us (about +10%); newton 8-10 ms -> 7-11 ms. No visible cost beyond the smallest functions.
- READ: autodiff.py docstring and README l.208 document the limit; solver.py l.109 says zeros can be lost.
- "correct fix" (levels that really nest): the inner result would have to carry the outer derivative, i.e. a Dual whose parts are
  Duals. `Dual.__init__` refuses anything but sets, and the chain rules (970 lines: magnitude guards, `.cuts`, decorations) read
  sets. That is a new feature (higher derivatives), not a fix; not for 2.2.0.
VERDICT 2: AGREE WITH CHANGES, 85%. Raise only when Duals of two running derivatives meet (tag), NOT on every derivative
called inside another: the blanket form breaks correct code (inner independent of the outer variable) and needs thread-local
state. Keep the README sentence for the `x.value` form, which stays silently wrong.

## 3. D-153 item 3, fma with a {0} factor: REAL as a change, NOT a fault. RAN (f2/r3.py, r3b.py; current | v2.1.1):
- M(0.2,1).fma(0, M(F(-4,5),8)):  [-0.8, 8] | [-4/5, 8]        (the reported case; F(-0.8) < F(-4,5), so the float is the outer one)
- M(0.2,1).fma(0, M(1, F(44,5))): [1, 8.8]  | [1, 44/5]         (same at the top: the double 8.8 is above 44/5)
- M(0.2,1).fma(0, M(F(4,5),8)):   [4/5, 8]  | [4/5, 8]          (the double 0.8 is inside, so the exact end is the outer one)
- M(0.2).fma(0, c):               [-0.8, 8.0] | [-0.8, 8.0]     (a float point a: BOTH versions give floats; 2.1.1 already did this)
- M(0.2)*0 + c:                   [-0.8, 8.0] | same;  M(0.2,0.5)*0 + c: [-0.8, 8.0] | same
- M(0.2)*0 = [0.0];  M(0.2,1)*0 = [0] (tie of 0.0 and 0 goes to exact, D-31);  so M(0.2,1)*0 + c = [-4/5, 8] only because the
  product forgot it had a float corner.
- the same rule in `+`, unchanged since 2.1.1: M(0.0,2) + c = [-0.8, 10]; (M(0.0)|M(1)) + c = [-0.8, 9].
READ: D-31 (OWNER, BUILT): "types come only from the operands ... a float operand makes a float"; "a tie goes to the exact type"
(tie = the same number). -0.8 and -4/5 are different numbers, python's `0.2*0 + Fraction(-4,5)` is the float -0.8, and the
new result holds it; 2.1.1's [-4/5, 8] left it out while giving [-0.8, 8.0] for the point 0.2: 2.1.1 was the inconsistent one.
VERDICT 3: DISAGREE, 75%. It is D-31 + "outermost corner" applied without exception; a "fix" would add a special case for a
zero factor to code just checked against 326,000 oracle calls, make fma([0.2,1]) and fma([0.2]) disagree again, and drop a
value python gives. a*b+c differing from fma is already accepted (D-156 item 3). Do: one CHANGELOG line, no code.
Would change my mind: the owner wants "an exact 0 factor wipes out floatness" as a rule; then M(0.2)*0 must become [0] too,
which is a D-31 change, not a small fix.

## 4. D-154 item 3, an underflowed zero times an overflowed factor: REAL. RAN (f2/r4.py; current | v2.1.1):
- derivative(lambda x: (1000 + x*1e-200*1e-200).exp(), M(1.0)):  [0.0], no warning | {} + IndeterminateResultWarning. true ~2e34.
  decorated: [0.0] dac | {} trv.  OutwardMultiInterval: (0, inf) in both (right).
- the same silent zero WITHOUT any overflow, in BOTH versions: derivative(lambda x: x*1e-200*1e-200*1e300, M(1.0)) = [0.0]
  (true 1e-100); (700 + x*1e-200*1e-200).exp() = [0.0] (true ~1e-96). The nearest class underflows silently, as floats do.
- what item 3 bought (pinned by test_a_zero_derivative_stays_zero_where_the_factor_overflows): gradient(lambda x, y: x.exp() + y,
  [1000, 2])[1] = [1]; in 2.1.1 a term constant in y took the y partial to {}. (1000 + x*0).exp(): [0.0] | {} + warning.
- TRIED the cheap fix "only an exact (int/Fraction) zero stays zero" in the prototype: it fails. (1000 + x*0).exp() at 1.0 goes
  back to {} and the pinned test fails ((x * 1e-320).rootn(-1) + y): a zero that is zero by structure becomes the float 0.0 as
  soon as a float value multiplies it (product rule: 1.0 * [0] = [0.0]). The type cannot tell a true zero from an underflow.
VERDICT 4: real; AGREE WITH CHANGES, 70%: do not hold 2.2.0 for a code fix. The right answer for the case is 2.1.1's:
{} with IndeterminateResultWarning (the factor is not known and the zero is not known). But getting it needs the derivative to
remember "zero because this term does not contain the variable" apart from "zero by arithmetic", through every chain rule and
the one-pass tangents: a design change in code that was just checked against 600,000 oracle points, for a case that needs an
underflow below 5e-324 and an overflow in one expression, in the class that promises no enclosure. The case with the real
traffic (a term constant in one variable) is the one item 3 fixed. Do now: one CHANGELOG/README line ("to nearest, a derivative
that underflowed to 0 counts as 0, even against an overflowed factor; use OutwardMultiInterval"), and a low-priority board item.
Risk of fixing now: moderate (touches every rule); risk of leaving: low, but it is a 2.1.1 warning that became a silent 0.

## 1 (and 3 again): what the tree does with "python's float answer beside an exact one". RAN (f2/r13.py, r1.py, r1b-d.py; current | v2.1.1)
T = 1/3. Each case has an all-exact corner and a corner with a float whose TRUE value is the same number, not a double:
- + point: {1/3, 0.25} + {0, 1/12}:          {[0.25],[1/3],[5/12]}            | {[0.25],[0.3333333333333333],[1/3],[5/12]}
- + end:   {[1/3,1], 0.25} + {0, 1/12}:      {[0.25],[0.3333333333333333, 13/12]} | {[0.25],[0.3333333333333333],[1/3, 13/12]}
- * point: {1/3, 0.5} * {1, 2/3}:            {[2/9],[1/3],[0.5]}              | {[2/9],[0.3333333333333333],[1/3],[0.5]}
- / point: {-1/2, 0.5} / {-3.0, 3}:          {[-1/6],[0.16666666666666666]}   | {[-1/6],[-0.16666666666666666],[0.1666...]}
- fma point: [0.2,1].fma(0, {-4/5}):         [-4/5]                           | [-4/5]
- fma end:   [0.2,1].fma(0, [-4/5,8]):       [-0.8, 8]                        | [-4/5, 8]
- fma end, no zero: {[1/3,1],0.25}.fma(1,{0,1/12}): {[0.25],[0.3333333333333333, 13/12]} | the same
- % point: {-5/2, 0.5} % -1/3:               [-1/6]                           | [-1/6]
So the CURRENT tree has one rule for every op: an isolated exact point stays alone (python's double of it is NOT a member);
at the end of a longer piece the outer of the corners wins, so the double IS the end when it lies outside. 2.1.1 was split by
op (+ * / kept both points; % and fma kept the exact one alone). The fma case of recommendation 3 is the same rule as
`+ end` above; "fixing" fma alone would make fma differ from + and - and from fma with a factor of 1.
D-156 item 4: [-1e23, 0] + (30, 1e22): (-1e+23, 1e+22) | [-1e+23, 1e+22). all-float twin [-1e23, 0.0] + (30.0, 1e22): closed in
both. But all-float is not uniform itself: [1.0, 2.0] + (1e-30, 5.0] = (1.0, 7.0] in both versions, though 1.0 + 1e-29 == 1.0.
READ ops.py `_sum_box`: the closed all-float end comes from `evaluate_box` trying points ("finds an end closed where
-1e23 + y rounds to -1e23 for every y it tries"); rounding.py l.67: "to nearest, the flags stay: conservative, not a promise".
RAN f2/diff1.py: 30,000 random calls of + - * / on sets of 1 to 3 pieces with one-decimal float / Fraction / int ends, same
seed on both trees; oracle = the op on two closed operand ends done exactly and rounded once if either is a float.
  results that differ: 27. such a value not a member: current 0, v2.1.1 4 (e.g. [1/10, 0.1] + [-4.2, -16/5] ended at -31/10
  and left out -3.1). Nothing lost that 2.1.1 had. (The first run used python's own `float + Fraction`, which rounds the
  Fraction first: 787 "losses" in both trees; that is not the library's rule, so "python's own answer" only means float op float.)
RAN f2/r5.py (D-149), six systems, current | v2.1.1 calls of F: 61|110, 78|109, 27|33, 60|244, 262|541, 57|78; the same
  zeros proved in each; unproved boxes 0|3 in one, the same in the others. (Part of the drop is IV-65's one call per jacobian.)
READ: README "stability" lists newton, solve, Dual, derivative, gradient, jacobian as provisional in 2.x, and promises of a
  nearest result only "within one ulp of the value". D-20 has no amendment naming D-149. elementary.py is unchanged since
  v2.1.1 (git diff --stat), so no CORE-MATH full check is owed.

VERDICT 1: AGREE WITH CHANGES, 75%. Keep D-149, D-150, D-156; all fit a minor release (CHANGELOG already names both visible
changes). Changes: (a) the owner should rule one sentence, since it is the only place a float op float answer of two closed
ends leaves a result: "an isolated exact point stays alone; at the end of a longer piece the outer corner wins" (D-150 item 2
= D-153 item 1). It is a reading of D-31's tie rule past its words (D-31: "of the same number"; -1/6 and its double are not),
and against D-138's stated reason. Either answer is defensible; the tree is at least uniform across ops now. (b) D-156
item 4 makes the mixed end open where its all-float twin is closed; fine by the documented "flags are conservative", but say
it is a known difference. (c) D-149 needs the owner's explicit yes (it replaces what he confirmed) and an amendment on D-20.

VERDICT 5: AGREE WITH CHANGES, 70%. Accept in bulk: D-122, D-125, D-126, D-134, D-138, D-139, D-144, D-148, D-151, D-155,
D-157 (with the overtaken-by-D-158 notes; D-152 item 3 too if narrow IV-75 lands). Put to the owner one line each, not in the
bulk: D-149 (replaces D-20 (f)); D-150 item 2 with D-153 item 1 (the sentence above); D-153 item 3 (no fix, see 3); D-154
item 3 (a 2.1.1 warning became a silent 0) and item 4 (the error); D-156 item 4; D-152 item 1 (READ only, not run: a compare
that runs out of budget answers {} with no warning, up to 17 s; D-116's owner words chose "closed and warn" for the same kind
of give-up). And accept only after the two builders' work is merged: IV-72/IV-81/IV-88/IV-75 change what D-134, D-144,
D-150, D-155, D-156 ("all-float operands keep the old flag"), D-157 describe.

MISSED by the recommendations:
1. 3 contradicts 1 as worded: the tree gives fma's -0.8 and `{[1/3,1], 0.25} + {0, 1/12}`'s 0.3333333333333333 by the same
   rule; fixing one is a special case. The real question is the point-versus-end sentence.
2. nested derivatives: IV-82's log says newton over such a function returned () for a function with a zero at 3, in the
   certified class. So the error is a soundness guard, not polish. 25 tests pin the wrong answers and must be rewritten.
3. the x.value form stays silently wrong whatever is built; only the docs can cover it.
