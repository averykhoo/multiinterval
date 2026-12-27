# Concepts

[Guide](../guide.md) · **Concepts** · [Tutorial](tutorial.md) · [How-to](how-to.md) · [Reference](reference.md) ·
[IEEE 1788](ieee-1788.md) · [API reference](https://averykhoo.github.io/multiinterval/multiinterval.html)

This page explains the ideas behind the Python package `multiinterval`. It assumes you know Python and school maths.
You do not need to know interval arithmetic. The exact rules are in the [reference](reference.md).

The examples on this page use these names:

```python
>>> from multiinterval import MultiInterval, OutwardMultiInterval
>>> from fractions import Fraction
>>> import math

```

## Intervals and multi-intervals

An **interval** is all the numbers between two bounds. The bounds are its **ends**. `[1, 2]` is every number from 1
to 2.

A **multi-interval** is a set made of separate intervals. Each one is called a **piece**. `{ [0, 1] , [2, 3] }` has
two pieces. A multi-interval can also have one piece, or none.

In this package a set is an object of the class `MultiInterval`:

```python
>>> MultiInterval(1, 2)                                  # one piece: every number from 1 to 2
MultiInterval.parse('[1, 2]')
>>> print(MultiInterval(0, 1) | MultiInterval(2, 3))     # two pieces: | is the union
{ [0, 1] , [2, 3] }
>>> print(MultiInterval(5))                              # one number: a point
[5]
>>> print(MultiInterval())                               # no numbers: the empty set
{}

```

A `MultiInterval` is not a list of two bounds, and it is not a number with an error bar. It is a set of numbers.

## Why a union, and not one interval

Because the answer to a calculation is often not one interval.

Take every number from -2 to 2, and divide 1 by each. Small positive numbers give large positive results. Small
negative numbers give large negative results. No number gives a result between -1/2 and 1/2.

```python
>>> print(1 / MultiInterval(-2, 2))
{ [-inf, -1/2] , [1/2, inf] }

```

The smallest single interval that holds this result is everything, which says nothing. That single interval is called
the **hull**. `multiinterval` keeps the gap. `.hull` gives the hull when you want it:

```python
>>> print((1 / MultiInterval(-2, 2)).hull)
[-inf, inf]

```

Arithmetic on sets has one rule. **The result is the set of values attained**: every value you can get by taking one
number from each operand. Nothing more, apart from [rounding](#exact-numbers-and-floats).

```python
>>> print(MultiInterval(1, 2) + MultiInterval(10, 20))     # every a + b
[11, 22]
>>> print(MultiInterval(1, 2) - MultiInterval(1, 2))       # every a - b, so not zero
[-1, 1]

```

So `-` subtracts values. It does not remove one set from another. That is `difference()`:

```python
>>> print(MultiInterval(0, 9).difference(MultiInterval(2, 3)))
{ [0, 2) , (3, 9] }

```

## Open and closed ends

Each end of a piece is **closed** or **open**. A closed end is in the set, and is written `[` or `]`. An open end is
not in the set, and is written `(` or `)`. Each end is chosen separately.

```python
>>> x = MultiInterval(0, 1, end_closed=False)     # 0 is in, 1 is not
>>> print(x)
[0, 1)
>>> 0 in x, 1 in x
(True, False)

```

This matters for two reasons. Sets can fit together with no overlap and no gap. And the complement of a set, `~x`
(every number not in it), is exact:

```python
>>> print(x | MultiInterval(1, 2))
[0, 2]
>>> print(~x)
{ [-inf, 0) , [1, inf] }

```

`MultiInterval(a, b)` is closed at both ends unless you say otherwise.

## Infinity is a point

`inf` and `-inf` are ordinary members of a set here. The number line with these two points added is called the
**extended real line**. So `[1, inf]` and `[1, inf)` are different sets: only the first holds `inf`.

```python
>>> math.inf in MultiInterval(1, math.inf), math.inf in MultiInterval(1, math.inf, end_closed=False)
(True, False)
>>> print(MultiInterval(math.inf))                    # a set holding only infinity
[inf]

```

An end at infinity is closed when the result reaches it. `1 / x` has no value at 0 by itself, so how can it reach
infinity there? Inside a piece, the package takes the limit from the side the piece is on. In `[0, 1]` the numbers
beside 0 are positive, so `1 / x` goes to `inf`. A 0 that stands alone has no side, so it gives nothing.

```python
>>> print(1 / MultiInterval(0, 1))
[1, inf]
>>> print(1 / MultiInterval(0, 1, start_closed=False))    # 0 left out, so inf is never reached
[1, inf)
>>> print(1 / MultiInterval(-1, 1))                       # 0 has a side on the left and one on the right
{ [-inf, -1] , [1, inf] }

```

With floats there is one more way to reach infinity: a result to nearest that is too large for a float is `inf`.

```python
>>> print(MultiInterval(1e308) * 10, OutwardMultiInterval(1e308) * 10)
[inf] (1.7976931348623157e+308, inf)

```

`MultiInterval(a, b)` with `b = math.inf` is closed there. Pass `end_closed=False` if you mean "all finite numbers
from `a` on".

## Empty results

Some inputs have no value at all, such as `1 / 0` when 0 stands alone, or the square root of a negative number. They
add nothing to a result. If no input has a value, the result is the empty set. No exception is raised.

You get a warning when a function is given numbers outside its domain, or when a whole part of the operands has no
value. A single pair of numbers without a value inside a larger set, such as `0 / 0` in `[0, 1] / [0, 1]`, is left out
silently.

```python
>>> import warnings
>>> with warnings.catch_warnings(action='ignore'):     # each of these three warns
...     print(1 / MultiInterval(0))
...     print(MultiInterval(-4, -1).sqrt())
...     print(MultiInterval(-4, 4).sqrt())              # the negative part is dropped
{}
{}
[0, 2]
>>> with warnings.catch_warnings(action='error'):      # no warning here, though 0 / 0 has no value
...     print(MultiInterval(0, 1) / MultiInterval(0, 1))
[0, inf]

```

An empty `MultiInterval` is falsy and prints as `{}`. Every other `MultiInterval` is truthy, including
`MultiInterval(0)`.

## Exact numbers and floats

`int` and `Fraction` are **exact**. They are never rounded.

```python
>>> print(MultiInterval(1) / MultiInterval(3))
[1/3]

```

A **float** holds only some numbers, called the **doubles**. The float written `0.1` is a double a little above one
tenth. The set keeps the exact value of the double you gave it:

```python
>>> Fraction(1, 10) in MultiInterval(0.1), 0.1 in MultiInterval(0.1)
(False, True)

```

An end computed from a float is usually a float, so its true value usually has to be **rounded** to a double. An end
that is known exactly stays exact:

```python
>>> print(MultiInterval(1, 2.0) + 1, MultiInterval(0.0).cos())    # 2 and 1 are known exactly
[2, 3.0] [1]

```

The package has two classes, which round differently.

| | `MultiInterval` | `OutwardMultiInterval` |
|---|---|---|
| rounds a float result | **to nearest**, as Python's `float` does | **outward**: a lower end down, an upper end up |
| the exact result is inside | not always | always |
| use it for | calculating as floats do, on sets | results you must be able to trust |

```python
>>> print(MultiInterval(0.1) + 0.2)            # the same double as 0.1 + 0.2 in Python
[0.30000000000000004]
>>> print(OutwardMultiInterval(0.1) + 0.2)     # the exact sum lies strictly between
(0.3, 0.30000000000000004)

```

A set that is sure to hold the true result is called an **enclosure**. For one operation, `OutwardMultiInterval`
gives the tightest enclosure with float ends, and warns in the rare case where it cannot. An end that rounding moved
is open, because the true value is not there.

**`MultiInterval` is not an enclosure.** With floats, the true value can lie outside it:

```python
>>> exact_sum = Fraction(0.1) + Fraction(0.2)
>>> exact_sum in MultiInterval(0.1) + 0.2, exact_sum in OutwardMultiInterval(0.1) + 0.2
(False, True)

```

With exact operands and exact operations, the two classes give the same exact answer. Where the true value is
irrational, such as the square root of 2, both give a float enclosure:

```python
>>> print(MultiInterval(4).sqrt(), MultiInterval(2).sqrt())
[2] (1.414213562373095, 1.4142135623730951)

```

## Comparing sets

`1 < 2` is true or false. For sets the question has more answers. Is `[1, 3]` less than `[2, 4]`? For some pairs of
numbers yes, for others no.

So `< <= > >=` compare the points, and return a **`TruthSet`**: the set of answers that occur. This is called a
**pointwise** comparison.

| result | meaning |
|---|---|
| `TRUE` | true for every pair of numbers |
| `FALSE` | false for every pair |
| `BOTH` | true for some pairs, false for others |
| `NEITHER` | there are no pairs, because a side is empty |

```python
>>> print(MultiInterval(0, 1) < MultiInterval(2, 3))
TRUE
>>> answer = MultiInterval(1, 3) < MultiInterval(2, 4)
>>> print(answer)
BOTH
>>> answer.certainly, answer.possibly          # true for every pair? for at least one?
(False, True)

```

An `if` on `BOTH` or `NEITHER` raises `ValueError`, instead of picking one for you. Write `.certainly` or
`.possibly`. Note that `.certainly` is `True` for an empty operand, since no pair makes the comparison false.

`==` is different. It asks whether two sets are **the same set**, and returns a `bool`. So a set never equals a
number. Use `in` for membership, and `eq_pointwise()` to compare the values:

```python
>>> MultiInterval(1) == 1, 1 in MultiInterval(1)
(False, True)
>>> print(MultiInterval(1, 2).eq_pointwise(MultiInterval(1, 2)))    # the same set, yet the values can differ
BOTH

```

`<=` is not "subset" either. Use `issubset()`.

## The dependency problem

Each time a variable appears in an expression, it is treated on its own. The package does not know that two
appearances are the same number.

```python
>>> x = MultiInterval(-1, 1)
>>> print(x * x)        # any a times any b
[-1, 1]
>>> print(x ** 2)       # one number, squared
[0, 1]

```

The first result is not wrong as an enclosure: every value of `t * t` is inside. It is only wider than it needs to
be. To keep results tight, write each variable as few times as you can, and prefer one operation such as `** 2`,
`fma()` or a named function.

## What this package is not

* It is not symbolic. It does not simplify your formula.
* It is not probability. A set says which values are possible, not how likely each one is.
* It is not IEEE 1788, the standard for interval arithmetic, which uses single intervals with closed ends. The
  differences are listed in [IEEE 1788](ieee-1788.md#departures-from-ieee-1788).

Next: the [tutorial](tutorial.md) to try it, or the [how-to recipes](how-to.md) to do one job.
