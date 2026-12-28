"""Arithmetic on sets of real numbers: a MultiInterval is a finite union of disjoint intervals.

Each end of an interval is open or closed, -inf and inf are points, and an operation returns the set of values it can
take. It does not behave like other interval libraries. Check these points before you write code with it.

>>> from fractions import Fraction
>>> from multiinterval import MultiInterval as MI, OutwardMultiInterval
>>> x = MI(1, 2) | MI(5, 6, end_closed=False)        # union |, intersection &, complement ~, a.difference(b)
>>> print(x, x.hull, x.inf, x.sup, len(x.pieces), 6 in x)
{ [1, 2] , [5, 6) } [1, 6) 1 6 2 False
>>> print(MI(1, 2) + MI(5, 6), MI(1, 2) - MI(1, 2))  # + - * / work on the values and are never set operations
[6, 8] [-1, 1]
>>> print(1 / MI(-2, 2), ~MI(0, 1))                  # dividing by a set around zero gives two pieces; inf is a point
{ [-inf, -1/2] , [1/2, inf] } { [-inf, 0) , (1, inf] }
>>> x = MI(-1, 1)
>>> print(x * x, x ** 2)                             # each use of a variable counts on its own
[-1, 1] [0, 1]

Comparisons with < <= > >= compare every pair of points and return a TruthSet, not a bool. Ask it `.certainly` or
`.possibly`: `if a < b:` raises ValueError when some pairs say yes and some no (BOTH), and when a set is empty. `<=` is
not the subset test, and `==` compares whole sets.

>>> a, b = MI(1, 3), MI(2, 4)
>>> print(a < b, MI(1, 2) < MI(5, 6), (a < b).possibly, (a < b).certainly)
BOTH TRUE True False
>>> MI(2, 3).issubset(a), 2 in a, MI(1) == 1
(True, True, False)

A float is the exact binary number it holds, so `MI(0.1)` does not contain 1/10: pass a Fraction (Decimal is refused).
Ints and Fractions stay exact while the results are rational; an irrational result, as of `MI(2).sqrt()`, has float ends
around it. With a float in it, a MultiInterval rounds to nearest, as float arithmetic does, so the result need not
contain the true value: `MI(2).sqrt() + 1` does not. OutwardMultiInterval rounds outward and always contains it.

>>> Fraction(1, 10) in MI(0.1), Fraction(1, 10) in MI(Fraction('0.1'))
(False, True)
>>> print(MI(1) / 3, MI(0.1) + 0.2, OutwardMultiInterval(0.1) + 0.2)
[1/3] [0.30000000000000004] (0.3, 0.30000000000000004)
>>> print(MI(4, 9).sqrt(), MI(0, 1).exp())           # functions are methods; there is no multiinterval.sqrt
[2, 3] [1, 2.7182818284590455)

Where an operation has no value, the result has no point: `1 / MI(0)` is empty and `MI(-1, 4).sqrt()` is `[0, 2]`, each
with an IntervalWarning. Dividing by a set that holds 0 and more gives no warning. Nothing raises ZeroDivisionError.

The guide and the API reference are at https://averykhoo.github.io/multiinterval/ and the whole guide is one text
file, for a language model, at https://averykhoo.github.io/multiinterval/llms-full.txt. `help(MultiInterval)` lists
every method.
"""
# the design is docs/archive/v2/v2-plan.md in the repository
import math as _math
from typing import Any as _Any

