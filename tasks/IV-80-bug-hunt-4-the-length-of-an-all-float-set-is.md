---
type: Task
id: IV-80
title: 'Bug hunt 4: the length of an all-float set is not rounded once, X // 0 warns of an empty operand, TruthSet of a numpy bool'
brief: three small ones, each confirmed with a tried fix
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

Found by the fourth bug hunt of session 2026-12-22a at 32a4c1b; the verdict under each is a second agent's.

## 1. size.length of an all-float set with several pieces is not the exact length rounded to nearest: with two rays it can be off by a whole unit or be inf

```python
from multiinterval import MultiInterval as M
A = M.parse('(-inf, -1e16] | [-9999999999999998.0, 1.0] | [2.0, inf)')
B = M.parse('(-inf, -10000000000000000] | [-9999999999999998, 1] | [2, inf)')
print(A == B, A.size, B.size)
print(M.parse('(-inf, -1.7e308] | [-1.6e308, 1.6e308] | [1.7e308, inf)').size)
print(M.parse('[-3.0, -2.0] | [0.0, 1e16] | [10000000000000002.0, 10000000000000004.0]').size.length)
```

Got: True Size(rays=2, length=-2.0, points=1) Size(rays=2, length=-3, points=1)
Size(rays=2, length=inf, points=1)
1.0000000000000002e+16

Expected: length -3.0 on line 1, as the equal set with int ends gives. About -2e307 on line 2, where every finite end and the true length are doubles in range. 1.0000000000000004e+16 on line 3, since the exact length is 10**16 + 3 and float(10**16 + 3) is ...04.

Real: True. Reproduced at 32a4c1b; every expected value was confirmed with Fraction sums (-3.0, -1.9999999999999992e+307, 1.0000000000000004e+16). It contradicts the kernel.size docstring ('a length with a float end in it is a float, rounded to nearest').

Not a duplicate: IV-73 item 6 and its CHANGELOG line cover only mixed float and exact ends, so this is the case that fix left out. No decision makes it intended. D-134 item 1 (all-float operands keep the old path bit for bit) is about IV-62's arithmetic, % and //, not size. Because IV-72 still leaves changes to all-float results to the owner, mention this one to them as a visible change.

Seriousness: low to moderate. In 19743 random all-float sets (2 to 6 ends, 30% with two rays), 1651 had a wrong length. For bounded sets the error seen is in the last digits, e.g. '[-8.9, 4.3] | [5.1, 5.8] | [7.0, 8.2]' gives 15.099999999999998 instead of 15.1. The large errors (a whole unit, or inf) need two rays with cancelling ends. A set with one bounded piece is always right. Equal sets can get unequal sizes.

Cause: multiinterval/kernel.py:380-387: only the `floats and exacts` case skips the running sum. With all-float ends, `length += hi`, `length -= lo` and `length += hi - lo` round (or overflow) at every step. The exact `_mixed_sum` at kernel.py:389-391 is used only when both kinds of end were seen.

Fix: In kernel.size change both `if floats and exacts:` tests to `if floats:`, so any set with a measured float end goes through _mixed_sum; then update the comment on the `floats = exacts = False` line and drop the now unused `exacts`. Tried on a scratch copy: all three repros are right, 0 of 19743 random sets are wrong, and tests/test_kernel.py, test_modulo.py and test_relations.py pass (1162, with the other two fixes also applied). Cost: a 1-piece float set goes from 0.8 to 4.8 us, 1000 pieces from 0.34 to 2.8 ms. A single measured piece is already correctly rounded, so it could keep the fast path (not tried). Extend test_size_length_is_exact_and_rounded_once to assert the all-float case too.

## 2. X // 0 and divmod(X, 0) with a non-empty X also issue EmptySetPropagationWarning ('floor: the operand is empty'), so a filter that turns that category into an error raises on non-empty operands

```python
import warnings
from multiinterval import MultiInterval as M, EmptySetPropagationWarning, IndeterminateResultWarning
warnings.simplefilter('ignore', IndeterminateResultWarning)
warnings.simplefilter('error', EmptySetPropagationWarning)
print(M(5) / 0, M(5) % 0)
for f in (lambda: M(5) // 0, lambda: divmod(M(5), 0)):
    try:
        print(f())
    except EmptySetPropagationWarning as e:
        print('raised:', e)
```

