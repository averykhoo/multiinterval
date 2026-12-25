"""
warning and exception classes

empty-set propagation and domain clipping are normal events in a solver loop, so they are
ignored by default, and so is a power of exact operands, or a literal's end, too long to build (`PowerLimitWarning`). giving up on a
value that needs too much work (`PrecisionLimitWarning`) is not ignored: it costs up to one ulp.
the filters are appended to the *end* of the warnings filter list, so any filter the user
installs -- before or after importing this package -- takes precedence. to use one as a
tripwire::

    warnings.simplefilter('error', EmptySetPropagationWarning)
"""
import warnings
from typing import Tuple


class IntervalWarning(UserWarning):
    """
    base class for every warning this package emits. the text is the same for the same kind of warning from the
    same operation, so python's default filter shows it once per line (IV-101). `op` is the operation as the
    caller wrote it (IV-102); `operands` holds, as strings, the values a warning is about, where it is about
    particular ones, and a traceback then shows them as a note
    """

    op: str = ''
    operands: Tuple[str, ...] = ()


class EmptySetPropagationWarning(IntervalWarning):
    """an operand was empty, so the result is empty (the image of an empty set)"""


class DomainClippedWarning(IntervalWarning):
    """an operation dropped input points outside its domain, e.g. `sqrt([-1, 4])`"""


class IndeterminateResultWarning(IntervalWarning):
    """
    the operand box is an indeterminate point, e.g. `1/[0]` or `[0] * [inf]`; the result is empty. `derivative`,
    `gradient` and `jacobian` also give it for a result to nearest that may be wrong (`multiinterval.autodiff`)
    """


class HullWarning(IntervalWarning):
    """
    the exact result has too many pieces to list (`floor([0, 1e6])`, or infinitely many, as in
    `floor([0, inf))`), so its hull was returned: a superset, with no pieces missing
    """


class PowerLimitWarning(IntervalWarning):
    """
    an exact operand's power is rational but longer than `elementary.EXACT_RESULT_LIMIT` bits (a constant, not a
    setting: do not assign to it), so it
    was not built: its tightest float enclosure was returned, in both classes (`M(2) ** 2 ** 60` and
    `M(2) ** M(2 ** 60)` = `(MAX, inf)`). pown, pow, exp2,
    exp10 (`ops`, `functions`) and a 1788 literal's end whose power of ten or two is too long to build
    (`multiinterval.literals`) emit it.
    ignored by default; `warnings.simplefilter('error', PowerLimitWarning)` makes it an
    error instead
    """


