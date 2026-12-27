# multiinterval guide

`multiinterval` is a Python package for arithmetic on sets of numbers. A **multi-interval** is a set made of separate
intervals, such as `{ [-inf, -1/2] , [1/2, inf] }`, which is what you get when you divide 1 by every number from -2
to 2.

Every example in these pages runs as a test.

## Which page do you need?

| you want to | read |
|---|---|
| understand what a multi-interval is, and why it behaves as it does | [Concepts](guide/concepts.md) |
| learn by doing, from your first set to a small real problem | [Tutorial](guide/tutorial.md) |
| do one job: enclose, format, save, solve, dates, numpy, pandas | [How-to](guide/how-to.md) |
| look up an exact rule | [Behaviour reference](guide/reference.md) |
| use IEEE 1788's text forms and decorations, or see where this package differs | [IEEE 1788](guide/ieee-1788.md) |
| see a name's signature and docstring | [API reference](https://averykhoo.github.io/multiinterval/multiinterval.html) |
| know what changed between releases | [Changelog](https://github.com/averykhoo/multiinterval/blob/master/CHANGELOG.md) |

If multi-intervals are new to you, read [concepts](guide/concepts.md), then the [tutorial](guide/tutorial.md), then
[how-to](guide/how-to.md) recipes as you need them.

For a language model or another program, [llms.txt](https://averykhoo.github.io/multiinterval/llms.txt) lists these
pages as plain markdown, and [llms-full.txt](https://averykhoo.github.io/multiinterval/llms-full.txt) holds them all
in one file.

## Install and Python version

```
pip install multiinterval          # pure Python, no dependencies
pip install "multiinterval[fast]"  # adds gmpy2, for the optional faster backend
```

The import name is `multiinterval`. You need Python 3.12.5 or later: on older versions a `Fraction` raised to an
interval is silently computed from a rounded base
([details](guide/reference.md#python-versions-before-3125)).
