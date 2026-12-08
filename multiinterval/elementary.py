"""
elementary functions at one exact point, correctly rounded

`rounded(name, x, direction)` is `f(x)` rounded to a double to nearest, down or up, for an exact x
(int or Fraction, or ±inf where f has a limit there); `exact(name, x)` is `f(x)` itself where it is
rational (`sqrt(9/4)`, `exp(0)`, `log2(1/8)`, `tanh(inf)`) and None where it is not. `name` is one
of `NAMES`, or `rootn`; `log` also takes a `base`, and `rootn` its degree n (an int other than 0) in
the same argument. `rounded_pow(x, y, direction)` and `exact_pow(x, y)` are the same for `x ** y`.

nothing here calls libm. a value is enclosed between two dyadic rationals at a working precision of
p bits, every rounding error bounded, and p is doubled until both ends of the enclosure round to the
same double (ziv's strategy). that terminates because an irrational number is never a double nor the
midpoint of two, and the rational values are exactly the ones `exact` returns: for a rational x the
values of exp, log, sin, atan, sinh and their kin are transcendental unless x is the obvious point
(lindemann-weierstrass, gelfond-schneider), `2 ** x` and `10 ** x` are irrational unless x is an int,
`sqrt(x)` unless x is a square (and the n-th root unless x is an n-th power, so `x ** (a/b)` in lowest
terms unless x is a b-th power). so a directed result is a true bound, a nearest result is the
correctly rounded one, and both are the same on every platform.

the enclosures are fixed-point intervals: a pair of ints `(lo, hi)` standing for
`[lo / 2**p, hi / 2**p]`, where every operation rounds its low end down and its high end up.
"""
import math
import struct
from fractions import Fraction
from functools import lru_cache
from typing import Optional
from typing import Tuple

from multiinterval.rounding import DOWN
from multiinterval.rounding import MAX
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import is_infinite
from multiinterval.rounding import round_rational
from multiinterval import backend
from multiinterval.applicator import warn
from multiinterval.errors import PrecisionLimitWarning

INF = math.inf

NAMES = ('sqrt', 'exp', 'exp2', 'exp10', 'log', 'log2', 'log10', 'sin', 'cos', 'tan', 'asin', 'acos',
         'atan', 'sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh',
         'expm1', 'log1p', 'cbrt', 'cot', 'sec', 'csc', 'acot', 'coth', 'csch', 'sech', 'acoth')
# the poles at 0, where `exact` and `rounded` have no value to give (the set level takes the limits)
POLE_AT_ZERO = ('cot', 'csc', 'coth', 'csch')

_START_PRECISION = 64
# the two limits on building a power exactly, both on `exact_power_bits` (|n| times the longer of the
# base's numerator and denominator in bits). a power past its limit is not built: it is rounded like an
# irrational value, which past the float range means [max float, inf] (owner, 2026-10-03, Q17):
# * EXACT_RESULT_LIMIT, for exact operands (int, Fraction): the one limit pown, pow and exp2/exp10 share.
#   2**22 bits (about 1.26M digits) still builds in under a second on this laptop (0.66 s, 2026-10-03,
#   `references/owner-questions-2026-10-03/pown.md` §0); past it the result is a float enclosure
# * EXACT_POWER_LIMIT, for a float operand: the rounded double is the same either way, so the exact build
#   is a speed choice only, kept short (`rounded_pow`'s ziv route costs the same for any n)
# both are constants, not settings (IV-33): the marker premise check (`ops._check_marker_premises`) reads them at
# import, so assigning to them afterwards is unsupported and can stall (IV-22); the public contract is the
# 'a power too long to build' rule and `PowerLimitWarning`, not these names
EXACT_RESULT_LIMIT = 1 << 22
EXACT_POWER_LIMIT = 100000
_MAX_PRECISION = 1 << 22  # a guard against a missed exact case, which would otherwise loop forever
# `rounded_pow` of exact operands whose power sits within 2**-k of a rounding breakpoint (IV-5) stalls ziv for k bits
# of log/exp in pure python; so ziv gives up at _ZIV_EXACT_CAP bits (float hard cases end by 128-256, so a float
# corner never reaches it) and the exact power is built if it is at most _AFFORDABLE_POWER bits (`exact_power_bits`):
# 2**26 bits builds and rounds in about 0.6 s on this laptop (2026-12-06; 2**27 1.3 s, 2**28 3 s)
_ZIV_EXACT_CAP = 1 << 12
_AFFORDABLE_POWER = 1 << 26
# past both (a power too long to build, within 2**-_ZIV_EXACT_CAP of a breakpoint: `(2 + 2**-2000000) ** 600`, RISK-2)
# ziv goes on under a metered work budget (D-108): per iteration at working precision q it charges
# `(k_log + k_exp + 12) * q * isqrt(q) + q * q // 4` units (the series terms summed, 12 squarings, ln 2; about 0.25 ns
# a unit here, 2026-12-08), and gives up before a doubling that would take the total past _POWER_BUDGET. integers
# only and no clock (D-106: a clock makes the answer depend on the machine and its load), so every machine gives
# up at the same precision, and the result is then the outward double of the last enclosure with a `PrecisionLimitWarning`:
# a valid bound, one ulp looser than the tight one at most (NEAREST: the even one of the two doubles it straddles).
# 2**36 (owner, D-109) is about 17 s nominal, 8.4 s to 17 s observed here (2026-12-08). a fixed precision would not do:
# at one precision the cost differs about 90 times between inputs. a private constant, not a setting (yet)
_POWER_BUDGET = 1 << 36

Fix = Tuple[int, int]  # a fixed-point enclosure at an implied precision p


class _Retry(Exception):
    """the enclosure at this precision cannot answer (a divisor or a sign straddles zero)"""


# FIXED-POINT INTERVAL ARITHMETIC

def _fix(x, p: int) -> Fix:
    """the enclosure of an exact rational"""
    x = Fraction(x)
    n, d = x.numerator << p, x.denominator
    return n // d, -(-n // d)


def _one(p: int) -> Fix:
    return 1 << p, 1 << p


def _fractions(a: Fix, p: int) -> Tuple[Fraction, Fraction]:
    return Fraction(a[0], 1 << p), Fraction(a[1], 1 << p)


def _add(a: Fix, b: Fix) -> Fix:
    return a[0] + b[0], a[1] + b[1]


def _sub(a: Fix, b: Fix) -> Fix:
    return a[0] - b[1], a[1] - b[0]


def _neg(a: Fix) -> Fix:
    return -a[1], -a[0]


def _widen(a: Fix, e: int) -> Fix:
    return a[0] - e, a[1] + e


def _mul(a: Fix, b: Fix, p: int) -> Fix:
    products = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
    return min(products) >> p, -(-max(products) >> p)