class PrecisionLimitWarning(IntervalWarning):
    """
    a value was given up on: rounding it needed more work than the budget allows, so the result is a neighbouring
    double, not the tightest one. emitted wherever a value is rounded by the Ziv loop (`elementary._ziv`, through
    `_give_up`) on an exact argument that may sit within 2**-K of a rounding boundary for any K: pow, pown and the
    powers of exact operands (an exact power whose root is irrational, or too close to a double to
    settle), and the named functions (`exp`, `log`, `sin`, `atan`, `sinh`, ... in every rounding direction,
    `atan2`, the reverse trigonometric operations) of an exact argument that is close to such a boundary. one more
    emitter, `elementary.compare` (called from `functions.py`'s `segment` and `mixed_segment`: cot, sec and csc): where two ends of a piece
    have equal or neighbouring doubles and it cannot order their values within the budget, the outer of the two doubles is given,
    closed (the lower for DOWN, the higher for UP): at most one ulp past the right end, and closed where the tight
    end may be open
    the reverse ops (`cosh_rev`, `sin_rev`, `pow_rev1`, ...) of a `MultiInterval` give it, once per call, also
    where they cannot tell within the budget whether a part of `x`, or a closed end of it, holds a solution. such a
    solution counts as none, and the result may leave out the double it rounds to; or, for a part of `x` in `sin_rev`,
    `cos_rev` and `tan_rev`, as one, and the result may hold a double that no solution in `x` rounds to. the one-ulp
    promises below are about a value that was rounded: they do not cover a solution left out or kept there
    * a directed result (the lower end rounded down, the upper rounded up, and so the outward class) is the outward
      neighbour of the tight double: still a valid bound, at most one ulp looser. a directed give-up at overflow can be
      `+-inf` (a valid enclosure of a value a hair below the largest double)
    * a result rounded to nearest is one of the two doubles around the value, the one with the even mantissa, within
      one ulp of the value; it may not be the nearest, and it is never `+-inf` for a finite value (the largest finite
      double where the midpoint rounds to inf)
    the budget is a private deterministic integer work meter (`elementary._WORK_BUDGET`, 2**36 units), never a clock and
    never a setting, so every machine gives up at the same place; it is charged per value rounded (one end of one
    result) and a give-up only comes from an enclosure already narrow enough to round to two neighbouring doubles.
    nominally about 17 s; measured on one laptop (pure path, cold process, 2026-12-09): the named-function hard cases of
    `tests/test_precision_limit.py` at 64000 bits from a boundary 0.3 s (`sin`; `MultiInterval(x).sin()` at that case,
    both ends, 0.9 s, measured separately on 2026-12-10), 0.4 s (`atan`, `atan2`), 0.8 s (`log`),
    3.8 s (the compare corner) and 10 s (`sin_rev`). neither its value nor its unit is promised:
    which inputs warn, and which double they get, may change in a 2.x, which may return the tight double where 2.0.0
    gave up. what is kept is this class and the guarantee above
    two remedies: `warnings.simplefilter('error', PrecisionLimitWarning)` fails instead of returning the neighbour,
    and `MULTIINTERVAL_BACKEND=gmpy2` rounds a short dyadic argument (numerator and denominator up to 2**20 bits) of
    the functions gmpy2 answers in MPFR, so it returns the tight double, without the warning. that is only some
    sites: the message names the remedy exactly where gmpy2 answers the function, and not for `log` to
    a base, `acoth`, `rootn` with n < 1 or n >= 2**31, a reverse operation off its principal branch, or the compare corner. not ignored by
    default (unlike `PowerLimitWarning`, where nothing is lost); `warnings.simplefilter('ignore',
    PrecisionLimitWarning)` silences it
    """


class StepLimitWarning(IntervalWarning):
    """
    `newton` or `solve` reached `max_steps` and stopped early: every zero is still in a returned root, but a root may
    be wider than `tol`, unproved, or hold no zero. given once per call, and only for a `max_steps` of the default
    (10000) or more: a smaller one is a budget the caller chose (IV-100). not ignored by default
    """


# ieee 1788's signals (M13g, D16). in 1788 each is a flag and the result is returned; here, by the
# owner's choice (2026-09-26), invalid input raises and a possibly-invalid one warns


class UndefinedOperationError(ValueError):
    """
    ieee 1788's `UndefinedOperation`: a 1788 constructor was given invalid input (`[2, 1]`, `"[ foo ]"`,
    `NaN`). a `ValueError`, as `MultiInterval(2, 1)` raises; 1788 would return empty (or NaI)
    """


class NestedDerivativeError(TypeError):
    """
    a derivative inside the function of another one that is still running, where the result cannot be had or be told:
    a `newton` or `solve` whose function uses the outer `Dual`, a `Dual` made by hand that may be of either derivative, or
    a `Dual` of a derivative running in another thread that is returned. also a `Dual` kept from a derivative that is over
    and used in one that is running, or in `newton` or `solve` (from a cache keyed by `x.value`, say). other
    derivatives nest (`multiinterval.autodiff`)
    """


class PossiblyUndefinedOperationWarning(IntervalWarning):
    """
    ieee 1788's `PossiblyUndefinedOperation`: the input may be invalid and the result is returned.
    the package's parsers are exact, so they decide validity and do not emit it today
    """


warnings.filterwarnings('ignore', category=EmptySetPropagationWarning, append=True)
warnings.filterwarnings('ignore', category=DomainClippedWarning, append=True)
warnings.filterwarnings('ignore', category=PowerLimitWarning, append=True)