Got: {} {}
raised: floor: the operand is empty, so the result is empty
raised: floor: the operand is empty, so the result is empty

Expected: {} from // and ({}, {}) from divmod, with only the IndeterminateResultWarning that / gives (divmod also gives %'s DomainClippedWarning). No operand is empty.

Real: True. Reproduced for MultiInterval, OutwardMultiInterval, DecoratedInterval, TimeDeltaInterval // TimeDeltaInterval(0), a float divisor and mixed float/exact operands. `/` and `%` do not do it. It also happens when the result is not empty: M(5) // (M(0) | M(inf)) is [0] and still warns 'the operand is empty, so the result is empty', which is false on both counts.

It contradicts the class docstring in errors.py ('an operand was empty'), D-40 (a tripwire for empty propagation) and AC-13 (1/[0] gives an IndeterminateResultWarning, an empty operand gives an EmptySetPropagationWarning). The module docstring's 'floordiv is floor(div(A, B))' defines values, not warnings, and no record accepts the extra warning. No duplicate found in tasks/.

Seriousness: low. The category is ignored by default and the values are right. It matters only to a user who installs the documented 'error' filter, who then gets an exception with a misleading message, or to one who records warnings.

Cause: multiinterval/modulo.py:521-530: floordiv passes the possibly empty internal quotient to the public floor(), at `parts.append(floor(quotient))` and, for mixed operands, through _typed_floor's `floor(quotient)`. steps.step (multiinterval/steps.py:114-116) then warns about its empty operand. ops.div has already warned with the true reason.

Fix: In floordiv, floor the quotient only when it is not empty: after `quotient = ops.div(a, finite_divisor)`, guard the `if per_end: ... else: ...` with `if quotient:`. An empty quotient adds nothing to the union. Tried on a scratch copy: // then gives only IndeterminateResultWarning in every case above, divmod gives that plus %'s DomainClippedWarning, really empty operands still warn once, values are unchanged, and tests/test_modulo.py passes. Add a test on the exact warning categories for X // 0, divmod(X, 0) and the {0, inf} divisor.

## 3. TruthSet accepts 1, 0 and numpy bools and equals TruthSet.TRUE, but bool() on it raises TypeError

```python
import numpy as np
from multiinterval import TruthSet
for v in (np.True_, 1):
    t = TruthSet([v])
    print(t, t == TruthSet.TRUE, hash(t) == hash(TruthSet.TRUE))
    try:
        print(bool(t))
    except TypeError as e:
        print('TypeError:', e)
```

Got: TruthSet prints TRUE and compares and hashes equal to TruthSet.TRUE, then: TypeError: __bool__ should return bool, returned numpy.bool (and 'returned int' for 1)

Expected: True for both, or a ValueError from the constructor, as TruthSet({1, 2}) gives

Real: True. Reproduced for np.True_, 1, 0 and 1.0: the object prints, compares and hashes as TruthSet.TRUE or FALSE, but bool() raises TypeError '__bool__ should return bool, returned numpy.bool' (or int, float). The docstring says bool() works on {T} and {F}, and the constructor accepts these values. No decision covers it (D-98 is pickling; IV-73 item 8 is `del`), so it is not a duplicate.

Seriousness: very low. The library's own comparisons build TruthSets from real bools through relations._truth_set, so only a hand-built TruthSet is affected. The failure is loud, never a wrong answer. .certainly, .possibly and ~ are not affected, since they use membership tests and `not`.

Cause: multiinterval/relations.py, TruthSet.__init__: the check `values <= {True, False}` works by equality, so it lets 1, 0, 1.0 and np.bool through, and they are stored unconverted. TruthSet.__bool__ then returns the raw element with `return next(iter(self.values))`.

Fix: Store real bools: in __init__, after the check, `object.__setattr__(self, 'values', frozenset(map(bool, values)))`. This also makes `.values` match its FrozenSet[bool] annotation. Tried on a scratch copy: bool() gives True, True, False, True for np.True_, 1, 0, 1.0, and tests/test_relations.py passes. Rejecting non-bools would also work but would break callers who pass numpy bools today.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: all three fixed, verified by another agent (PASS-WITH-NOTES), its speed note applied; size.length of all-float sets of several pieces changes visibly, in the close digest for the owner
  residual risk: none