def _div(a: Fix, b: Fix, p: int) -> Fix:
    if b[0] <= 0 <= b[1]:
        raise _Retry
    return (min((x << p) // y for x in a for y in b),
            max(-(-(x << p) // y) for x in a for y in b))


def _scale(a: Fix, n: int) -> Fix:
    """times an exact int"""
    return (a[0] * n, a[1] * n) if n >= 0 else (a[1] * n, a[0] * n)


def _div_int(a: Fix, n: int) -> Fix:
    """divided by an int n > 0"""
    return a[0] // n, -(-a[1] // n)


def _shift(a: Fix, k: int) -> Fix:
    """times 2**k"""
    if k >= 0:
        return a[0] << k, a[1] << k
    return a[0] >> -k, -(-a[1] >> -k)


def _magnitude(a: Fix) -> int:
    return max(abs(a[0]), abs(a[1]))


# CONSTANTS

def _series_atan_inv(n: int, p: int, alternating: bool) -> Fix:
    """
    atan(1/n) (alternating) or atanh(1/n) for an int n >= 2: sum of ±1 / ((2k+1) n**(2k+1)). each term
    is two floors of an exact quotient, so it is low by less than 2 units; the omitted tail is below
    one unit for atan (alternating, decreasing) and below 4/3 of one for atanh (geometric, n >= 2)
    """
    power = (1 << p) // n
    n2 = n * n
    total = k = 0
    while power:
        term = power // (2 * k + 1)
        total += -term if alternating and k % 2 else term
        power //= n2
        k += 1
    return _widen((total, total), 2 * k + 2)


def _guard(p: int) -> int:
    return p.bit_length() + 8


def _cached(compute):
    """a constant computed at the next multiple of 64 bits and cached there"""
    at = lru_cache(maxsize=16)(compute)

    def constant(p: int) -> Fix:
        top = (p + 63) // 64 * 64
        return _shift(at(top), p - top)
    constant.__doc__ = compute.__doc__
    return constant


_CHUDNOVSKY_A, _CHUDNOVSKY_B, _CHUDNOVSKY_C = 13591409, 545140134, 640320
_CHUDNOVSKY_C3_24 = _CHUDNOVSKY_C ** 3 // 24
_CHUDNOVSKY_BITS = 45  # every term is smaller than the last by at least this many bits, see `_pi`


def _chudnovsky_split(a: int, b: int) -> Tuple[int, int, int]:
    """(P, Q, T) of the terms a <= j < b of the chudnovsky series, by binary splitting; T / Q is their sum from j = a at P(a)/Q(a) = 1"""
    if b - a == 1:
        if a == 0:
            p = q = 1
        else:
            p = (6 * a - 5) * (2 * a - 1) * (6 * a - 1)
            q = a * a * a * _CHUDNOVSKY_C3_24
        t = p * (_CHUDNOVSKY_A + _CHUDNOVSKY_B * a)
        return p, q, -t if a & 1 else t
    m = (a + b) // 2
    p1, q1, t1 = _chudnovsky_split(a, m)
    p2, q2, t2 = _chudnovsky_split(m, b)
    return p1 * p2, q1 * q2, q2 * t1 + p1 * t2


@_cached
def _pi(p: int) -> Fix:
    """
    chudnovsky: pi = 426880 sqrt(10005) / S, S = sum of t_j, t_j = (-1)**j (6j)! (A + B j) / ((3j)! (j!)**3 C**(3j)),
    the first N terms by binary splitting as exact ints T / Q (quasi-linear in p, where machin's two series were
    quadratic)

    the enclosure: the t_j alternate and shrink (below), so S lies between T / Q and T / Q + t_N, within |t_N| of
    T / Q. the ratio |t_(j+1) / t_j| = 24 (6a-5)(2a-1)(6a-1) / (a**3 C**3) * (A + B a) / (A + B (a-1)), a = j + 1:
    at a = 1 it is 120 (A + B) / A / C**3 < 4934 / C**3; for a >= 2 the first factor is 1728 a**3 times
    (1 - 5/6a)(1 - 1/2a)(1 - 1/6a) < 1, so it is below 1728 / C**3, and the second factor falls from
    (A + 2B) / (A + B) < 1.98, so the ratio is below 3425 / C**3. so every ratio is below 4934 / C**3 < 2**-45.5 (C**3 > 2**57.8), and with t_0 = A < 2**24,
    |t_N| < 2**(24 - 45 N). N = (p + 64) // 45 + 2 makes that below 2**-(p + 41), and S is a bit over 13.5 million
    (t_1 / t_0 is below 1e-8). sqrt(10005) 2**p lies in [s, s + 1) for s = isqrt(10005 * 4**p). the ends are floor and ceil
    of the exact quotients at the worst corners, so the width is at most 3 units (the test holds it at 4)
    """
    n = (p + 64) // _CHUDNOVSKY_BITS + 2
    _, q, t = _chudnovsky_split(0, n)
    m = p + 40  # S is within 2**-m of T / Q: between (T 2**m - Q) / (Q 2**m) and (T 2**m + Q) / (Q 2**m)
    s = math.isqrt(10005 << (2 * p))
    k = 426880
    lo = k * s * q << m
    lo //= (t << m) + q
    hi = k * (s + 1) * q << m
    hi = -(-hi // ((t << m) - q))
    return lo, hi


@_cached
def _ln2(p: int) -> Fix:
    """ln 2 = 2 atanh(1/3)"""
    q = p + _guard(p)
    return _shift(_scale(_series_atan_inv(3, q, False), 2), p - q)


@_cached
def _ln10(p: int) -> Fix:
    """ln 10 = 3 ln 2 + ln(5/4) = 3 ln 2 + 2 atanh(1/9)"""
    q = p + _guard(p)
    return _shift(_add(_scale(_ln2(q), 3), _scale(_series_atan_inv(9, q, False), 2)), p - q)


# CORE SERIES (each returns an enclosure at precision p)

def _exp_fix(x: Fix, p: int, work=None) -> Tuple[Fraction, Fraction]:
    """
    exp over an enclosure x (|x| < 2**12), as Fractions: x = k ln 2 + r, then exp(r / 2**s) by taylor
    and s squarings. the squarings double the relative error s times, which the guard bits pay for. a `work` meters
    the terms; ln 2 is left out where k is 0
    """
    s = 12
    mid = float(Fraction(x[0] + x[1], 2 << p))  # an estimate: any k that leaves |r| small is correct
    k = round(mid / math.log(2))
    q = p + s + 24
    xq = _shift(x, q - p)
    r = _shift(_sub(xq, _scale(_ln2(q), k)) if k else xq, -s)
    one = _one(q)
    total = term = one
    n = 0
    while True:
        n += 1
        term = _div_int(_mul(term, r, q), n)
        total = _add(total, term)
        m = _magnitude(term)
        if m <= 1:
            break
    if work is not None:
        work.terms += n
        work.ln2 = work.ln2 or k != 0
    # |r| < 1/2, so the omitted terms add up to less than twice the last one
    e = _widen(total, 2 * m + 2)
    for _ in range(s):
        e = _mul(e, e, q)
    lo, hi = _fractions(e, q)
    scale = Fraction(2) ** k
    return lo * scale, hi * scale


def _log_rational(x: Fraction, p: int, work=None) -> Fix:
    """
    ln x for an exact x > 0: x = 2**e y with y in [2/3, 4/3], ln y = 2 atanh((y - 1) / (y + 1)). a `work` meters the
    terms; ln 2 is left out where e is 0
    """
    # y = N / D with ints, never normalised: a Fraction would take a gcd of size-bit ints, and that was 26 s at 10**1000000
    e = x.numerator.bit_length() - x.denominator.bit_length()
    num, den = (x.numerator, x.denominator << e) if e >= 0 else (x.numerator << -e, x.denominator)
    if 3 * num > 4 * den:
        den, e = den << 1, e + 1
    elif 3 * num < 2 * den:
        num, e = num << 1, e - 1
    q = p + _guard(p) + abs(e).bit_length()
    # t = (y - 1) / (y + 1), |t| <= 1/5; `_fix` of it, floor and ceiling of the same exact quotient
    top, bottom = (num - den) << q, num + den
    tt = top // bottom, -(-top // bottom)
    t2 = _mul(tt, tt, q)
    total = power = tt
    k = 0
    while True:
        k += 1
        power = _mul(power, t2, q)
        term = _div_int(power, 2 * k + 1)
        total = _add(total, term)
        m = _magnitude(term)
        if m <= 1:
            break
    atanh = _widen(total, 2 * m + 2)
    if work is not None:
        work.terms += k
        work.ln2 = work.ln2 or e != 0
    if e == 0:  # ln 2 times 0, and `_ln2` at this precision is the slowest part of a near-1 log
        return _shift(_scale(atanh, 2), p - q)
    return _shift(_add(_scale(atanh, 2), _scale(_ln2(q), e)), p - q)


def _log_fractions(lo: Fraction, hi: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    """ln over [lo, hi], 0 < lo <= hi, as Fractions (ln is increasing)"""
    if lo <= 0:
        raise _Retry
    return _fractions(_log_rational(lo, p), p)[0], _fractions(_log_rational(hi, p), p)[1]


def _atan_rational(x: Fraction, p: int) -> Fix:
    """
    atan x for an exact x: odd; pi/2 - atan(1/x) above 1; below 1 the angle is halved three times
    (`t -> t / (1 + sqrt(1 + t**2))`) before the series
    """
    if x < 0:
        return _neg(_atan_rational(-x, p))
    if x == 0:
        return 0, 0
    if x > 1:
        return _sub(_shift(_pi(p), -1), _atan_rational(1 / x, p))
    q = p + _guard(p) + 4
    one = _one(q)
    t = _fix(x, q)
    for _ in range(3):
        root = _sqrt_fix(_add(_mul(t, t, q), one), q)
        t = _div(t, _add(one, root), q)
    t2 = _mul(t, t, q)
    total = power = t
    k = 0
    while True:
        k += 1
        power = _neg(_mul(power, t2, q))
        term = _div_int(power, 2 * k + 1)
        total = _add(total, term)
        m = _magnitude(term)
        if m <= 1:
            break
    return _shift(_scale(_widen(total, 2 * m + 2), 8), p - q)


def _atan_fractions(lo: Fraction, hi: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    """atan over [lo, hi] (increasing)"""
    return _fractions(_atan_rational(lo, p), p)[0], _fractions(_atan_rational(hi, p), p)[1]


def _sqrt_fix(a: Fix, p: int) -> Fix:
    """sqrt over an enclosure of a value >= 0"""
    lo = math.isqrt(max(a[0], 0) << p)
    h = max(a[1], 0) << p
    r = math.isqrt(h)
    return lo, r if r * r == h else r + 1


def _sqrt_fractions(x: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    """sqrt of an exact x > 0 with p bits of relative precision: sqrt(n / d) = sqrt(n d) / d"""
    n = x.numerator * x.denominator
    k = max(0, p - n.bit_length() // 2)
    s = math.isqrt(n << (2 * k))
    d = x.denominator << k
    return Fraction(s, d), Fraction(s + 1, d)


def _round_half_even(num: int, den: int) -> int:
    """`round(Fraction(num, den))` for den > 0, without the gcd"""
    k, rest = divmod(2 * num + den, 2 * den)  # floor(num/den + 1/2)
    return k - 1 if rest == 0 and k & 1 else k  # a tie rounded up to an odd k: the even one is below


def _sin_cos(x: Fraction, p: int) -> Tuple[Fix, Fix]:
    """(sin x, cos x) for an exact x: x = k pi/2 + r with |r| <= pi/4 (plus a hair), then taylor"""
    q = p + _guard(p)
    if 4 * abs(x.numerator) <= 3 * x.denominator:
        # |x| <= 3/4 < pi/4: k is 0 (as the division below would find: |x| / (pi/2) < 1/2) and r is x. no pi. `_fix(x, q)` is
        # the very pair the general route reaches, floors of the floor of x 2**w, and ceilings of the ceiling
        k, r = 0, _fix(x, q)
    else:
        size = max(0, abs(x.numerator).bit_length() - x.denominator.bit_length()) + 2
        w = p + size + _guard(p)
        half_pi = _shift(_pi(w), -1)
        xw = _fix(x, w)
        # k = round(mid x / mid half_pi) by integers (a Fraction of size-bit ints costs a gcd)
        k = _round_half_even(xw[0] + xw[1], half_pi[0] + half_pi[1])
        r = _shift(_sub(xw, _scale(half_pi, k)), q - w)
    r2 = _mul(r, r, q)
    s = _series_sin_cos(r, r2, q, 1)
    c = _series_sin_cos(_one(q), r2, q, 0)
    quadrant = k % 4
    sin, cos = ((s, c), (c, _neg(s)), (_neg(s), _neg(c)), (_neg(c), s))[quadrant]
    return _shift(sin, p - q), _shift(cos, p - q)


def _series_sin_cos(first: Fix, r2: Fix, q: int, odd: int) -> Fix:
    """sum of (-1)**k r**(2k+odd) / (2k+odd)!; |r| < 0.8, so the terms shrink at least tenfold"""
    total = term = first
    n = odd
    while True:
        term = _neg(_mul(term, r2, q))
        term = _div_int(term, (n + 1) * (n + 2))
        n += 2
        total = _add(total, term)
        m = _magnitude(term)
        if m <= 1:
            break
    return _widen(total, 2 * m + 2)


# ENCLOSURES OF THE FUNCTIONS (x exact and finite, inside the domain, not an exact case)

def _enclose(name: str, x: Fraction, p: int, base=None) -> Tuple[Fraction, Fraction]:
    if name == 'sqrt':
        return _sqrt_fractions(x, p)
    if name == 'exp':
        return _exp_fix(_fix(x, p), p)
    if name == 'exp2':
        q = p + 16
        return _exp_fix(_mul(_fix(x, q), _ln2(q), q), q)
    if name == 'exp10':
        q = p + 16
        return _exp_fix(_mul(_fix(x, q), _ln10(q), q), q)
    if name == 'log':
        if base is not None:
            return _fractions(_div(_log_rational(x, p), _log_rational(Fraction(base), p), p), p)
        return _fractions(_log_rational(x, p), p)
    if name == 'log2':
        return _fractions(_div(_log_rational(x, p), _ln2(p), p), p)
    if name == 'log10':
        return _fractions(_div(_log_rational(x, p), _ln10(p), p), p)
    if name in ('sin', 'cos', 'tan'):
        s, c = _sin_cos(x, p)
        if name == 'sin':
            return _fractions(s, p)
        if name == 'cos':
            return _fractions(c, p)
        return _fractions(_div(s, c, p), p)
    if name == 'atan':
        return _fractions(_atan_rational(x, p), p)
    if name == 'asin':
        if abs(x) == 1:
            lo, hi = _fractions(_shift(_pi(p), -1), p)
            return (lo, hi) if x > 0 else (-hi, -lo)
        if abs(x) > Fraction(1, 2):
            # asin x = ±(pi/2 - acos |x|), and acos has no cancellation near 1, where sqrt(1 - x**2) straddles 0 until the
            # precision passes the distance to 1 (a `_Retry` at every precision before: 31 s at 1 - 2**-400000)
            acos_lo, acos_hi = _enclose('acos', abs(x), p)
            half_lo, half_hi = _fractions(_shift(_pi(p), -1), p)
            lo, hi = half_lo - acos_hi, half_hi - acos_lo
            return (lo, hi) if x > 0 else (-hi, -lo)
        # asin x = atan(x / sqrt(1 - x**2)), |x| <= 1/2
        root = _sqrt_fix(_fix(1 - x * x, p), p)
        return _atan_fractions(*_fractions(_div(_fix(x, p), root, p), p), p)
    if name == 'acos':
        if x == -1:
            return _fractions(_pi(p), p)
        # acos x = 2 atan(sqrt((1 - x) / (1 + x))), |x| < 1: no cancellation near 1
        lo, hi = _atan_fractions(*_fractions(_sqrt_fix(_fix((1 - x) / (1 + x), p), p), p), p)
        return 2 * lo, 2 * hi
    if name in ('sinh', 'cosh', 'tanh'):
        return _hyperbolic(name, x, p)
    if name == 'asinh':
        if x < 0:
            lo, hi = _enclose('asinh', -x, p)
            return -hi, -lo
        # asinh x = ln(x + sqrt(x**2 + 1))
        v = _add(_fix(x, p), _sqrt_fix(_fix(x * x + 1, p), p))
        return _log_fractions(*_fractions(v, p), p)
    if name == 'acosh':
        # acosh x = ln(x + sqrt(x**2 - 1)), x > 1
        v = _add(_fix(x, p), _sqrt_fix(_fix(x * x - 1, p), p))
        return _log_fractions(*_fractions(v, p), p)
    if name == 'atanh':
        # atanh x = ln((1 + x) / (1 - x)) / 2, |x| < 1
        lo, hi = _fractions(_log_rational((1 + x) / (1 - x), p), p)
        return lo / 2, hi / 2
    if name == 'expm1':
        return _expm1_fractions(x, p)
    if name == 'log1p':
        # ln(1 + x) of the exact 1 + x; the series' error is absolute, so a small x needs more bits
        q = p + _tiny_bits(x)
        return _fractions(_log_rational(1 + x, q), q)
    if name == 'cbrt':
        return _root_fractions(x, 3, p)
    if name == 'rootn':
        return _root_fractions(x, base, p)
    if name in ('cot', 'csc', 'sec'):
        s, c = _sin_cos(x, p)
        top, bottom = {'cot': (c, s), 'csc': (_one(p), s), 'sec': (_one(p), c)}[name]
        return _fractions(_div(top, bottom, p), p)
    if name == 'acot':
        # pi/2 - atan x, continuous and falling from pi to 0: atan(1/x) above 0, pi + atan(1/x) below
        if x == 0:
            return _fractions(_shift(_pi(p), -1), p)
        angle = _atan_rational(1 / x, p)
        return _fractions(angle if x > 0 else _add(_pi(p), angle), p)
    if name in ('coth', 'csch', 'sech'):
        return _reciprocal_hyperbolic(name, x, p)
    if name == 'acoth':
        # acoth x = atanh(1/x) = ln((x + 1) / (x - 1)) / 2, |x| > 1
        lo, hi = _fractions(_log_rational((x + 1) / (x - 1), p), p)
        return lo / 2, hi / 2
    raise ValueError(f'unknown function {name!r}')


def _tiny_bits(x: Fraction) -> int:
    """how far below 1 |x| is, in bits (0 for |x| >= 1/2): the extra precision a value near x needs"""
    return max(0, x.denominator.bit_length() - abs(x.numerator).bit_length()) + 8


def _expm1_fractions(x: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    """exp(x) - 1 for an exact x (|x| < 2**12), with p bits relative to the value even near 0"""
    q = p + _tiny_bits(x)
    lo, hi = _exp_fix(_fix(x, q), q)
    return lo - 1, hi - 1


def _root_fractions(x: Fraction, n: int, p: int) -> Tuple[Fraction, Fraction]:
    """the n-th root of an exact x != 0 (n odd if x < 0; n < 0 for its reciprocal) as exp(ln|x| / n)"""
    if x < 0:
        lo, hi = _root_fractions(-x, n, p)
        return -hi, -lo
    q = p + 16
    ln = _log_rational(x, q)
    return _exp_fix(_div_int(ln, n) if n > 0 else _neg(_div_int(ln, -n)), q)


def _reciprocal_hyperbolic(name: str, x: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    """coth, csch (x != 0) and sech, from exp and expm1 so that nothing cancels near 0"""
    if name == 'sech':
        # 2 / (e + 1/e) falls as e = exp|x| >= 1 rises
        lo, hi = _exp_fix(_fix(abs(x), p), p)
        lo = max(lo, Fraction(1))
        return 2 / (hi + 1 / hi), 2 / (lo + 1 / lo)
    if x < 0:  # both odd
        lo, hi = _reciprocal_hyperbolic(name, -x, p)
        return -hi, -lo
    if name == 'coth':
        # 1 + 2 / expm1(2x), falling as expm1(2x) > 0 rises
        lo, hi = _expm1_fractions(2 * x, p)
        if lo <= 0:
            raise _Retry
        return 1 + 2 / hi, 1 + 2 / lo
    # csch x = 2 / (expm1(x) - expm1(-x)), the difference being 2 sinh x > 0
    a_lo, a_hi = _expm1_fractions(x, p)
    b_lo, b_hi = _expm1_fractions(-x, p)
    if a_lo - b_hi <= 0:
        raise _Retry
    return 2 / (a_hi - b_lo), 2 / (a_lo - b_hi)


def _hyperbolic(name: str, x: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    if name == 'cosh':
        # (e + 1/e) / 2 rises with e for e >= 1, and e = exp|x| >= 1
        lo, hi = _exp_fix(_fix(abs(x), p), p)
        lo = max(lo, Fraction(1))
        return (lo + 1 / lo) / 2, (hi + 1 / hi) / 2
    if x < 0:
        lo, hi = _hyperbolic(name, -x, p)
        return -hi, -lo
    if name == 'sinh':
        # (e - 1/e) / 2 rises with e
        lo, hi = _exp_fix(_fix(x, p), p)
        if lo <= 0:
            raise _Retry
        return (lo - 1 / lo) / 2, (hi - 1 / hi) / 2
    # tanh x = 1 - 2 / (exp(2x) + 1), rising with exp(2x)
    lo, hi = _exp_fix(_fix(2 * x, p), p)
    if lo <= -1:
        raise _Retry
    return 1 - 2 / (lo + 1), 1 - 2 / (hi + 1)


# EXACT VALUES

# each function's domain where it is not the whole extended line, its ends included (each holds a value or a
# one-sided limit): the set layer's (`functions.domain`), which clips before it calls here. pinned to it by
# tests/test_elementary.py::test_the_scalar_domain_is_the_set_layers
_DOMAIN = {'sqrt': (0, INF), 'log': (0, INF), 'log2': (0, INF), 'log10': (0, INF), 'log1p': (-1, INF),
           'asin': (-1, 1), 'acos': (-1, 1), 'acosh': (1, INF), 'atanh': (-1, 1)}
_FINITE_ONLY = ('sin', 'cos', 'tan', 'cot', 'sec', 'csc')


def _check_domain(name: str, x, base) -> None:
    """a ValueError where x is outside f's domain: past it the series and ziv's loop never settle"""
    if name == 'rootn':
        outside = base % 2 == 0 and x < 0
    elif name == 'acoth':
        outside = -1 < x < 1
    elif name in _FINITE_ONLY:
        outside = is_infinite(x)
    else:
        low, high = _DOMAIN.get(name, (-INF, INF))
        outside = not low <= x <= high
    if outside:
        raise ValueError(f'{name} has no value at {x}, outside its domain')


def exact(name: str, x, base=None, limit: int = EXACT_RESULT_LIMIT):
    """
    `f(x)` where it is rational or ±inf, None where it is irrational (then `rounded` is needed). x is
    an exact value (int, Fraction, ±inf) inside f's domain, the domain's ends included. `exp2` and
    `exp10` of an int are rational but not built past `limit` (`exact_power_bits` of 2 or 10 and x):
    None there too, and `rounded` rounds them (a caller with a float x passes `EXACT_POWER_LIMIT`)

    >>> exact('sqrt', Fraction(9, 4)), exact('log2', Fraction(1, 8)), exact('tanh', -INF)
    (Fraction(3, 2), -3, -1)
    >>> exact('exp', 1) is None
    True
    """
    _check_domain(name, x, base)
    if name == 'rootn':
        return _exact_rootn(x, base)
    if is_infinite(x):
        return _AT_INFINITY[name](x, base)
    x = Fraction(x)
    if name in POLE_AT_ZERO and x == 0:
        raise ValueError(f'{name} has a pole at 0, so no value there')
    if name == 'sqrt':
        return _exact_sqrt(x)
    if name == 'cbrt':
        return _exact_root(x, 3)
    if name in ('expm1', 'cot', 'csc', 'coth', 'csch', 'acot'):
        return 0 if x == 0 and name == 'expm1' else None
    if name in ('sec', 'sech'):
        return 1 if x == 0 else None
    if name == 'log1p':
        return 0 if x == 0 else -INF if x == -1 else None
    if name == 'acoth':
        return INF if x == 1 else -INF if x == -1 else None
    if name in ('sinh', 'tanh', 'asinh', 'sin', 'tan', 'asin', 'atan'):
        return 0 if x == 0 else None
    if name in ('exp', 'cos', 'cosh'):
        return 1 if x == 0 else None
    if name == 'atanh':
        return 0 if x == 0 else INF if x == 1 else -INF if x == -1 else None
    if name in EXP_BASES:
        if x.denominator != 1 or exact_power_bits(EXP_BASES[name], int(x)) > limit:
            return None
        return Fraction(EXP_BASES[name]) ** int(x)
    if name == 'log':
        if x == 0:
            return -INF if base is None or base > 1 else INF
        if base is None:
            return 0 if x == 1 else None
        return _exact_log(x, Fraction(base))
    if name == 'log2':
        return -INF if x == 0 else _exact_log(x, Fraction(2))
    if name == 'log10':
        return -INF if x == 0 else _exact_log(x, Fraction(10))
    if name == 'acos':
        return 0 if x == 1 else None
    if name == 'acosh':
        return 0 if x == 1 else None
    raise ValueError(f'unknown function {name!r}')


def _exact_sqrt(x: Fraction) -> Optional[Fraction]:
    n, d = x.numerator, x.denominator
    rn, rd = math.isqrt(n), math.isqrt(d)
    return Fraction(rn, rd) if rn * rn == n and rd * rd == d else None


def _iroot(n: int, k: int) -> int:
    """
    the floor of the k-th root of an int n >= 0 (newton's method from above). a long n starts from the root of its
    top bits: with m = n >> (k s) and r the floor root of m, (r + 1) 2**s is above the root of n ((r + 1)**k > m, so
    >= m + 1, so ((r + 1) 2**s)**k >= (m + 1) 2**(k s) > n), and about half the root's bits are right, so newton's
    steps from there double the right bits instead of removing a fraction of a bit each
    """
    if n < 2 or k == 1:
        return n
    bits = n.bit_length()
    if k >= bits:
        return 1
    if bits <= 4 * k + 128:
        x = 1 << -(-bits // k)
    else:
        s = max(1, (bits // k - 64) // 2)
        x = (_iroot(n >> (k * s), k) + 1) << s
    while True:
        y = ((k - 1) * x + n // x ** (k - 1)) // k
        if y >= x:
            return x
        x = y


_RESIDUE_PRIMES = tuple(p for p in range(3, 2000) if all(p % f for f in range(2, math.isqrt(p) + 1)))


def _not_a_power(n: int, k: int) -> bool:
    """
    True only where the int n >= 2 is certainly no k-th power; False says nothing. for a prime p and g = gcd(k, p - 1),
    a k-th power m**k not divisible by p has (m**k)**((p-1)/g) = (m**(p-1))**(k/g) = 1 mod p, so a residue n mod p
    other than 0 that does not is no k-th power. the first 24 primes below 2000 with g > 1 are tried: a far larger
    power than a `_iroot` is worth running on (a long n that is no power is the common case, and the root's cost is
    the size of n)
    """
    tried = 0
    for p in _RESIDUE_PRIMES:
        g = math.gcd(k, p - 1)
        if g > 1:
            r = n % p
            if r and pow(r, (p - 1) // g, p) != 1:
                return True
            tried += 1
            if tried == 24:
                break
    return False


def _exact_root(x: Fraction, k: int) -> Optional[Fraction]:
    """the rational k-th root of x (k >= 1, odd if x < 0), or None if there is none"""
    if x < 0:
        r = _exact_root(-x, k)
        return None if r is None else -r
    n, d = x.numerator, x.denominator
    if k > 1 and (n > 1 and _not_a_power(n, k) or d > 1 and _not_a_power(d, k)):
        return None
    rn, rd = _iroot(n, k), _iroot(d, k)
    return Fraction(rn, rd) if rn ** k == n and rd ** k == d else None


def _exact_rootn(x, n: int):
    """rootn(x, n) where rational: at ±inf its limit, at 0 for n < 0 the limit from above (+inf)"""
    if is_infinite(x):
        return 0 if n < 0 else x
    x = Fraction(x)
    if x == 0:
        return 0 if n > 0 else INF
    r = _exact_root(x, abs(n))
    return None if r is None else r if n > 0 else 1 / r


def _exact_log(x: Fraction, b: Fraction):
    """
    `log_b x` where it is rational (an int or a Fraction), None where it is not (b > 0, b != 1, x > 0).
    with x, b > 1 (an operand below 1 is inverted and the sign flipped), `log_b x` = e > 0 is rational
    iff `x ** q == b ** p` for e = p/q, which in lowest terms is `num(x) ** q == num(b) ** p` and
    `den(x) ** q == den(b) ** p`: so e is the rational log of the two numerators (`::_log_ratio`),
    and the two denominators must have the same one (or both be 1). so `log_4 2` = 1/2 and
    `log_8 1/4` = -2/3, which a search for an int k with b**k == x missed (M13e: ziv's loop then never
    settled, `MultiInterval(2).log(4)` hung)

    >>> _exact_log(Fraction(2), Fraction(4)), _exact_log(Fraction(1, 4), Fraction(8)), _exact_log(Fraction(3), Fraction(2))
    (Fraction(1, 2), Fraction(-2, 3), None)
    """
    if x == 1:
        return 0
    sign = 1
    if x < 1:
        x, sign = 1 / x, -sign
    if b < 1:
        b, sign = 1 / b, -sign
    e = _log_ratio(x.numerator, b.numerator)
    if e is None:
        return None
    if x.denominator != 1 or b.denominator != 1:
        if x.denominator == 1 or b.denominator == 1 or _log_ratio(x.denominator, b.denominator) != e:
            return None
    k = sign * e
    return k.numerator if k.denominator == 1 else k


def _log_ratio(a: int, b: int) -> Optional[Fraction]:
    """
    the rational e with `a ** q == b ** p` (e = p/q), for ints a, b >= 2, or None if there is none.
    euclid on the exponents: if a = u ** h and b = u ** g, the larger is the smaller times a power of
    the smaller (`::_divide_out`) times `u ** (h mod g)`, so `a = b ** t * a'` and `log_b a = t +
    log_b a'`, down to a' = 1; a step where the larger is not divisible by the smaller shows there is
    no such u. each step is a few big-int divisions and multiplications, O(log) steps in all (M13e's
    review: the per-prime root search it replaces took minutes on `3 ** 20000 + 1`)
    """
    # log_{b} a as a continued fraction: a = b ** t0 * a1, b = a1 ** t1 * a2, ... until some a_i is 1
    quotients = []
    while True:
        if a == b:
            quotients.append(1)
            break
        if a < b:
            a, b = b, a
            quotients.append(0)
        rest, t = _divide_out(a, b)
        if t == 0:
            return None
        quotients.append(t)
        if rest == 1:
            break
        a, b = b, rest
    # fold the continued fraction [q0; q1, q2, ...] back up (a 0 swaps: log_b a = 1 / log_a b)
    e = Fraction(quotients[-1])
    for q in reversed(quotients[:-1]):
        e = q + 1 / e
    return e


def _divide_out(a: int, b: int) -> Tuple[int, int]:
    """`(a', t)` with `a == b ** t * a'` and b not dividing a', for ints a >= 1, b >= 2 (t in binary)"""
    powers = [b]
    while powers[-1] ** 2 <= a:
        powers.append(powers[-1] ** 2)
    t = 0
    for i in reversed(range(len(powers))):  # b ** t | a with t < 2 ** len(powers), so each bit once
        q, r = divmod(a, powers[i])
        if r == 0:
            a, t = q, t + (1 << i)
    return a, t


def _log_at_infinity(x, base):
    if base is not None and base < 1:
        return -x
    return x


_AT_INFINITY = {
    'sqrt': lambda x, base: x,
    'exp': lambda x, base: x if x > 0 else 0,
    'exp2': lambda x, base: x if x > 0 else 0,
    'exp10': lambda x, base: x if x > 0 else 0,
    'log': _log_at_infinity,
    'log2': lambda x, base: x,
    'log10': lambda x, base: x,
    'sinh': lambda x, base: x,
    'cosh': lambda x, base: INF,
    'tanh': lambda x, base: 1 if x > 0 else -1,
    'asinh': lambda x, base: x,
    'acosh': lambda x, base: x,
    'atan': lambda x, base: None,  # ±pi/2
    'expm1': lambda x, base: x if x > 0 else -1,
    'log1p': lambda x, base: x,
    'cbrt': lambda x, base: x,
    'acot': lambda x, base: 0 if x > 0 else None,  # pi at -inf
    'coth': lambda x, base: 1 if x > 0 else -1,
    'csch': lambda x, base: 0,
    'sech': lambda x, base: 0,
    'acoth': lambda x, base: 0,
}


# ROUNDING

def rounded(name: str, x, direction: int, base=None) -> float:
    """
    f(x) rounded to a double (DOWN, NEAREST or UP) for an exact x inside the domain

    >>> rounded('exp', 1, DOWN), rounded('exp', 1, UP)
    (2.718281828459045, 2.7182818284590455)
    >>> rounded('atan', INF, NEAREST) == math.pi / 2
    True
    """
    # the float-corner limit: a caller that wanted a longer exp2/exp10 exactly asked `exact` first, and
    # past this the double is the same from the ziv route or the range shortcuts, at no build cost
    value = exact(name, x, base, EXACT_POWER_LIMIT)
    if value is not None:
        return value if is_infinite(value) else round_rational(value, direction)
    if is_infinite(x):  # atan(±inf) = ±pi/2, acot(-inf) = pi
        if name == 'acot':
            return _ziv(lambda p: _fractions(_pi(p), p), direction)
        sign = 1 if x > 0 else -1
        return sign * _ziv(lambda p: _fractions(_shift(_pi(p), -1), p), direction * sign)
    x = Fraction(x)
    outside = _beyond(name, x, base)
    if outside is not None:
        return _round_outside(outside, direction)
    fast = backend.fast  # read at each call: the backend only picks the double (multiinterval._gmpy2)
    if fast is not None and (answer := fast.rounded(name, x, direction, base)) is not None:
        return answer
    return _ziv(lambda p: _enclose(name, x, p, base), direction)


class _Work:
    """
    the metered work of ziv's iterations (D-108), in integers: `begin(q)` opens an iteration, `_log_rational` and
    `_exp_fix` add the series terms they sum to `terms` and say in `ln2` that they used ln 2 (charged by formula, never
    by real work: `_ln2` is cached, so real work would depend on what the process ran before)
    """
    __slots__ = ('spent', 'q', 'terms', 'ln2')

    def __init__(self):
        self.spent = self.q = self.terms = 0
        self.ln2 = False

    def begin(self, q: int) -> None:
        self.q, self.terms, self.ln2 = q, 0, False

    @staticmethod
    def cost(q: int, terms: int, ln2: bool) -> int:
        return (terms + 12) * q * math.isqrt(q) + (q * q // 4 if ln2 else 0)

    def can_double(self) -> bool:
        """charge the iteration just run; then is the next one (twice q, twice the terms) within the budget?"""
        self.spent += self.cost(self.q, self.terms, self.ln2)
        return self.spent + self.cost(2 * self.q, 2 * self.terms, self.ln2) <= _POWER_BUDGET


def _ziv(enclose, direction: int, cap=None, last=None, work=None, start=_START_PRECISION) -> Optional[float]:
    """
    the double the enclosures round to; with a `cap`, None once p passes it (the caller has another way). `last`,
    a list, is left holding the last enclosure `(lo, hi)` that did not settle. `work`, a `_Work` that `enclose` meters
    into, makes it None as well once the next iteration would take the metered work past `_POWER_BUDGET`
    """
    p = start
    while p <= _MAX_PRECISION:
        if cap is not None and p > cap:
            return None
        try:
            lo, hi = enclose(p)
        except _Retry:
            p *= 2
            continue
        a, b = round_rational(lo, direction), round_rational(hi, direction)
        if a == b:
            return a
        if last is not None:
            last[:] = [(lo, hi)]
        if work is not None and not work.can_double():
            return None
        p *= 2
    raise ArithmeticError('the enclosure never narrowed to one double: an exact case was missed')


def _beyond(name: str, x: Fraction, base):
    """
    where the value is known to round like a value just past a double, without computing it: past the
    float range (`'overflow'` / `'-overflow'`), just above 0 or just below ±1. None elsewhere. an exact x != 0
    that sits so close to 0 (or to 1, for the logs) that the value does too is answered here as well, at once
    (`cos(2**-200000)` took 36 s to settle on 1: the series is exact in the first bits, but ziv's enclosure was not
    tight enough to tell a 1 - 2**-400000 from 1 before p passed the distance). every threshold is an exact
    comparison of an int shifted, never a float
    """
    far = _beyond_far(name, x, base)
    return far if far is not None else _beyond_near(name, x, base)


def _within(x: Fraction, e: int) -> bool:
    """|x| <= 2**-e, exactly"""
    return abs(x.numerator) << e <= x.denominator


# a value tiny at a tiny x: |f(x)| < 2 |x| and the sign of x (for |x| < 1/2: sin, tanh, atan, asinh, log1p at x > 0 are
# below |x|; tan, sinh, asin, atanh, expm1, and log1p at x < 0 are below 2 |x|), so under 2**-1076 when |x| <= 2**-1077,
# and a value under half the least subnormal (2**-1075) rounds to 0 (nearest and the direction toward it) or to the
# subnormal (away)
_TINY_VALUE = ('sin', 'tan', 'sinh', 'tanh', 'asin', 'atan', 'asinh', 'atanh', 'expm1', 'log1p')


def _beyond_near(name: str, x: Fraction, base):
    """the tiny rows of `_beyond`: x tiny, or (the logs, acos, acosh) the argument tiny's distance from 1"""
    if x == 0:  # `exact` has the answer (and a caller that lost it must reach the guard, not a row)
        return None
    if name in _TINY_VALUE:
        if _within(x, 1077):
            return 'above 0' if x > 0 else 'below 0'
    elif name in POLE_AT_ZERO:
        # |f(x)| >= 1/|x| - |x| > 2**1024 for 0 < |x| <= 2**-1025 (csc = 1/sin > 1/x, cot >= 1/x - x/2, csch, coth likewise)
        if _within(x, 1025):
            return 'overflow' if x > 0 else '-overflow'
    elif name in ('cosh', 'sec'):
        if _within(x, 60):  # 1 < f(x) < 1 + x**2 (cosh), 1 + 2 x**2 (sec), far below 1 + 2**-53
            return 'above 1'
    elif name in ('cos', 'sech'):
        if _within(x, 60):  # 1 - x**2/2 < f(x) < 1 and x**2 < 2**-120, under half the gap below 1 (2**-54)
            return 'below 1'
    elif name in ('exp', 'exp2', 'exp10'):
        if _within(x, 60):  # exp(c x) within 2.31 |x| of 1 for c = 1, ln 2, ln 10: 2**-57.8 above, 2**-57.8 below
            return 'above 1' if x > 0 else 'below 1'
    elif name in ('log', 'log2', 'log10'):
        n, d = x.numerator, x.denominator
        if n != d and abs(n - d) << 1080 <= d:
            # |ln x| < 2 |x - 1|: under 2**-1079, and log2, log10 divide by ln 2, ln 10 (more than 0.69)
            if base is not None:
                # log to a base b divides by ln b: the lower end of its bracket bounds it, as an exact rational compare
                ln_b = min(abs(end) for end in _ln_bracket(Fraction(base)))
                if 2 * abs(x - 1) * 2 ** 1076 > ln_b:
                    return None
                negative = (x < 1) != (base < 1)
            else:
                negative = x < 1
            return 'below 0' if negative else 'above 0'
    elif name == 'acos':
        # acos x = 2 asin(sqrt((1 - x) / 2)) <= pi sqrt((1 - x) / 2) < 2**-1078
        if x < 1 and (x.denominator - x.numerator) << 2160 <= x.denominator:
            return 'above 0'
    elif name == 'acosh':
        # acosh(1 + e) = ln(1 + e + sqrt(2 e + e**2)) < e + sqrt(3 e) < 2**-1078
        if x > 1 and (x.numerator - x.denominator) << 2160 <= x.denominator:
            return 'above 0'
    return None


def _beyond_far(name: str, x: Fraction, base):
    if name == 'exp':
        return 'overflow' if x >= 710 else 'above 0' if x <= -746 else None
    if name == 'exp2':
        return 'overflow' if x >= 1024 else 'above 0' if x <= -1076 else None
    if name == 'exp10':
        return 'overflow' if x >= 309 else 'above 0' if x <= -324 else None
    if name in ('sinh', 'cosh') and abs(x) >= 711:
        return 'overflow' if x > 0 or name == 'cosh' else '-overflow'
    if name == 'tanh' and abs(x) >= 20:
        # 1 - tanh x = 2 / (exp(2x) + 1) < 2**-54 there, so it rounds like a value just below 1
        return 'below 1' if x > 0 else 'above -1'
    if name == 'expm1':
        # exp(x) < 2**-57 below -40, so exp(x) - 1 rounds like a value just above -1
        return 'overflow' if x >= 710 else 'above -1' if x <= -40 else None
    if name == 'coth' and abs(x) >= 20:
        # coth x - 1 = 2 / (exp(2x) - 1) < 2**-56 there
        return 'above 1' if x > 0 else 'below -1'
    if name in ('csch', 'sech') and abs(x) >= 747:
        # |f(x)| < 2 exp(-|x|) < 2**-1076, under half the least subnormal
        return 'below 0' if name == 'csch' and x < 0 else 'above 0'
    return None


def _round_outside(where: str, direction: int) -> float:
    below_one = math.nextafter(1.0, 0.0)
    return {
        'overflow': {DOWN: MAX, NEAREST: INF, UP: INF},
        '-overflow': {DOWN: -INF, NEAREST: -INF, UP: -MAX},
        'above 0': {DOWN: 0.0, NEAREST: 0.0, UP: math.ulp(0.0)},
        'below 0': {DOWN: -math.ulp(0.0), NEAREST: 0.0, UP: 0.0},
        'below 1': {DOWN: below_one, NEAREST: 1.0, UP: 1.0},
        'above 1': {DOWN: 1.0, NEAREST: 1.0, UP: math.nextafter(1.0, 2.0)},
        'above -1': {DOWN: -1.0, NEAREST: -1.0, UP: -below_one},
        'below -1': {DOWN: -math.nextafter(1.0, 2.0), NEAREST: -1.0, UP: -1.0},
    }[where][direction]


# POWERS, FOR 1788'S POW AND FOR POWN

# exp2 and exp10 are powers of these bases, under the same limits as pown and pow
EXP_BASES = {'exp2': 2, 'exp10': 10}


def exact_power_bits(x, n: int) -> int:
    """
    the length the exact powers are measured by, for a rational x and an int n: `|n|` times the longer
    of x's numerator and denominator in bits, a bound on the bits of `x ** n` in lowest terms (within a
    factor of 2); 0 for x = 0, 1 or -1, whose powers are short whatever n is. a power is built exactly
    while this is at most the limit, `EXACT_RESULT_LIMIT` for exact operands and `EXACT_POWER_LIMIT` for
    a float's, and past it the value is neither a double nor a midpoint of two (`ops._NotADouble`)

    >>> exact_power_bits(3, 1000), exact_power_bits(Fraction(-1, 2), -7), exact_power_bits(-1, 10 ** 30)
    (2000, 14, 0)
    """
    x = Fraction(x)
    if x in (0, 1, -1):
        return 0
    return abs(n) * max(x.numerator.bit_length(), x.denominator.bit_length())


def exact_pow(x, y, limit: int = EXACT_POWER_LIMIT, too_long=None):
    """
    `x ** y` where it is rational, None where it is not (then `rounded_pow` is needed), for exact
    finite x > 0, or x = 0 with y > 0. with y = a/b in lowest terms it is rational iff x is a b-th
    power. a value longer than `limit` bits (`exact_power_bits` of the root and a) is not built: the
    result is `too_long` (None by default, and `rounded_pow` rounds it). ziv's loop still ends for it,
    since a value that long in lowest terms is neither a double nor the midpoint of two

    >>> exact_pow(Fraction(9, 4), Fraction(3, 2)), exact_pow(8, Fraction(-2, 3)), exact_pow(2, Fraction(1, 2))
    (Fraction(27, 8), Fraction(1, 4), None)
    >>> exact_pow(3, 70000), exact_pow(3, 70000, EXACT_RESULT_LIMIT).numerator.bit_length()
    (None, 110948)
    """
    x, y = Fraction(x), Fraction(y)
    if x == 0:
        return Fraction(0)
    if y == 0 or x == 1:
        return Fraction(1)
    root = x if y.denominator == 1 else _exact_root(x, y.denominator)
    if root is None:
        return None
    a = y.numerator
    if exact_power_bits(root, a) > limit:
        return too_long
    return root ** a


def rounded_pow(x, y, direction: int, name: str = 'pow') -> float:
    """
    `x ** y` rounded to a double, for the operands of `exact_pow`: exp(y ln x) enclosed, or known to
    round like a value past the float range. `name` is the operation the caller used, for the give-up warning

    >>> rounded_pow(2, Fraction(1, 2), DOWN), rounded_pow(2, Fraction(1, 2), UP)
    (1.414213562373095, 1.4142135623730951)
    """
    value = exact_pow(x, y)
    if value is not None:
        return round_rational(value, direction)
    x, y = Fraction(x), Fraction(y)
    lo, hi = sorted(y * b for b in _ln_bracket(x))
    # ln(x ** y) is known within a factor of 3.1, so an undecided one is under 2500 and exp's argument
    # stays small; e**800 > 2**1154 is past the float range, and e**-800 under half a subnormal
    if lo > 800:
        return _round_outside('overflow', direction)
    if hi < -800:
        return _round_outside('above 0', direction)
    fast = backend.fast
    if fast is not None and (answer := fast.rounded_pow(x, y, direction)) is not None:
        return answer
    extra = max(0, abs(y.numerator).bit_length() - y.denominator.bit_length()) + 16

    work = _Work()

    def enclose(p):
        q = p + extra
        work.begin(q)
        return _exp_fix(_mul(_log_rational(x, q, work), _fix(y, q), q), q, work)
    answer = _ziv(enclose, direction, _ZIV_EXACT_CAP)
    if answer is not None:
        return answer
    # ziv stalled: the power is within 2**-_ZIV_EXACT_CAP of a breakpoint, or exact and long (IV-5)
    value = exact_pow(x, y, _AFFORDABLE_POWER, None)
    if value is not None:
        return round_rational(value, direction)
    last = []
    answer = _ziv(enclose, direction, None, last, work, 2 * _ZIV_EXACT_CAP)  # on from where the first stopped
    if answer is not None:
        return answer
    # still unsettled at the budget (RISK-2, D-105, D-108): the last enclosure, far narrower than a double, rounds to two
    # neighbouring doubles
    lo, hi = last[0]
    if direction == NEAREST:
        # it straddles a midpoint: either neighbour is within half an ulp and a hair, and the even one is what the
        # midpoint rounds to: symmetric, whichever side the enclosure leans
        a, b = round_rational(lo, NEAREST), round_rational(hi, NEAREST)
        warn(PrecisionLimitWarning, f'{name}: the power of exact operands is too close to a midpoint between two doubles '
             'to tell which is nearer within the work budget (an exact power too long to build, or an irrational one); '
             'the double given is one of the two nearest, within one ulp of the value and may not be the nearest. to '
             'fail instead: warnings.simplefilter("error", PrecisionLimitWarning); for the tight answer on smaller '
             'dyadic operands: MULTIINTERVAL_BACKEND=gmpy2')
        picked = a if _even_mantissa(a) else b
        # the overflow midpoint (between the largest double and 2**1024) rounds to inf, but the value is finite
        return math.copysign(MAX, picked) if math.isinf(picked) else picked
    # the outward one is a valid bound, and the tight one is its neighbour
    outward = round_rational(lo if direction == DOWN else hi, direction)
    tight = round_rational(hi if direction == DOWN else lo, direction)
    assert math.nextafter(outward, tight) == tight, (outward, tight)
    warn(PrecisionLimitWarning, f'{name}: the power of exact operands is too close to a rounding boundary to settle '
         'within the work budget (an exact power too long to build, or an irrational one); the bound given is the '
         'neighbouring double, at most one ulp wider than the tightest. to fail instead: warnings.simplefilter("error", PrecisionLimitWarning); for the tight '
         'answer on smaller dyadic operands: MULTIINTERVAL_BACKEND=gmpy2')
    return outward


def _even_mantissa(d: float) -> bool:
    return not int.from_bytes(struct.pack('>d', d), 'big') & 1


def _ln_bracket(x: Fraction) -> Tuple[Fraction, Fraction]:
    """two rationals of one sign holding ln x (x > 0, x != 1), within a factor of 3.1 of each other"""
    n, d = x.numerator, x.denominator
    if 2 * n >= d and n <= 2 * d:
        # ln x = 2 atanh(t), t = a / b for a = n - d, b = n + d, |t| <= 1/3, and atanh(t) lies between t and
        # t / (1 - t**2) <= 9t/8. only the top 64 bits of |a| and b are read (the exact t is a Fraction of
        # size-bit ints: a gcd that took 19 s at 2 - 2**-2000000): |a| is in [A 2**sa, (A + 1) 2**sa), b in
        # [B 2**sb, (B + 1) 2**sb), and with nothing cut off (s = 0) it is A, B exactly. each end is then
        # within 1 + 2**-63 of t, so hi / lo < 9/8 (1 + 2**-63)**2 < 1.13
        a, b = n - d, n + d
        sa, sb = max(0, abs(a).bit_length() - 64), max(0, b.bit_length() - 64)
        top_a, top_b = abs(a) >> sa, b >> sb
        s = sa - sb

        def scaled(num: int, den: int) -> Fraction:
            return Fraction(num << max(s, 0), den << max(-s, 0))
        low = 2 * scaled(top_a, top_b + (sb > 0))
        high = Fraction(9, 4) * scaled(top_a + (sa > 0), top_b)
        return (low, high) if a > 0 else (-high, -low)
    # x lies in (2**(e-1), 2**(e+1)), and ln 2 in (0.69, 0.7)
    e = x.numerator.bit_length() - x.denominator.bit_length()
    low, high = Fraction(69, 100), Fraction(7, 10)
    if x > 2:
        return max((e - 1) * low, low), (e + 1) * high
    return (e - 1) * high, min((e + 1) * low, -low)


# ANGLES, FOR ATAN2

def rounded_angle(q, m: int, direction: int) -> float:
    """
    `atan(q) + m * pi/2` rounded to a double, for an exact q and an int m: every value of atan2 is one
    (`atan2(y, x)` = atan(y/x) + {0, pi, -pi} by quadrant, and ±pi/2 on the axis). it is rational only
    at q = 0, m = 0, so ziv's loop ends everywhere else

    >>> rounded_angle(0, 2, DOWN), rounded_angle(-1, 0, NEAREST)
    (3.141592653589793, -0.7853981633974483)
    """
    q = Fraction(q)
    if q == 0 and m == 0:
        return 0.0
    if m == 0:  # atan2's value there is atan q: `rounded` has the tiny rows, and gmpy2's atan of any rational
        return rounded('atan', q, direction)
    fast = backend.fast
    if fast is not None and (answer := fast.rounded_angle(q, m, direction)) is not None:
        return answer

    def enclose(p):
        lo, hi = _fractions(_add(_atan_rational(q, p), _scale(_shift(_pi(p), -1), m)), p)
        return lo, hi
    return _ziv(enclose, direction)


# PI, FOR THE PERIODIC FUNCTIONS

def floor_over_pi(x, offset: Fraction) -> Tuple[int, bool]:
    """
    `(floor(x / pi - offset), exact)` for an exact finite x, where `exact` says `x / pi - offset` is
    that integer itself. it is irrational unless x == 0, so the loop ends
    """
    x = Fraction(x)
    if x == 0:
        v = -offset
        return math.floor(v), v.denominator == 1
    p = _START_PRECISION + max(0, abs(x.numerator).bit_length() - x.denominator.bit_length())
    n, d = x.numerator, x.denominator
    offset = Fraction(offset)
    on, od = offset.numerator, offset.denominator
    while True:
        lo, hi = _pi(p)
        # floor(x / pi - on/od) with pi at `den` / 2**p, by one integer floor each: ((n od 2**p) - (on d den)) // (d den od).
        # floors rise with the value and x / pi is monotone in pi, so the two ends' floors are equal exactly when
        # the interval's are (no Fraction division, whose gcd of size-bit ints was most of the time)
        a = ((n * od << p) - on * d * hi) // (d * hi * od)
        b = ((n * od << p) - on * d * lo) // (d * lo * od)
        if a == b:
            return a, False
        p *= 2


def rounded_inverse_trig(name: str, v, sign: int, k: int, direction: int) -> float:
    """
    `k pi + sign * f(v)` rounded to a double (DOWN, NEAREST or UP), f one of asin, acos, atan at an exact
    v in its domain (atan also at ±inf, where it is ±pi/2), sign ±1 and k an int: the ends of the
    periodic reverse ops' branches (`sin_rev`'s k-th is `k pi + (-1)**k asin`). `acos(-1)` is pi, taken
    into k; then the value is rational only where k = 0 and f(v) = 0, so ziv's loop ends everywhere
    else: `k pi + r` for a rational r != 0 would make v the transcendental sin, cos or tan of a
    rational, and asin(±1), atan(±inf) are odd multiples of pi/2. the working precision grows with k's
    bits, since the value's size does

    >>> rounded_inverse_trig('asin', 1, 1, 0, UP) == math.nextafter(math.pi / 2, INF)
    True
    >>> rounded_inverse_trig('atan', INF, 1, -1, NEAREST) == -math.pi / 2
    True
    >>> rounded_inverse_trig('acos', 1, -1, 10 ** 20, DOWN)  # 1e20 pi, below it
    3.141592653589793e+20
    """
    if name == 'acos' and v == -1:  # pi: missed, the value (k + sign) pi = 0 would never settle
        v, k = 1, k + sign
    if abs(k) >> 1026:
        # |k pi + sign f(v)| >= (|k| - 1) pi > 2**1025 (|f(v)| <= pi): past the float range, the sign of k
        return _round_outside('overflow' if k > 0 else '-overflow', direction)
    value = None if is_infinite(v) else exact(name, v)
    if value is not None and k == 0:
        return round_rational(sign * value, direction)
    if k == 0 and not is_infinite(v):
        # the value is sign * f(v), and rounding a negation swaps DOWN and UP: `rounded` has the tiny and near-1 cases and gmpy2
        return sign * rounded(name, v, direction * sign) + 0.0
    fast = backend.fast
    if fast is not None and (answer := fast.rounded_inverse_trig(name, v, sign, k, direction)) is not None:
        return answer
    extra = abs(k).bit_length() + 4

    def enclose(p):
        q = p + extra
        if value is not None:
            lo = hi = Fraction(sign * value)
        elif is_infinite(v):  # atan(±inf) = ±pi/2
            lo, hi = _fractions(_shift(_pi(q), -1), q)
            if sign * v < 0:
                lo, hi = -hi, -lo
        else:
            lo, hi = _inverse_enclosure(name, Fraction(v), q)
            if sign < 0:
                lo, hi = -hi, -lo
        k_lo, k_hi = _fractions(_scale(_pi(q), k), q)
        return lo + k_lo, hi + k_hi
    return _ziv(enclose, direction)


def _inverse_enclosure(name: str, v: Fraction, q: int) -> Tuple[Fraction, Fraction]:
    """
    f(v) to at least precision q, computed at the next multiple of 64 bits and kept: the periodic
    reverse ops round `k pi + f(v)` at one v for thousands of k, whose sizes move q (trig-rev-far). a
    tighter enclosure rounds to the same double, the correctly rounded one
    """
    return _inverse_enclosure_at(name, v, (q + 63) // 64 * 64)


@lru_cache(maxsize=64)
def _inverse_enclosure_at(name: str, v: Fraction, p: int) -> Tuple[Fraction, Fraction]:
    return _enclose(name, v, p)


def compare(name: str, x, y) -> int:
    """the sign of f(x) - f(y) for exact x, y where the two values are known to differ"""
    p = _START_PRECISION
    while p <= _MAX_PRECISION:
        try:
            a, b = _point_enclosure(name, x, p), _point_enclosure(name, y, p)
        except _Retry:
            p *= 2
            continue
        if a[1] < b[0]:
            return -1
        if b[1] < a[0]:
            return 1
        p *= 2
    raise ArithmeticError('the two values never separated: they are equal')


def _point_enclosure(name: str, x, p: int) -> Tuple[Fraction, Fraction]:
    value = exact(name, x)
    if value is not None:
        return Fraction(value), Fraction(value)
    return _enclose(name, Fraction(x), p)
