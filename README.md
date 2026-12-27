# multiinterval

*A GLORIOUS EXERCISE IN YAK-SHAVING*

Interval arithmetic over sets of intervals. A `MultiInterval` is a finite union of disjoint intervals on the extended
real line, each piece open or closed at either end, with set algebra, pointwise comparisons and arithmetic that returns
the set of values attained: divide by an interval around zero and you get two pieces, not everything in between.

**[Guide](https://averykhoo.github.io/multiinterval/guide.html)** ·
**[API reference](https://averykhoo.github.io/multiinterval/multiinterval.html)** ·
**[Changelog](https://github.com/averykhoo/multiinterval/blob/master/CHANGELOG.md)** ·
**[Source](https://github.com/averykhoo/multiinterval)**

New to multi-intervals? Read the [concepts](https://averykhoo.github.io/multiinterval/guide/concepts.html), then the
[tutorial](https://averykhoo.github.io/multiinterval/guide/tutorial.html), then [how-to recipes](https://averykhoo.github.io/multiinterval/guide/how-to.html) as you need them.
Language models and other programs can read [llms.txt](https://averykhoo.github.io/multiinterval/llms.txt).

## Install

```
pip install multiinterval
pip install "multiinterval[fast]"   # optional: adds gmpy2 for a faster backend
```

Python 3.12.5 or later
([why the `.5`](https://averykhoo.github.io/multiinterval/guide/reference.html#python-versions-before-3125)). Pure Python, no
dependencies. The `[fast]` backend is off until you set `MULTIINTERVAL_BACKEND=auto`
(or `gmpy2`).

## A taste

```python
>>> from multiinterval import MultiInterval as MI
>>> x = MI(0, 1, end_closed=False) | MI(2, 3, start_closed=False)
>>> print(x)
{ [0, 1) , (2, 3] }
>>> 1 in x, 0 in x
(False, True)
>>> print(1 / MI(-2, 2))                  # split at zero, the gap is kept
{ [-inf, -1/2] , [1/2, inf] }
>>> print(MI(1) / MI(3), MI(1.0) / 3)     # ints stay exact; from a float, a float
[1/3] [0.3333333333333333]
>>> print(MI.parse('[0, 4) | [9]').sqrt())
{ [0, 2) , [3] }
>>> print(MI(1, 3) < MI(2, 4))            # comparisons are pointwise
BOTH

```

For results that are sure to enclose the true value, round outward:

```python
>>> from multiinterval import OutwardMultiInterval
>>> print(OutwardMultiInterval(0.1) + 0.2)
(0.3, 0.30000000000000004)

```

Also in the box: elementary functions, correctly rounded without libm; reverse operations; automatic differentiation
and an interval Newton solver; sets of datetimes and timedeltas; decorated intervals and an IEEE 1788 layer.

```python
>>> from multiinterval import sqr_rev, newton
>>> print(sqr_rev(MI(1, 4)))              # every t with t ** 2 in [1, 4]
{ [-2, -1] , [1, 2] }
>>> for root in newton(lambda t: t ** 2 - 2, MI(-10, 10)):   # intervals holding every zero
...     print(root.unique, root.interval)
True (-1.4142135623730951, -1.414213562373095)
True (1.414213562373095, 1.4142135623730951)
>>> import datetime
>>> from multiinterval import DateTimeInterval
>>> monday, tuesday = datetime.date(2024, 1, 1), datetime.date(2024, 1, 2)
>>> print(DateTimeInterval(monday, tuesday))     # a date is the whole day
[2024-01-01 00:00:00, 2024-01-03 00:00:00)

```

## Things that may surprise you

* `MultiInterval` rounds a float result **to nearest**, like a `float`, so it is not an enclosure. Use
  `OutwardMultiInterval` when you need one.
* `==` asks whether two sets are the same, so `MultiInterval(1) == 1` is `False`, as `{1} == 1` is.
* `< <= > >=` return a `TruthSet`, not a `bool`: ask it `.certainly` or `.possibly`.
* `-` subtracts values. Set difference is `a.difference(b)`; union, intersection and complement are `|`, `&` and `~`.
* `-inf` and `inf` are ordinary points: `[1, inf]` and `[1, inf)` are different sets.
* A point with no value leaves nothing behind: `1 / MultiInterval(0)` is empty, with a warning.
* Each use of a variable counts on its own: `x * x` over `[-1, 1]` is `[-1, 1]`, while `x ** 2` is `[0, 1]`.
* A set takes no format spec (`f'{x:.3f}'` is a `TypeError`). `str` of a time set never reads back, and that of a
  decorated interval not always. See
  [printing, parsing and formatting](https://averykhoo.github.io/multiinterval/guide/reference.html#printing-parsing-and-formatting).

## Stability

The public names are kept through 2.x
([what counts as public](https://averykhoo.github.io/multiinterval/guide/reference.html#stability)). Read the
[changelog](https://github.com/averykhoo/multiinterval/blob/master/CHANGELOG.md) before upgrading: a minor release can
change which ends a float result holds, or raise the Python floor.

## Contributing

See [CONTRIBUTING.md](https://github.com/averykhoo/multiinterval/blob/master/CONTRIBUTING.md). MIT licensed
([LICENSE](https://github.com/averykhoo/multiinterval/blob/master/LICENSE)).
