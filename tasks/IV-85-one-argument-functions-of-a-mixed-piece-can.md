---
type: Task
id: IV-85
title: one-argument functions of a mixed piece can leave out the value at a closed exact end by one double
brief: the fault of IV-83 in sqrt, log, atan, tanh and most others; tried fix
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-23
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

Found by the sixth bug hunt of session 2026-12-22a at a11dd88; the verdict under each is a second agent's.

## To nearest, sqrt, log, atan, tanh, coth and most other one-argument functions of a mixed float/exact piece can leave out the value at the closed exact end by one double (the IV-83 / IV-84 fault, still in the unary functions)

```python
from fractions import Fraction as F
from multiinterval import MultiInterval as M
A = M(F(49, 5), 9.8)        # 49/5 lies just below the double 9.8; both ends closed
s = M(F(49, 5)).sqrt()
print(A.sqrt(), s, s.issubset(A.sqrt()))
print(F(3.1304951684997055) ** 2 < F(49, 5))   # so sqrt(49/5) is above the only point returned
B = M(2.3, F(23, 10))
t = M(F(23, 10)).atan()
print(B.atan(), t, t.issubset(B.atan()))
print(A ** F(1, 2), A.rootn(2))
```

Got: [3.1304951684997055] (3.1304951684997055, 3.130495168499706) False
True
[1.1606689862534056] (1.1606689862534054, 1.1606689862534056) False
[3.1304951684997055] [3.1304951684997055]
The image of a closed exact end is missing, and the result is a single double that the exact value does not equal.

Expected: The result holds the float end's double and the exact end's enclosure: A.sqrt() is [3.1304951684997055, 3.130495168499706) and B.atan() is (1.1606689862534054, 1.1606689862534056]. This is the rule D-153 gave fma, hypot, %, // and divmod: the outermost of the corners, each rounded by its own type.

Why: README 'functions': 'an irrational value of an exact operand is its tightest float enclosure'. The module docstring of multiinterval/functions.py says the same and adds 'so an exact operand never loses the true value'. D-153 (IV-83) and IV-84 treat this same loss as a bug in the two-operand ops. IV-81 covers only cos and sin. IV-83's follow-up lists **, 2 ** x, pow_rev, atan2 and the asin/acos clip as by design, so the A ** F(1, 2) line is by design and is shown only for comparison. I found no record that covers the monotone functions.

Cause, by reading: `_Function.between` and `monotone_piece` round only the low end DOWN and the high end UP. When the float end rounds to nearest past the exact end's value, `_settled` squeezes the piece to the float's double.

Rate on pieces [n/10, float(n/10)] ([n/100, float(n/100)] for atanh): sqrt 1126 of 3661, atan 1581 of 3712, coth 1998 of 3786, cbrt 1601 of 3828, tanh 1534 of 3690, log 532 of 3645, exp 159 of 3701. sec, csc, cosh, tan, cot and the rest lose values too; exp10 and sinh lost none. It needs the two ends within about an ulp of each other.

Nearest class only. The README promises enclosure for the outward class only, so the owner may rule this by design, as IV-81 is waiting for.

Real: True. REAL. NOT A DUPLICATE. Low to medium: off by one double, nearest class only, and only when the float end and the exact end are within about an ulp of each other.

The repros behave as reported. An independent check with flint at 200 bits gives sqrt(49/5) = 3.13049516849970557..., above the only point returned, 3.1304951684997055. It gives atan(23/10) = 1.16066898625340562678..., strictly between ...054 and ...056, while the result is the single point ...056.

I swept 30 functions on up to 899 random pieces [q, float(q)] each and counted a loss when M(end).f() was not a subset of A.f():
- 26 of the 30 functions lose values.
- Examples: sqrt 171/462, cbrt 298/733, atan 357/724, tanh 350/707, coth 372/729, acos 324/893, log 221/486.
- sin 3/714, cos 5/723 and tan 1/722 also lose, on monotone pieces.
- Only sinh, csch, cot and sech were near zero (0, 0, 0 and 1).
- exp10 does lose values (48/710), contrary to the report.

Intent: no decision allows it.
- The docstring of functions.py says 'an exact operand never loses the true value'.
- D-153 fixed the same fault in fma, hypot, %, // and divmod.
- IV-83 lists as by design only **, 2 ** x, pow_rev, atan2, the asin/acos clip and round. The asin/acos losses here have no clip, so they are part of this bug.
- IV-81 covers only `lower_end` of cos and sin (a piece with one extremum inside). It is held because its fix retires a D-116 corner. The fix below does not touch that corner.
- README promises inclusion only for the outward class, so this is a consistency fault, not a broken README guarantee.

A ** F(1, 2) is by design (D-62).

Cause: multiinterval/functions.py:300-304, `_Function.between`, reached from `monotone_piece` (347), `periodic` (368) and `tan` (450). It rounds the low end DOWN and the high end UP, each by its own type. A float end rounded to nearest can pass the exact end's enclosure, and `_settled` (608) then squeezes the piece to one double or swaps the ends. The mixed branch of `segment` (functions.py:529) does the same for sec, csc and cot.

Fix: In `between`, and at functions.py:529, act only when `_rounds_directed` differs for the two ends:
1. If the two rounded ends crossed, swap them first.
2. For each CLOSED end, also take its image rounded the other way (high end DOWN, low end UP).
3. Keep the outermost value. On a tie, closed wins, then the exact type.

Tried on a scratch copy, about 20 lines:
- Losses fell to 0 for all 30 functions on the same sweep.
- A.sqrt() is [3.1304951684997055, 3.130495168499706) and B.atan() is (1.1606689862534054, 1.1606689862534056], as expected.
- 8000 all-exact and all-float calls were identical (same hash). I did not compare the outward class separately; the guard is never true there, because every end is directed.
- Mixed calls take roughly 10 to 40% longer.
- Step 1 is needed: without it the pinned test_rootn_ends_crossed_by_rounding fails.

I ran test_functions, test_mixed_operand_ends, the time tests, test_extreme_floats_functions and 12 more files: 4059 passed, 1 failed. The failure is tests/test_extreme_floats_functions.py::test_ends_are_sharp_where_monotone[acot], on (-1.5e-323, 0]. It demands that the float end alone give the nearest double, so mixed pieces need the same exemption IV-83 gave its test. The full gate was not run.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: merged 5f70f7c with the verifier's notes (CHANGELOG wording, the give-up case of exp, the asin/acos exception in the docstring); D-155
  residual risk: none
