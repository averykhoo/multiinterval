---
type: Task
id: IV-78
title: 'Bug hunt 3: time set methods mix naive and aware, to_pandas moves a microsecond, arrays of durations times a set, a tie in normalize, blank text, a nan beside a non-number'
brief: six small ones, each confirmed with a tried fix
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

Found by the third bug hunt of session 2026-12-22a at fc379ed; the verdict under each is a second agent's.

## 1. The multi-argument set methods of DateTimeInterval mix naive and aware instants when self has no kind (empty or [-inf, inf])

```python
import datetime as dt
from multiinterval import DateTimeInterval as DTI
naive = dt.datetime(2024, 1, 1)
aware = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
print(DTI().union(naive, aware))          # wall clock and UTC instant merged into one point
print(DTI().union(aware, naive))          # the naive value is now read as UTC
print((~DTI()).intersection(naive, aware))
print(DTI().symmetric_difference(naive, dt.datetime(2024, 1, 2, tzinfo=dt.timezone.utc)))
print((~DTI()).difference(naive, dt.datetime(2024, 1, 2, tzinfo=dt.timezone.utc)))
for f in (lambda: DTI(naive) | DTI(aware), lambda: DTI().union(naive).union(aware)):
    try: f()
    except TypeError as e: print('TypeError', e)
```

Got: [2024-01-01 00:00:00], [2024-01-01 00:00:00+00:00], [2024-01-01 00:00:00], and likewise mixed sets for symmetric_difference and difference. The kind is silently that of the first operand. The equivalent `|` and the chained unions raise TypeError.

Expected: TypeError: cannot mix naive and aware datetimes, for all four methods (union, intersection, difference, symmetric_difference)

Real: True. Reproduced at fc379ed for all four methods, on DTI() and ~DTI(), in both operand orders. The naive wall clock is silently read as UTC (or the reverse) and the result takes the first operand's kind. `|`, chained unions and the constructor raise TypeError on the same values. No decision allows it: README's time section, the module docstring ('naive and aware never mix (TypeError)'), D-30 and D-80 all say TypeError. Not a duplicate of IV-66 or IV-72..77. Severity: the most serious of the six. It is a silent wrong answer, by the whole UTC offset, in the natural idiom DTI().union(*xs). It needs mixed input, so correct callers never see it; they only lose the promised guard.

Cause: multiinterval/time_interval.py:419-433 (union, intersection, difference, symmetric_difference): each operand goes through _operand (:404-409), which runs self._check_kinds(coerced) for that operand alone. With self._aware None, the operands are never compared with each other. DateTimeInterval._with (:901-906) then takes the first non-None kind.

Fix: In each of the four methods, add `self._check_kinds(*os_)` after the os_ list is built (_check_kinds at :896 already takes several). Tried on a scratch copy: every repro raises 'cannot mix naive and aware datetimes', and test_time_interval and test_time_pandas pass. Pin all four methods with self = DTI() and ~DTI(), both orders.

## 2. to_pandas() silently moves an aware instant by 1 microsecond when the display zone's UTC offset has a sub-second part, so from_pandas(to_pandas(A)) != A

```python
import datetime as dt
from multiinterval import DateTimeInterval as DTI
z = dt.timezone(dt.timedelta(seconds=535, microseconds=587369))
A = DTI(dt.datetime(2024, 1, 1, tzinfo=z))
B = DTI.from_pandas(A.to_pandas())
print(A == B, B.inf_seconds - A.inf_seconds)
```

Got: False 1/1000000

Expected: True 0 (or a ValueError, as for every other end that pandas cannot hold)

Real: True. Reproduced with pandas 3.0.5. Integer datetime arithmetic gives 1704066664412631 us since the epoch. pd.Timestamp(d) gives ...632, and pd.Timestamp(d.astimezone(utc)).tz_convert(z) gives ...631. The conversion error is pandas' own, but the library promises that nothing is rounded and that from_pandas() takes to_pandas() back. In 20000 random datetime.timezone cases, 182 were wrong, all with a sub-second offset (half the cases) and none with a whole-second offset. No decision covers it, and it is not a duplicate. Severity: very low. No real-world zone has a sub-second offset, and the error is 1 us.

Cause: multiinterval/time_interval.py:933-934, DateTimeInterval._pandas_scalar: `pd.Timestamp(value)` on an aware datetime, called from _pandas_end (:725-726) for a whole microsecond. pandas converts the fractional offset inexactly. The nanosecond path _pandas_ns (:936-939) goes through UTC and is exact.

