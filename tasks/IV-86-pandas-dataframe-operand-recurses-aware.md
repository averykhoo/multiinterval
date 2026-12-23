---
type: Task
id: IV-86
title: 'pandas: DataFrame operand recurses, aware Timestamp past year 9999 leaks NotImplementedError, to_pandas range wording'
brief: three small ones from bug hunt 6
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

## 1. A MultiInterval with a pandas DataFrame operand (or as pd.Series data) recurses until RecursionError

```python
import pandas as pd
from multiinterval import MultiInterval as M
A = M(1, 2)
df = pd.DataFrame({'a': [1, 2]})
print(A + pd.Series([1, 2]))  # works, elementwise
print(A + df)                 # RecursionError
# same: df + A, A / df, df == A, A == df, A < df, np.add(df, A), pd.Series(A)
```

Got: RecursionError: maximum recursion depth exceeded

Expected: The elementwise object DataFrame [[2, 3]], [[3, 4]]. DecoratedInterval(A) + df, Dual.variable(A) + df, Fraction(1, 2) + df and A + pd.Series([1, 2]) all work elementwise.

Why: README's numpy section: numpy takes a set as one element, and a set meets an array elementwise. The promise for a DataFrame is indirect: README does not name DataFrame, and docs/archive/v2/v2-plan.md (near line 1193) only says Series/DataFrame columns hold sets and that this was probed, not tested. Cause: MultiInterval.__array__ (numpy_compat.array) returns a 0-d object array, which pandas' sanitize_array unwraps and re-wraps forever. No decision or task mentions it. Seen on pandas 3.0.5, numpy 2.5.3.

Real: True. REAL, NOT A DUPLICATE. Low: it fails loudly, and there are easy workarounds.

All reported forms raise RecursionError on pandas 3.0.5: A + df, df + A, A / df, ==, <, np.add, pd.Series(A). DataFrame({'a': [A]}) + A does too. Nothing in the docs, decisions or tasks mentions it. The only pandas text is v2-plan.md about line 1185, which covers Series and columns holding sets and says 'not tested'. IV-73 item 7 (np.array of the time classes) is a different fault.

The expected value needs a correction. pandas treats any iterable as list-like and aligns it to the columns, so it only recurses when the number of pieces equals the number of columns. Otherwise it is a ValueError, for example 'Unable to coerce to Series, length must be 2: given 1' for a one-piece set and a two-column frame. So elementwise DataFrame arithmetic never worked for any shape, and fixing only the recursion would not give it. README promises elementwise only for numpy arrays.

These work today: df.apply(lambda c: c + A), df.map(lambda x: x + A), df['a'] + A, df + np.array([[A], [A]]), pd.Series([A]).

Cause: Two library features meet in pandas. `MultiInterval` is iterable, so `DataFrame._align_for_op` calls to_series(A). Its `__array__` (multiinterval/multi_interval.py:97, multiinterval/numpy_compat.py:219-224) returns a 0-d object array. pandas' `sanitize_array` (pandas/core/construction.py:647) calls np.array(A), unwraps the 0-d array back to A, sees `__array__` again, and recurses for ever. DecoratedInterval works because it has neither `__iter__` nor `__array__`.

Fix: There is no small complete fix. `__array__` has to stay 0-d so that np.array([A, B]) holds sets as elements.

Smallest: one README line in the numpy/pandas part, saying to use `df.apply(lambda c: c + A)` or `df.map(...)`, and `pd.Series([A])` rather than `pd.Series(A)`.

To support frames: set `__pandas_priority__` above DataFrame's 4000, so pandas defers, and have the operators map themselves over a DataFrame or Series operand (`other.map(...)`). A monkeypatched prototype gave correct elementwise results for df + B, B - df, df - B, s + B and np.add(df, A), with one and several pieces on a two-column frame. `==` and `!=` need their NotImplemented turned into False and True. pd.Series(A) still recurses. That is a feature for the owner to choose. Setting the priority alone, without the mapping, would make pandas defer for Series too and break the Series arithmetic that works now.

## 2. An aware pandas Timestamp whose local year is outside 1..9999 leaks NotImplementedError instead of being read exactly

```python
import pandas as pd, numpy as np
from multiinterval import DateTimeInterval as DTI
print(DTI(pd.Timestamp(np.datetime64('20000-01-01', 's'), tz='UTC')))  # works, year 20000
x = pd.Timestamp('9999-12-31 23:30', tz='UTC').tz_convert('Asia/Tokyo')
print(DTI(x))  # NotImplementedError
# same: x in DTI(...), DTI(x, tz=datetime.timezone.utc),
# pd.Timestamp('0001-01-01', tz='UTC').tz_convert('America/New_York')
```

Got: NotImplementedError: toordinal not yet supported on Timestamps which are outside the range of Python's standard library.

Expected: The point at the exact UTC instant 9999-12-31 23:30Z. Timestamp.asm8 holds it, and far-future naive and UTC Timestamps are read without trouble.

