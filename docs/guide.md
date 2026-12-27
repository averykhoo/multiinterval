# multiinterval guide

`multiinterval` is a Python package for arithmetic on sets of numbers. A **multi-interval** is a set made of separate
intervals, such as `{ [-inf, -1/2] , [1/2, inf] }`, which is what you get when you divide 1 by every number from -2
to 2.

Every example in these pages runs as a test.

## Which page do you need?

| you want to | read |
|---|---|
| learn by doing, from your first set to a small real problem | [Tutorial](guide/tutorial.md) |
| understand what a multi-interval is, and why it behaves as it does | [Concepts](guide/concepts.md) |
| do one job: enclose, format, save, solve, dates, numpy, pandas | [How-to](guide/how-to.md) |
| look up an exact rule | [Behaviour reference](guide/reference.md) |
| use IEEE 1788's text forms and decorations, or see where this package differs | [IEEE 1788](guide/ieee-1788.md) |
| see a name's signature and docstring | [API reference](https://averykhoo.github.io/multiinterval/multiinterval.html) |
| know what changed between releases | [Changelog](https://github.com/averykhoo/multiinterval/blob/master/CHANGELOG.md) |

If multi-intervals are new to you, start with [concepts](guide/concepts.md) or the [tutorial](guide/tutorial.md).

For a language model or another program, [llms.txt](https://averykhoo.github.io/multiinterval/llms.txt) lists these
pages as plain markdown, and [llms-full.txt](https://averykhoo.github.io/multiinterval/llms-full.txt) holds them all
in one file.

## Install and Python version

```
pip install multiinterval          # pure Python, no dependencies
pip install "multiinterval[fast]"  # adds gmpy2, for the optional faster backend
```

The import name is `multiinterval`. You need Python 3.12.5 or later, and the `.5` matters.

On Python 3.12.0 to 3.12.4 (and on 3.11), `Fraction.__pow__` turns its base into a float before this library sees it,
so a `Fraction` raised to an interval is computed from a rounded base: `Fraction(1, 3) ** OutwardMultiInterval(2)`
gives `(0.11111111111111109, 0.1111111111111111)`, which does not contain 1/9. From 3.12.5 it is exactly `[1/9]`. The
library cannot detect or undo this, and gives no warning.

If you force an install on an older 3.12 anyway (`pip install --ignore-requires-python`), expect `Fraction ** interval`
to be off, for every class here (`MultiInterval`, `OutwardMultiInterval`, `DecoratedInterval`, `Dual`,
`ieee1788.Interval`): usually in the last digit, but a base too small or too big for a float becomes 0 or raises
`OverflowError`, and an outward or 1788 result may not enclose the true value. Put the base in an interval first and it
is right: `OutwardMultiInterval(Fraction(1, 3)) ** 2`. No other operator is affected, and it is the only fault the test
suite showed on 3.12.3 (2026-12-22); those versions are not tested otherwise.