Fix: In _pandas_scalar: `offset = value.utcoffset()`; if offset is not None and offset.microseconds, return `pd.Timestamp(value.astimezone(_dt.timezone.utc)).tz_convert(value.tzinfo)`, else `pd.Timestamp(value)` as now. Limiting it to sub-second offsets leaves every ordinary zone and the ends of datetime's range unchanged. Tried on a scratch copy: 0 of 20000 wrong, and test_time_pandas and test_time_interval pass.

## 3. An object array of TimeDeltaInterval times or divided by a MultiInterval is a TypeError, though each element's own operator (and the same array against an array of sets) works

```python
import datetime as dt, numpy as np
from multiinterval import TimeDeltaInterval as TDI, MultiInterval as M
a = np.empty(1, object); a[0] = TDI(dt.timedelta(hours=1))
print(a[0] * M(2), a[0] / M(2))      # both fine
print(a * np.array([M(2)]))          # fine, elementwise
for f in (lambda: a * M(2), lambda: M(2) * a, lambda: a / M(2)):
    try: print(f())
    except TypeError as e: print('TypeError', e)
```

Got: TypeError: multiply is not defined for TimeDeltaInterval, MultiInterval (the same for M(2) * a, and for divide)

Expected: array([TimeDeltaInterval(2:00:00)], dtype=object), as the scalar operator gives

Real: True. Reproduced for a * M(2), M(2) * a and a / M(2). The scalar operators and a * np.array([M(2)]) both give the right durations. README says 'an ndarray meeting a set is elementwise into an object array', and the numpy_compat docstring says each element 'meets the object as the scalar path does'. The docstring's 'on our dunders only' is there so that a numpy operand does not re-enter numpy, which does not apply to a time-class element. The comment at time_interval.py:366 is about a time interval as the operand itself, not as an array element. D-23, D-71, D-78 and D-82 do not exclude it. It is not the known np.array(time class) issue: the array here is already a proper object array. Severity: low. It is a loud TypeError on a rare combination, with an easy workaround (a list comprehension, or an array of sets).

Cause: multiinterval/numpy_compat.py:111-128, _operator: it tries only the forward or reflected dunder of an operand that is _ours (whose __array_ufunc__ is array_ufunc). TimeDeltaInterval sets __array_ufunc__ = None (time_interval.py:367), so its __mul__, __rmul__ and __truediv__ are never asked. NotImplemented comes back and element() in array_ufunc raises.

Fix: At the end of _operator, before `return result`: if result is NotImplemented and either operand's type has `__array_ufunc__` equal to None (it opts out of numpy, so there is no recursion), return `python(x, y)`. Tried on a scratch copy: all three repros give the scalar answers, and test_numpy_compat passes. Numpy scalars and arrays are unaffected, since their __array_ufunc__ is not None. Add a pin for the three forms.

## 4. A tie between an exact and a float end is decided wrongly when a mixed-type point piece and a float-ended piece are normalized in one pass: parse('A | B') and from_pieces give a float end where parse(A) | parse(B) gives the exact one

```python
from multiinterval import MultiInterval as M
a, b = '[-4, 2.0]', '[2, 2.0]'
print(M.parse(b))                              # [2]  (exact point)
print(M.parse(f'{a} | {b}'))                   # [-4, 2.0]
print(M.parse(a) | M.parse(b))                 # [-4, 2]
print(M.from_pieces([(-4, 2.0), (2, 2.0)]))    # [-4, 2.0]
print((M.parse(f'{a} | {b}') / 3).sup, ((M.parse(a) | M.parse(b)) / 3).sup)   # 0.6666666666666666 2/3
```

Got: [-4, 2.0] from parse and from_pieces, but [-4, 2] from the union of the same two pieces. Dividing by 3 then gives the rounded 0.6666666666666666 in one case and the exact 2/3 in the other.

Expected: [-4, 2] from all three. The piece [2, 2.0] is the exact point 2, so the shared end is reached by an exact value.

Real: True. Reproduced: parse and from_pieces give [-4, 2.0], the union of the same pieces gives [-4, 2], and /3 then gives 0.6666666666666666 against 2/3. This contradicts README's values section, D-32 (the tie rule lives in the kernel), D-35 ('a point whose two ends are one exact and one float of the same number is the exact point') and normalize's own docstring. In 200000 random piece lists, 1075 had an end whose type differed from both the pairwise union and an independent exactness oracle. Every one contained a mixed-type point, and every wrong end was an upper end. It also happens when the earlier piece is open at the tie: (0.0, 2.0) with [2, 2.0]. The endpoint value is always right, only its type is wrong. Not a duplicate: IV-72 and IV-77 do not touch this. Severity: low. The sets compare equal, and the input form [2, 2.0] is odd, but exactness is lost in later arithmetic.