Why: README time section: pandas' Timestamp and Timedelta 'are read exactly in their unit'; the multiinterval/time_interval.py module docstring adds 'an aware one as UTC'. Cause: _is_aware calls d.utcoffset(), which pandas does not support there. No decision or task mentions it.

Real: True. REAL, NOT A DUPLICATE. Low: only aware Timestamps whose LOCAL year is outside 1..9999, so a rare edge, but the input is documented as read exactly.

Reproduced for 9999-12-31 23:30Z in Tokyo, 0001-01-01Z in New York, and year 20000 in Tokyo. DTI(x), DTI(x, tz=utc) and `x in A` all go through the same reader. x.asm8 is 9999-12-31T23:30 UTC, so the exact instant is there, and `_pandas_seconds` never needs the offset. Year 20000 in UTC works today, and only because pandas' utcoffset() happens to work for UTC.

README line 268 ('read exactly in their unit') and the time_interval.py docstring ('an aware one as UTC') promise the reading. No decision or task limits it.

Cause: multiinterval/time_interval.py:241-242, `_is_aware`: it calls `d.utcoffset()`, which pandas raises NotImplementedError for outside python's year range. It is called from `_datetime_bound` (time_interval.py:1041) before the exact reader `_datetime_seconds` (245-250) is reached.

Fix: In `_is_aware`, answer for a pandas Timestamp from its tzinfo alone:
`pd = _pandas(); if pd is not None and isinstance(d, pd.Timestamp): return d.tzinfo is not None`

Tried on a scratch copy:
- Both instants read exactly: 253402299000 s and -62135596800 s, equal to asm8.
- `in`, + Timedelta, repr, astimezone(utc) and tz=utc work.
- `.inf` gives the documented OverflowError naming `inf_seconds`, and to_pandas() the documented ValueError.
- test_time_pandas and test_time_interval pass.

One leak is left: mixing a naive end with such a Timestamp still raises NotImplementedError, because the 'cannot mix naive and aware' message formats the Timestamp with repr, which pandas also refuses. That message needs a safe repr.

## 3. TimeDeltaInterval.to_pandas() refuses a Timedelta that pandas holds, saying it is past pandas' range (low priority)

```python
import pandas as pd, numpy as np
from multiinterval import TimeDeltaInterval as TDI
big = pd.Timedelta(np.timedelta64(10**15, 's'))
piece = pd.Interval(pd.Timedelta(0), big, closed='both')  # pandas accepts it
print(TDI.from_pandas(piece).to_pandas())
```

Got: ValueError: 1000000000000000 s is past the range of a pandas Timedelta; `seconds` gives it exactly

Expected: The same pd.Interval back, since pandas represents this value (unit 's').

Why: The time_interval.py docstrings say from_pandas() takes back what to_pandas() gives, and that only an end 'past pandas' range' is refused; this end is within pandas' range. Cause: _pandas_end builds whole-microsecond values through datetime.timedelta, so the real limit is python's (999999999 days). A naive Timestamp of year 20000 is refused with the same message, but tests/test_time_pandas.py::test_to_pandas_units_and_range pins the year-9999 limit on purpose, so for Timestamps only the wording is wrong. Rewording the docstring and message may be the right fix for both.

Real: True. REAL, but only the wording is wrong. NOT A DUPLICATE. Very low.

Reproduced: pandas holds Timedelta(10**15 s) in unit 's', from_pandas reads it exactly, and to_pandas refuses it as 'past the range of a pandas Timedelta', which is untrue. The value is refused loudly, never changed, and `seconds` is named as the way out. No round trip that is promised breaks: the promise is that from_pandas takes back what to_pandas gives, not the reverse.

The limit is deliberate. The code comment says 'through datetime, unit us (to year 9999)', and tests/test_time_pandas.py (the units-and-range test, line 209) pins it for Timestamps. A naive Timestamp of year 20000 gets the same inaccurate message.

The report's limit is not quite right. Timedelta(seconds=86400*999999999), which python holds, is refused too. The first limit met is pandas' int64 count of microseconds, about 9.22e12 s (292,000 years), not python's 999999999 days.

Cause: multiinterval/time_interval.py:741-753, `_pandas_end`: a whole-microsecond end is built through `datetime.timedelta` or `datetime` and pd.Timedelta/pd.Timestamp in unit 'us'. Any overflow on that route is reported as 'past the range of a pandas ...'. The coarser units 'ms' and 's' are never tried. The to_pandas docstring (line 729, 'one past pandas' range') says the same.

Fix: Reword the message and the docstring to name the real limit, for example 'is past the range to_pandas() converts (a Timestamp to year 9999, a Timedelta of 2**63 microseconds)'. Keep the words 'is past the range of a pandas' or change the regex in test_to_pandas_of_an_int_past_the_int_str_limit with it. Not tried, wording only.

Trying unit 's' for whole seconds on overflow would give the reporter's round trip for Timedelta, but it adds a unit nobody has asked for and is not needed.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: merged e29fef3 and the verifier's patch. DataFrame operands are documented as unsupported; supporting them is the owner's choice
  residual risk: none
