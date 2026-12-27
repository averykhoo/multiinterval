# Tutorial: your first multi-intervals

[Guide](../guide.md) · [Concepts](concepts.md) · **Tutorial** · [How-to](how-to.md) · [Reference](reference.md) ·
[IEEE 1788](ieee-1788.md) · [API reference](https://averykhoo.github.io/multiinterval/multiinterval.html)

In this tutorial you build sets of numbers with the Python package `multiinterval`, calculate with them, and then
find a meeting time. Type each line at a Python prompt and compare what you see. Each step is small.

You do not need to know interval arithmetic. [Concepts](concepts.md) explains the ideas; read it first if you can.

## 1. Install

You need Python 3.12.5 or later.

```
pip install multiinterval
```

## 2. Make a set

`MultiInterval(a, b)` is every number from `a` to `b`.

```python
>>> from multiinterval import MultiInterval
>>> morning = MultiInterval(9, 12)
>>> print(morning)
[9, 12]
>>> 10 in morning, 10.5 in morning, 13 in morning
(True, True, False)

```

The square brackets mean that 9 and 12 are in the set. To leave an end out, say so. A round bracket shows it.

```python
>>> print(MultiInterval(9, 12, end_closed=False))
[9, 12)

```

## 3. Combine sets

`|` joins two sets. The result here is two separate **pieces**, so this set is a **multi-interval**.

```python
>>> afternoon = MultiInterval(14, 17)
>>> day = morning | afternoon
>>> print(day)
{ [9, 12] , [14, 17] }

```

`&` keeps what two sets share. `difference()` removes one set from another.

```python
>>> print(day & MultiInterval(11, 15))
{ [11, 12] , [14, 15] }
>>> print(day.difference(MultiInterval(10, 11)))
{ [9, 10) , (11, 12] , [14, 17] }

```

Look at the last line. 10 and 11 were removed, so the ends beside them are open.

## 4. Take a set apart

A `for` loop, or `.pieces`, gives the pieces one at a time. `inf` and `sup` are the lowest and highest ends.

```python
>>> for piece in day:
...     print(piece, piece.inf, piece.sup)
[9, 12] 9 12
[14, 17] 14 17
>>> len(day.pieces), day.inf, day.sup
(2, 9, 17)

```

## 5. Calculate

Arithmetic on sets gives every value you could get by taking one number from each side.

```python
>>> print(day + 1)
{ [10, 13] , [15, 18] }
>>> print(MultiInterval(1, 2) * MultiInterval(10, 20))
[10, 40]

```

Division shows why multi-intervals exist. Divide 1 by every number from -2 to 2:

```python
>>> print(1 / MultiInterval(-2, 2))
{ [-inf, -1/2] , [1/2, inf] }

```

Two pieces, with a gap: no number from -2 to 2 gives a result between -1/2 and 1/2. The answer `-1/2` is an exact
fraction, because the inputs were integers.

## 6. Floats

A result computed from a float is usually a float, and may be rounded. When the true value must be inside the result,
use `OutwardMultiInterval`.

```python
>>> from multiinterval import OutwardMultiInterval
>>> print(MultiInterval(0.1) + 0.2)
[0.30000000000000004]
>>> print(OutwardMultiInterval(0.1) + 0.2)
(0.3, 0.30000000000000004)

```

The first is one number, the same one Python's `0.1 + 0.2` gives. The second says: the true sum lies between these
two numbers.

## 7. Ask a question about sets

Is a number from `[1, 3]` smaller than a number from `[2, 4]`? Sometimes. The comparison says so.

```python
>>> answer = MultiInterval(1, 3) < MultiInterval(2, 4)
>>> print(answer)
BOTH
>>> answer.certainly, answer.possibly
(False, True)

```

## 8. A real problem: find a meeting time

Two people want to meet for 90 minutes. Each has some busy times. The class `DateTimeInterval` is a set of moments,
and works like the sets above.

Start with the working day, from 9:00 to 17:00.

```python
>>> from datetime import datetime, timedelta
>>> from multiinterval import DateTimeInterval
>>> def between(start_hour, start_minute, end_hour, end_minute):
...     start = datetime(2024, 1, 1, start_hour, start_minute)
...     end = datetime(2024, 1, 1, end_hour, end_minute)
...     return DateTimeInterval(start, end, end_closed=False)
>>> working_day = between(9, 0, 17, 0)

```

Each busy time is a set too. Join them with `|`.

```python
>>> alice = between(9, 0, 10, 30) | between(12, 0, 13, 0)
>>> bob = between(11, 0, 12, 30) | between(15, 0, 16, 0)
>>> busy = alice | bob
>>> for piece in busy:
...     print(piece)
[2024-01-01 09:00:00, 2024-01-01 10:30:00)
[2024-01-01 11:00:00, 2024-01-01 13:00:00)
[2024-01-01 15:00:00, 2024-01-01 16:00:00)

```

Alice's lunch and Bob's late morning overlapped, and became one piece.

The free time is the working day without the busy time.

```python
>>> free = working_day.difference(busy)
>>> for gap in free:
...     start, end = gap.inf.strftime('%H:%M'), gap.sup.strftime('%H:%M')
...     print(start, 'to', end, 'lasts', gap.total_duration)
10:30 to 11:00 lasts 0:30:00
13:00 to 15:00 lasts 2:00:00
16:00 to 17:00 lasts 1:00:00

```

Keep the gaps that are long enough.

```python
>>> [gap.inf.strftime('%H:%M') for gap in free if gap.total_duration >= timedelta(minutes=90)]
['13:00']

```

The meeting can start at 13:00.

## What you learned

* A set can have several pieces, and each end is open or closed.
* `|`, `&` and `difference()` combine sets. `-` is something else: it subtracts values.
* Arithmetic gives every value you could get.
* Floats are rounded. `OutwardMultiInterval` keeps the true value inside.
* A comparison of sets can be `BOTH`.
* The same ideas work for dates and times.

Next: [how-to](how-to.md) has recipes for other jobs. If you skipped [concepts](concepts.md), it explains why the
package behaves this way.