Cause: multiinterval/kernel.py:79-97, normalize: an incoming mixed-type point (exact start cut, float end cut) is made exact only in the else branch (:96-97), when it opens a new piece. When it merges into the previous piece (:82-92), its raw float end either replaces out[-1] (:84-85) or ties with it as float against float (:86), so the exact value in its start cut is lost.

Fix: Normalize the incoming pair first. Right after the `start >= end` check: if type(start[0]) is not type(end[0]) and start[0] == end[0], build `point = [start, end]`, call `_exact_point(point)` and set `start, end = point`. Then drop the now redundant check in the else branch. Tried on a scratch copy: 0 mismatches in 200000, the same time on 1000 pieces (0.107 ms before, 0.108 ms after), and test_kernel, test_fmt, test_multi_interval, test_mixed_operand_ends, test_modulo and test_ops_examples pass. Pin both shapes in test_normalize_tie_table. kernel is a widely imported module, so the full gate is needed.

## 5. MultiInterval.parse refuses text that is only white space, although the empty text is the empty set and white space only pads

```python
from multiinterval import MultiInterval as M
print(M.parse(''), M.parse(' {} '), M.parse('{ }'), M.parse('[ ]'))   # {} {} {} {}
print(M.parse(' '))    # ValueError; the same for '\n', '\t ', '\u00a0'
```

Got: ValueError: cannot parse ' ' at position 0: ' '

Expected: {} (the empty set), as for '' and for every other padded empty form

Real: True. Reproduced: '' is {} while ' ' and '\n' are ValueErrors. This one is a nit and arguable. For: README says without qualification that 'white space only pads', the grammar lists the empty text as an empty form, and all the other padded forms tried (' -inf ', ' {} ', '{ }') ignore outer white space. Against: the docstring's padding list names only separators, brackets, braces and '/', and its empty forms do not list blank text. No test pins blank text either way: the spelling generator always braces an empty set. D-86 and D-87 are about white space as a separator and do not rule on it. text_to_interval refuses both '' and ' ', so it is consistent already. Not a duplicate, and unchanged since v2.0.0. Severity: trivial. The error is loud and no set is ever wrong. Refusing blank text on purpose would be equally defensible with one line of documentation.

Cause: multiinterval/fmt.py:182-196, _tokenize: the loop enters for any non-empty text, and _TOKEN (:73) needs a number or punctuation after the leading white space, so blank text falls through to 'cannot parse ... at position 0'.

Fix: In _tokenize, before the loop: `if text.isspace(): return tokens` (the empty list), and add 'or only white space' to the docstring's empty forms. Tried on a scratch copy: blank texts give {} and test_fmt passes, including the linear-time rows. The alternative is to keep the refusal and state it in the docstring.

## 6. The library's nums_to_interval and nums_to_decorated_interval raise UndefinedOperationError instead of TypeError for a non-number upper bound when the lower bound is nan

```python
import math, multiinterval as mi
for lo, hi in ((math.nan, 'a'), ('a', math.nan)):
    for f in (mi.nums_to_interval, mi.nums_to_decorated_interval, mi.ieee1788.nums_to_interval) if hasattr(mi, 'ieee1788') else (mi.nums_to_interval, mi.nums_to_decorated_interval):
        try:
            f(lo, hi)
        except Exception as e:
            print(type(e).__name__, e)
```

Got: (nan, 'a'): UndefinedOperationError: invalid bounds for 1788 numsToInterval: nan, 'a': nan. ('a', nan): TypeError: expected a real number, got str: 'a'.

Expected: TypeError for both orders, as ieee1788.nums_to_interval(nan, 'a') already gives

Real: True. Reproduced for (nan, 'a') in both functions. ('a', nan) and ieee1788.nums_to_interval in either order give TypeError. The docstring says 'anything not a real number is a TypeError' with no exception for a nan beside it, and no decision says otherwise (D-55, D-58, D-117 checked). Not a duplicate. Severity: trivial. The input is doubly invalid and an exception is raised either way. It matters only to a caller who catches UndefinedOperationError (a ValueError) as '1788 invalid input' and so hides a type mistake.

Cause: multiinterval/literals.py:482-486: `lo, hi = normalize_value(lo), normalize_value(hi)` sits in one try. The nan ValueError from lo is turned into UndefinedOperationError before hi is examined. multiinterval/decorated.py:543 delegates to it.

Fix: In the `except ValueError` branch, before raising, check hi too: `try: normalize_value(hi)` / `except ValueError: pass`, so that a non-number hi raises its TypeError. Tried on a scratch copy: both orders give TypeError in both functions, and test_literals and test_decorated pass.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: all six fixed, verified by another agent (PASS-WITH-NOTES); to_pandas refuses an end pandas would move rather than converting it; CI and the x10 fuzz run on the branch after the push
  residual risk: none