from multiinterval.cuts import Cut
from multiinterval.cuts import Side
from multiinterval.errors import DomainClippedWarning
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import HullWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.errors import IntervalWarning
from multiinterval.errors import PowerLimitWarning
from multiinterval.errors import PrecisionLimitWarning
from multiinterval.errors import StepLimitWarning
from multiinterval.kernel import Builder
from multiinterval.kernel import Size
from multiinterval.multi_interval import MultiInterval
from multiinterval.multi_interval import OutwardMultiInterval
from multiinterval.reductions import dot
from multiinterval.reductions import sum_
from multiinterval.reductions import sum_abs
from multiinterval.reductions import sum_sqr
from multiinterval.relations import Allen
from multiinterval.relations import TruthSet
# reverse ops (M13e)
from multiinterval.reverse import abs_rev
from multiinterval.reverse import cosh_rev
from multiinterval.reverse import mul_rev
from multiinterval.reverse import pown_rev
from multiinterval.reverse import sqr_rev
# periodic reverse ops (M13e)
from multiinterval.reverse import cos_rev
from multiinterval.reverse import sin_rev
from multiinterval.reverse import tan_rev
# power reverse ops (M13e)
from multiinterval.reverse import pow_rev1
from multiinterval.reverse import pow_rev2
# M13g: ieee 1788's signals and bare constructors
from multiinterval.errors import NestedDerivativeError
from multiinterval.errors import PossiblyUndefinedOperationWarning
from multiinterval.errors import UndefinedOperationError
from multiinterval.literals import nums_to_interval
from multiinterval.literals import text_to_interval
# M13g: ieee 1788's decorated type and its constructors
from multiinterval.decorated import DecoratedInterval
from multiinterval.decorated import Decoration
from multiinterval.decorated import nums_to_decorated_interval
from multiinterval.decorated import set_dec
from multiinterval.decorated import text_to_decorated_interval
# M15: the solver stack's first part, autodiff and interval newton (H3)
from multiinterval.autodiff import Dual
from multiinterval.autodiff import derivative
from multiinterval.solver import Root
from multiinterval.solver import Roots
from multiinterval.solver import newton
# M16: the solver stack's second part, several variables (H3)
from multiinterval.autodiff import gradient
from multiinterval.autodiff import jacobian
from multiinterval.solver import RootBox
from multiinterval.solver import RootBoxes
from multiinterval.solver import solve
# M8: the time layer, datetimes and timedeltas over exact seconds (D4, D30)
from multiinterval.time_interval import DateTimeInterval
from multiinterval.time_interval import TimeDeltaInterval
from multiinterval.time_interval import _deprecated_end

EMPTY = MultiInterval()
REALS = MultiInterval(-_math.inf, _math.inf)  # the affine extended reals, both infinities included


def __getattr__(name: str) -> _Any:
    """`multiinterval.__version__`: the installed package's version, read from its metadata when first asked for
    (pyproject.toml's `version` is the one source; `importlib.metadata` stays off the import path). `NEG_INF` and
    `POS_INF` are deprecated names of `-math.inf` and `math.inf` as the ends of a time set"""
    if name == '__version__':
        from importlib.metadata import version
        return version('multiinterval')
    if name in ('NEG_INF', 'POS_INF'):
        return _deprecated_end(name, 2)
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


__all__ = [
    'MultiInterval',
    'OutwardMultiInterval',
    'EMPTY',
    'REALS',
    'Size',
    'Builder',
    'TruthSet',
    'Allen',
    'Cut',
    'Side',
    'IntervalWarning',
    'EmptySetPropagationWarning',
    'DomainClippedWarning',
    'IndeterminateResultWarning',
    'HullWarning',
    'PowerLimitWarning',
    'PrecisionLimitWarning',
    'StepLimitWarning',
    'sum_',
    'sum_abs',
    'sum_sqr',
    'dot',
    # reverse ops (M13e)
    'sqr_rev',
    'abs_rev',
    'pown_rev',
    'cosh_rev',
    'mul_rev',
    # periodic reverse ops (M13e)
    'sin_rev',
    'cos_rev',
    'tan_rev',
    # power reverse ops (M13e)
    'pow_rev1',
    'pow_rev2',
    # M13g: ieee 1788's signals and bare constructors
    'UndefinedOperationError',
    'PossiblyUndefinedOperationWarning',
    'text_to_interval',
    'nums_to_interval',
    # M13g: ieee 1788's decorated type and its constructors
    'DecoratedInterval',
    'Decoration',
    'set_dec',
    'text_to_decorated_interval',
    'nums_to_decorated_interval',
    # M15: the solver stack's first part, autodiff and interval newton (H3)
    'Dual',
    'derivative',
    'newton',
    'Root',
    'Roots',
    # M16: the solver stack's second part, several variables (H3)
    'gradient',
    'jacobian',
    'NestedDerivativeError',
    'solve',
    'RootBox',
    'RootBoxes',
    # M8: the time layer (D4, D30)
    'DateTimeInterval',
    'TimeDeltaInterval',
]
