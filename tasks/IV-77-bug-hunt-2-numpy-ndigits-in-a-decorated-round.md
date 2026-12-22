---
type: Task
id: IV-77
title: 'Bug hunt 2: numpy ndigits in a decorated round, ints past 4300 digits in time sets and Size, the isotone promise is worded too strongly'
brief: three small ones; D-29's wording is the owner's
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

## 1. OutwardMultiInterval is not isotone "within one grid": with every end exact, A inside B can give f(A) outside f(B) wherever f is irrational at A's end and rational at B's (sqrt, rootn, pow, exp2/exp10, log, hypot)

```python
from fractions import Fraction as F
from multiinterval import OutwardMultiInterval as O
e = F(1, 10**30)
def show(A, B, f):
    print(A.issubset(B), f(A), f(B), f(A).issubset(f(B)), f(A).issubset(f(B).rounded()))
# all ends exact: one grid
show(O(F(1, 9) + e, 1), O(F(1, 9), 1), lambda s: s.sqrt())
show(O(6 + e), O(6, 7), lambda s: F(1, 3) ** s)
show(O(F(3, 7) + e), O(F(3, 7), 1), lambda s: s.hypot(F(4, 7)))
# a float piece of A in a float piece of B (the class docstring's stated condition), B's low end exact
show(O(1.0, 2.0), O(1, 2.5), lambda s: s + F(1, 3))
```

Cause: Wording at README.md:301, multiinterval/multi_interval.py:1079-1083 (class docstring), docs/criteria.md:30 (AC-15) and D-29. The mechanism: an op on exact operands gives an exact end where the value is rational and a rounded double where it is irrational, so one exact grid of inputs still gives two grids of results. tests/test_functions.py:410 test_isotone asserts the strict rule on exact operands and passes only because its generator does not draw ends within an ulp of each other.

Fix tried or proposed: Docs only: say that A in B gives f(A) in f(B) when every finite end of both is a double (use `rounded()` first), or when every result end is exact (+ - * / on exact operands); in every other case f(A) lies within f(B).rounded(). Change the README bullet, the class docstring and AC-15. D-29 is an owner decision, so record the correction as an amendment for the owner to see.

In test_functions.py::test_isotone compare against the rounded cover for the outward class, and pin row 1 as an example. Changing the arithmetic is not advised: D-29 and D-78 rejected it.

## 2. DecoratedInterval.round / round_ties_away with a numpy int ndigits gives a wrong decoration (com for dac), or raises ZeroDivisionError / OverflowError / ValueError

```python
import numpy as np
from multiinterval import DecoratedInterval as D, MultiInterval as M
x = D(M(-500, -250))
print(x.round(-3), x.round(np.int8(-3)))            # [0]_dac  [0]_com   (silently wrong)
print(round(D(M(1.23, 1.234)), 2), round(M(1.23, 1.234), np.uint8(2)))   # [1.23]_com [1.23]
print(round(D(M(1.23, 1.234)), np.uint8(2)))        # ZeroDivisionError: Fraction(1, 0)
```

Cause: multiinterval/decorated.py:761 in _step: `Fraction(10) ** -ndigits` uses the raw numpy integer. The negation wraps for unsigned types and for int8(-128), and 10 ** n is then computed in the numpy type inside Fraction.__pow__, so it wraps or overflows.

Fix tried or proposed: `Fraction(10) ** -int(ndigits)` on that line. The core step has already run and validated ndigits by then, so TypeErrors for bad types stay the same.

Tried on a scratch copy: all the repro calls match the python int, np.int8(-128) returns [0]_com, and test_decorated and test_numpy_compat pass. Add a decorated twin of test_numpy_compat.py::test_numpy_ndigits_past_int64 over the int types.

## 3. Time sets and Size do not handle an int past python's 4300-digit limit: str() raises, .inf/.sup/.total_duration raise the wrong error type, and repr(Size) raises

```python
from multiinterval import MultiInterval as M, TimeDeltaInterval as T
x = M(0, 10 ** 5000)
print(len(repr(x)), len(repr(x.cuts)), len(repr(T.from_seconds(x))))   # these work (hex)
try: T.from_seconds(M(0, 10 ** 30)).sup
except Exception as e: print(type(e).__name__, e)     # OverflowError ... `sup_seconds` gives it exactly
for f in (lambda: T.from_seconds(x).sup, lambda: T.from_seconds(x).total_duration, lambda: str(T.from_seconds(x)), lambda: repr(x.size)):
    try: print(f())
    except Exception as e: print(type(e).__name__, e)
```

Cause: multiinterval/time_interval.py formats exact values with plain f-strings: :313 (_whole_microseconds), :318-320 (_fraction_text, used by __str__), :632 (total_duration), :647 (_out), and the two pandas messages at :714 and :721. Size (multiinterval/kernel.py:306) is a NamedTuple with the default repr.

Fix tried or proposed: Make _fraction_text return `fmt.format_value(v)`, which already writes hex past the limit, and use _fraction_text(...) in the five error messages. For Size, add a __repr__ that formats `length` with cuts._value_repr (kernel already imports from cuts).

The time part was tried on a scratch copy: .sup and .total_duration raise OverflowError naming the accessor, str() prints the end in hex, and test_time_interval passes. The Size part was not tried. The messages then carry thousands of hex digits, so shortening the number there would be kinder.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: all three done and independently checked (260,000 inclusion cases, 388,000 text lines unchanged but for shortened numbers); AC-15's wording is left to the owner, D-29 has an amendment for review
  residual risk: none
