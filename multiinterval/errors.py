"""
warning and exception classes

empty-set propagation and domain clipping are normal events in a solver loop, so they are
ignored by default, and so is a power of exact operands too long to build (`PowerLimitWarning`). giving up on a
value that needs too much work (`PrecisionLimitWarning`) is not ignored: it costs up to one ulp.
the filters are appended to the *end* of the warnings filter list, so any filter the user
installs -- before or after importing this package -- takes precedence. to use one as a
tripwire::

    warnings.simplefilter('error', EmptySetPropagationWarning)
"""
import warnings


class IntervalWarning(UserWarning):
    """base class for every warning this package emits"""


class EmptySetPropagationWarning(IntervalWarning):
    """an operand was empty, so the result is empty (the image of an empty set)"""


class DomainClippedWarning(IntervalWarning):
    """an operation dropped input points outside its domain, e.g. `sqrt([-1, 4])`"""


class IndeterminateResultWarning(IntervalWarning):
    """the operand box is an indeterminate point, e.g. `1/[0]` or `[0] * [inf]`; the result is empty"""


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
    exp10 and a 1788 literal's end whose power is too long to build (`multiinterval.literals`) emit it.
    ignored by default; `warnings.simplefilter('error', PowerLimitWarning)` makes it an
    error instead
    """


class PrecisionLimitWarning(IntervalWarning):
    """
    a value was given up on: rounding it needed more work than the budget allows, so the result is a neighbouring
    double, not the tightest one. pow, pown and the powers of exact operands emit it where the power is so close to a
    rounding boundary (a double, or a midpoint between two) that settling it takes millions of bits: an exact power too
    long to build (`(2 + Fraction(1, 2 ** 2000000)) ** 600`), or an irrational one (`(4 + Fraction(1, 2 ** 20000)) ** Fraction(1, 2)`). the budget is a count of integer work, never a clock, so every machine
    gives up at the same place. it is not a setting (a private constant: today 2**36 units, about 17 s on one laptop
    in 2026, past about 8192 bits of working precision), and neither its value nor its unit is promised: which inputs
    warn, and which double they get, may change in a 2.x, which may return the tight double where 2.0.0 gave up. what
    is kept is this class and its guarantee:
    * a directed result (the lower end rounded down, the upper rounded up, and so the outward class) is still a valid
      bound, at most one ulp looser than the tight one
    * a result rounded to nearest is one of the two doubles around the value: the one with the even mantissa, within
      one ulp of the value, and it may not be the nearest
    two remedies: `warnings.simplefilter('error', PrecisionLimitWarning)` fails instead of returning the neighbour,
    and `MULTIINTERVAL_BACKEND=gmpy2` rounds exact dyadic operands (numerator and denominator up to 2**20 bits) in
    MPFR, so it returns the tight double, without the warning. not ignored by default (unlike `PowerLimitWarning`,
    where nothing is lost); `warnings.simplefilter('ignore', PrecisionLimitWarning)` silences it
    """


# ieee 1788's signals (M13g, D16). in 1788 each is a flag and the result is returned; here, by the
# owner's choice (2026-09-26), invalid input raises and a possibly-invalid one warns


class UndefinedOperationError(ValueError):
    """
    ieee 1788's `UndefinedOperation`: a 1788 constructor was given invalid input (`[2, 1]`, `"[ foo ]"`,
    `NaN`). a `ValueError`, as `MultiInterval(2, 1)` raises; 1788 would return empty (or NaI)
    """


class PossiblyUndefinedOperationWarning(IntervalWarning):
    """
    ieee 1788's `PossiblyUndefinedOperation`: the input may be invalid and the result is returned.
    the package's parsers are exact, so they decide validity and do not emit it today
    """


warnings.filterwarnings('ignore', category=EmptySetPropagationWarning, append=True)
warnings.filterwarnings('ignore', category=DomainClippedWarning, append=True)
warnings.filterwarnings('ignore', category=PowerLimitWarning, append=True)
