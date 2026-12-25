"""
ieee 1788's interval literals (1788-2015 §9.7), and the bare constructors `text_to_interval` and
`nums_to_interval` (1788's `b-textToInterval`, `b-numsToInterval`; M13g, D16)

this is 1788's text syntax, not the package's own: `MultiInterval.parse` (`multiinterval.fmt`) reads
`(1, 2]` and `{ [1, 2) , [3] }`, which 1788 cannot say. a 1788 literal is one of

    [l, u]  [x]  [l,]  [,u]  [,]  [ ]  [empty]  [entire]      the inf-sup forms
    m?r  m?  m??  with a direction u or d and an exponent e    the uncertain form, `3.56?1e2`
    any of these followed by a decoration `_com` `_dac` `_def` `_trv`

a number is a decimal (`1.`, `.5`, `1.e-3`), a hexadecimal with a binary exponent (`-0x1.3p-1`), a
rational `p/q` of decimal integers, or `inf`/`infinity`, each with an optional sign. letters are
read in any case (`[1,1E3]_COM`), and white space is allowed inside the brackets only, around a
number or a word, never inside one and never outside the literal (`" [1, 2]"` is invalid).

every value is exact: a decimal is the rational it spells, so `[0.1]` is the point `1/10`, not a
double (1788's inf-sup binary64 type would give the two doubles around it), but for a power too long
to build: an end whose magnitude `10**k` (`10**k <= |end| < 10**(k + 1)`, the mantissa's zeros and point
counted, not only the written exponent) is past `elementary.EXACT_RESULT_LIMIT` bits (`|k| > 1048576`; for a
hex end `2**k`, `|k| > 2097152`) is not built. that end becomes its tightest float enclosure, open (what
`MultiInterval(10) ** e` gives: `[1e2000000]` is `(MAX, inf)`, `[1e-2000000]` is `(0, MIN)`), with a
`PowerLimitWarning` (ignored by default). a zero mantissa is exactly `0` whatever the exponent, the order
of two ends is still decided exactly (or refused, below), and a `_com` that the enclosure made unbounded is
`_dac`. an empty side of `[l,]`
is an infinity. the uncertain form `m?r` is `m` plus or minus `r` units in the last decimal place of
`m` (`r` omitted: half a unit; `??`: an infinite radius), only upward with `u` and only downward
with `d`, all times ten to the exponent: `3.56?1` is `[3.55, 3.57]`, `-10?u` is `[-10, -9.5]`.

invalid input raises `UndefinedOperationError` (a `ValueError`), as 1788's `UndefinedOperation`
but stopping (owner, 2026-09-26): a malformed string, a bound in the wrong order (`[2, 1]`, decided
exactly, so `[1.0000000000000002, 1.0000000000000001]` is invalid even though both are near the same
double), `[+inf]`, `[inf, inf]`, a decoration that does not fit the value (`[1,]_com`, `[ ]_def`),
`_ill`, and NaI (`[nai]`): the package has no NaI (D16); a decimal mantissa, `p`, `q` or the uncertain form's radius of more than 4300
digits (python's limit on turning a decimal string into an int; a hex mantissa has no limit, and an
exponent of any length, leading zeros and all, is read); and a decimal end and a hex end, one of them not built,
too close to order: they are ordered by their logs, and when those do not part (within about 8000 bits, a fixed
count of work, not a time) by integers, which takes `5 ** |e|` and is done up to `EXACT_RESULT_LIMIT` bits plus the
hex mantissa's length (equal ends are a point); only past that is the pair refused. a non-str argument is a `TypeError`.

>>> text_to_interval('[1, 2]')
MultiInterval.parse('[1, 2]')
>>> text_to_interval('[1, +infinity]'), text_to_interval('[,]')
(MultiInterval.parse('[1, inf)'), MultiInterval.parse('(-inf, inf)'))
>>> text_to_interval('3.56?1'), text_to_interval('[ empty ]')
(MultiInterval.parse('[71/20, 357/100]'), MultiInterval.parse('{}'))
>>> parse_literal('[-0x1.3p-1, 2/3]_def')
Literal(lo=Fraction(-19, 32), hi=Fraction(2, 3), decoration='def')
>>> nums_to_interval(-1, float('inf'))
MultiInterval.parse('[-1, inf)')
>>> text_to_interval('[2, 1]')
Traceback (most recent call last):
    ...
multiinterval.errors.UndefinedOperationError: invalid 1788 interval literal '[2, 1]': the lower bound exceeds the upper
"""
import contextlib
import math
import re
import sys
from fractions import Fraction
from typing import Any
from typing import NamedTuple
from typing import Optional

from multiinterval import elementary
from multiinterval.applicator import warn
from multiinterval.cuts import Value
from multiinterval.cuts import normalize_value
from multiinterval.cuts import shown
from multiinterval.errors import PowerLimitWarning
from multiinterval.errors import UndefinedOperationError
from multiinterval.multi_interval import MultiInterval

INF = math.inf
# 1788's decorations, best first; `ill` belongs to NaI, which the package does not have (D16)
DECORATIONS = ('com', 'dac', 'def', 'trv')

# M13g review: every run of digits or white space splits one way only (`[0-9]+(?:\.[0-9]*)?`, not
# `[0-9]+\.?[0-9]*`; `\s*+`), so invalid text is refused in linear time, not cubic
_DECIMAL = r'(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[-+]?[0-9]+)?'
_HEX = r'0x(?:[0-9a-f]+(?:\.[0-9a-f]*)?|\.[0-9a-f]+)p[-+]?[0-9]+'
_RATIONAL = r'[0-9]+/[0-9]+'
_NUMBER = rf'[-+]?(?:{_HEX}|{_RATIONAL}|{_DECIMAL}|inf(?:inity)?)'
_FLAGS = re.IGNORECASE | re.ASCII
_LITERAL = re.compile(
    rf'(?:\[\s*+(?:(?P<word>empty|entire|nai)|(?P<lo>{_NUMBER})?\s*+(?:(?P<comma>,)\s*+(?P<hi>{_NUMBER})?)?)\s*+\]'
    rf'|(?P<sign>[-+]?)(?P<m>[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\?(?P<radius>[0-9]+|\?)?(?P<direction>[ud])?'
    rf'(?:e(?P<exponent>[-+]?[0-9]+))?)'
    rf'(?:_(?P<decoration>[a-z]+))?', _FLAGS)
_HEX_PARTS = re.compile(r'([-+]?)0x([0-9a-f]*)\.?([0-9a-f]*)p([-+]?[0-9]+)', _FLAGS)
_DECIMAL_PARTS = re.compile(r'([-+]?)([0-9]*)\.?([0-9]*)(?:e([-+]?[0-9]+))?', _FLAGS)


class Literal(NamedTuple):
    """a parsed 1788 literal: exact ends (`None` for the empty set) and its decoration, if it has one. an end
    too long to build is a float enclosure of the open kind, an instance of the private `_OpenEnd`"""
    lo: Optional[Value]
    hi: Optional[Value]
    decoration: Optional[str] = None

    @property
    def empty(self) -> bool:
        return self.lo is None


def _invalid(text: str, why: str) -> UndefinedOperationError:
    return UndefinedOperationError(f'invalid 1788 interval literal {text!r}: {why}')


def _decimal(sign: str, whole: str, fraction: str, exponent: Optional[str]) -> Fraction:
    value = Fraction(int(whole + fraction or '0'), 10 ** len(fraction)) * Fraction(10) ** int(exponent or 0)
    return -value if sign == '-' else value


class _OpenEnd(float):
    """a float end that is open: the enclosure a literal too long to build was replaced by (`_bare` reads it)"""
    __slots__ = ()


class _End:
    """
    one end of a literal. a decimal or hex end is `sign * mant * base ** e`, `mant` a positive rational, and `k` the
    exponent of its real magnitude, `base ** k <= mant * base ** e < base ** (k + 1)`: the mantissa's leading and
    trailing zeros and its fraction point are in `k`, not only the written exponent. `value` is the exact value, or
    None for a `far` end, one too long to build (`base ** |k|` past `EXACT_RESULT_LIMIT` bits), which is beyond the
    doubles: above them if `k > 0`, below the least one if not. a `p/q` end has no base; zero and +-inf no mantissa
    """
    __slots__ = ('value', 'sign', 'base', 'mant', 'e', 'k')

    def __init__(self, value: Any, sign: int = 0, base: Optional[int] = None, mant: Optional[Fraction] = None,
                 e: int = 0, k: int = 0) -> None:
        self.value, self.sign, self.base, self.e, self.k = value, sign, base, e, k
        self.mant: Any = mant  # a Fraction wherever `base` is not None

    @property
    def far(self) -> bool:
        return self.value is None

    @property
    def infinite(self) -> bool:
        return self.value is not None and _is_infinite(self.value)

    def enclosure(self, lower: bool) -> Any:
        """the end as `Literal` holds it: the value, or for a far end the float on the open side of its enclosure"""
        if not self.far:
            return self.value
        huge = self.k > 0
        if self.sign > 0:
            return _OpenEnd(sys.float_info.max if lower else INF) if huge else _OpenEnd(0.0 if lower else _MIN)
        return _OpenEnd(-INF if lower else -sys.float_info.max) if huge else _OpenEnd(-_MIN if lower else 0.0)


_MIN = math.ulp(0.0)  # the least positive double
_DIGIT_CHUNK = 1000
# the metered work (`elementary._Work.cost`, an integer count, never a clock) that ordering two far ends of different
# bases may take before it gives up: about 1 s here (agent call, IV-46 fix round, 2026-12-08)
_ORDER_BUDGET = 1 << 32


def _exact_end(value: Any) -> _End:
    """an end that is built at once: +-inf, or the exact value of a `p/q`"""
    sign = (value > 0) - (value < 0)
    if sign == 0 or _is_infinite(value):
        return _End(value, sign)
    return _End(value, sign, None, abs(Fraction(value)))


def _big_int(digits: str) -> int:
    """int() of a string of decimal digits of any length, without python's 4300-digit limit"""
    if len(digits) <= _DIGIT_CHUNK:
        return int(digits or '0')
    half = len(digits) // 2
    return _big_int(digits[:half]) * 10 ** (len(digits) - half) + _big_int(digits[half:])


def _exponent(text: Optional[str]) -> int:
    """a written exponent's value, of any length and with any leading zeros (`e000...05` is 5)"""
    if text is None:
        return 0
    n = _big_int(text.lstrip('+-').lstrip('0'))
    return -n if text.startswith('-') else n


def _at_least(x: Fraction, base: int, j: int) -> bool:
    """x >= base ** j, exactly"""
    if j >= 0:
        return x.numerator >= x.denominator * base ** j
    return x.numerator * base ** -j >= x.denominator


def _floor_log(base: int, x: Fraction) -> int:
    """the k with `base ** k <= x < base ** (k + 1)`, for a rational x > 0, exactly"""
    bits = x.numerator.bit_length() - x.denominator.bit_length()  # log2 x is in (bits - 1, bits + 1)
    k = bits if base == 2 else bits * 30103 // 100000  # log10(2) = 0.30103: off by at most a few
    while not _at_least(x, base, k):
        k -= 1
    while _at_least(x, base, k + 1):
        k += 1
    return k


def _scaled(mant: Fraction, exponent: Optional[str], base: int, shift: int = 0) -> _End:
    """the end `mant * base ** (exponent + shift)`: exact, or far when its magnitude `base ** |k|` is too long to
    build; zero is zero whatever the exponent"""
    if mant == 0:
        return _End(0)
    sign = 1 if mant > 0 else -1
    mant = abs(Fraction(mant))
    e = _exponent(exponent) + shift
    k = e + _floor_log(base, mant)
    if elementary.exact_power_bits(base, abs(k)) > elementary.EXACT_RESULT_LIMIT:
        return _End(None, sign, base, mant, e, k)
    # built: |e| is within |k| plus the mantissa's length, so the work is bounded by the input
    return _End(normalize_value(sign * mant * Fraction(base) ** e), sign, base, mant, e, k)


def _number_end(text: str) -> _End:
    """`number`, but an end whose magnitude is too long to build is not built"""
    lowered = text.lower()
    if lowered.lstrip('+-') in ('inf', 'infinity') or '/' in text:
        return _exact_end(number(text))
    m = _HEX_PARTS.fullmatch(text)
    if m is not None:
        sign, whole, fraction, exponent = m.groups()
        digits, base, unit = whole + fraction, 2, 4  # int(digits, 16) has no digit limit: no length is refused
    else:
        sign, whole, fraction, exponent = _DECIMAL_PARTS.fullmatch(text).groups()  # type: ignore[union-attr]  # `text` passed the grammar already
        digits, base, unit = whole + fraction, 10, 1
    if not digits.strip('0'):  # before int(): a long run of zeros and a long exponent are still zero
        return _End(0)
    mant = Fraction(int(digits, 16 if base == 2 else 10))
    return _scaled(-mant if sign == '-' else mant, exponent, base, -unit * len(fraction))


def _ln_enclosure(end: _End, q: int, work: Any) -> elementary.Fix:
    """ln |end| at fixed-point precision q (`elementary`'s enclosures), every bit of the mantissa accounted for"""
    n, d = end.mant.numerator, end.mant.denominator
    sn, sd = max(n.bit_length() - q - 16, 0), max(d.bit_length() - q - 16, 0)
    n_lo, d_lo = n >> sn, d >> sd  # n is in [n_lo, n_lo + 1] * 2 ** sn, d likewise
    n_hi, d_hi = n_lo + (sn > 0), d_lo + (sd > 0)
    ln = (elementary._log_rational(Fraction(n_lo, d_hi), q, work)[0],
          elementary._log_rational(Fraction(n_hi, d_lo), q, work)[1])
    twos = sn - sd + (end.e if end.base == 2 else 0)
    if twos:
        ln = elementary._add(ln, elementary._scale(elementary._ln2(q), twos))
        work.ln2 = True
    if end.base == 10 and end.e:
        ln = elementary._add(ln, elementary._scale(elementary._ln10(q), end.e))
        work.ln2 = True
    return ln


def _compare_magnitudes(a: _End, b: _End) -> int:
    """-1, 0 or 1 as |a| is below, equal to or above |b|, for two finite nonzero ends, one of them far"""
    if a.base is not None and a.base == b.base:
        if a.k != b.k:
            return 1 if a.k > b.k else -1
        x, y, d = a.mant, b.mant, a.e - b.e  # one k: |d| is at most the two mantissas' lengths
        if d >= 0:
            x *= a.base ** d
        else:
            y *= a.base ** -d
        return (x > y) - (x < y)
    # two bases: enclosures of the two logs, to twice the precision until they part. when they do not part at the
    # first try the two are within about 2**-60 of each other, and a decimal end against a hex one is then ordered
    # exactly by integers, if that is affordable; the metered work count is what is left
    exact = _exact_affordable(a, b)
    work = elementary._Work()
    q = 64
    while True:
        work.begin(q)
        la, lb = _ln_enclosure(a, q, work), _ln_enclosure(b, q, work)
        if la[1] < lb[0]:
            return -1
        if la[0] > lb[1]:
            return 1
        if exact:
            return _compare_exact(a, b)
        work.spent += work.cost(q, work.terms, work.ln2)
        if work.spent + work.cost(2 * q, 2 * work.terms, work.ln2) > _ORDER_BUDGET:
            raise ValueError('two ends too close to order without building them')
        q *= 2


def _exact_affordable(a: _End, b: _End) -> bool:
    """can a decimal end and a hex end be ordered by integers? that takes `5 ** |e|` of the decimal end, 2.32 |e| bits.
    allowed up to `EXACT_RESULT_LIMIT` bits plus the hex mantissa's length. why that is enough: an exact tie needs
    the two values' 5-adic valuations equal; the hex end's is at most its mantissa's length / 2.32, the decimal end's
    is at least `e - 4300` (its mantissa and the digits after its point are at most 4300 digits each), so a tie with
    `e > 0` has a hex mantissa of at least 2.32 (e - 4300) bits, within the allowance (4300 digits are far less than
    `EXACT_RESULT_LIMIT`); and a tie with `e < 0` has an integer part of at least `|e|` times 0.7 digits, so
    `|e|` is under 6200 and the end is never far. what is refused past the allowance is a near tie, never a tie"""
    if {a.base, b.base} != {10, 2}:
        return False
    dec, hexed = (a, b) if a.base == 10 else (b, a)
    return 232 * abs(dec.e) <= 100 * (elementary.EXACT_RESULT_LIMIT + hexed.mant.numerator.bit_length())


def _compare_exact(a: _End, b: _End) -> int:
    """-1, 0 or 1 as |a| is below, equal to or above |b|, a decimal and a hex end, by integers (no gcd, no division):
    `An Bd 5**ea 2**ea` against `Bn Ad 2**eb`, the powers moved to the side they are a multiplier of"""
    flip = a.base != 10
    dec, hexed = (b, a) if flip else (a, b)
    left, right = dec.mant.numerator * hexed.mant.denominator, hexed.mant.numerator * dec.mant.denominator
    if dec.e >= 0:
        left *= 5 ** dec.e
    else:
        right *= 5 ** -dec.e
    shift = dec.e - hexed.e
    if shift >= 0:
        left <<= shift
    else:
        right <<= -shift
    r = (left > right) - (left < right)
    return -r if flip else r


def _compare(a: _End, b: _End) -> int:
    """-1, 0 or 1 as the exact value of a is below, equal to or above b's, decided without building a far end"""
    if not a.far and not b.far:
        return (a.value > b.value) - (a.value < b.value)
    sa, sb = a.sign, b.sign
    if sa != sb:
        return (sa > sb) - (sa < sb)
    if a.infinite or b.infinite:  # the other end is far, so finite
        return sa * (1 if a.infinite else -1)
    return sa * _compare_magnitudes(a, b)


def number(text: str) -> Value:
    """
    a 1788 number literal's exact value: int or Fraction, ±inf as floats (the package's infinities).
    `text` must already match the number grammar

    >>> number('0x1.8p1'), number('-1.e-3'), number('10/4'), number('-Inf')
    (3, Fraction(-1, 1000), Fraction(5, 2), -inf)
    """
    lowered = text.lower()
    if lowered.lstrip('+-') in ('inf', 'infinity'):
        return -INF if lowered.startswith('-') else INF
    if '/' in text:
        p, q = text.split('/')
        if int(q) == 0:
            raise ValueError(f'a zero denominator in {text!r}')
        return normalize_value(Fraction(int(p), int(q)))
    m = _HEX_PARTS.fullmatch(text)
    if m is not None:
        sign, whole, fraction, exponent = m.groups()
        value = Fraction(int(whole + fraction or '0', 16)) * Fraction(2) ** (int(exponent) - 4 * len(fraction))
        return normalize_value(-value if sign == '-' else value)
    return normalize_value(_decimal(*_DECIMAL_PARTS.fullmatch(text).groups()))  # type: ignore[union-attr]  # `text` passed the grammar already


def parse_literal(text: str) -> Literal:
    """
    a 1788 interval literal, exactly, with its decoration (lower case) if it has one. raises
    `UndefinedOperationError` for anything invalid (the module docstring), NaI included. an end whose power
    is too long to build is its open float enclosure (an `_OpenEnd`) and the call warns `PowerLimitWarning`
    """
    if not isinstance(text, str):
        raise TypeError(f'expected a str, got {type(text).__name__}')
    m = _LITERAL.fullmatch(text)
    if m is None:
        raise _invalid(text, 'not a literal')
    try:
        ends = _bounds(m)
    except ValueError as e:  # a zero denominator, or the reason for the bounds' invalidity
        raise _invalid(text, str(e)) from None
    if ends is None:
        lo = hi = None
        explicit_infinity = coerced = False
    else:
        lo_end, hi_end = ends
        lo, hi = lo_end.enclosure(True), hi_end.enclosure(False)
        explicit_infinity = lo_end.infinite or hi_end.infinite
        coerced = lo_end.far or hi_end.far
    decoration = m.group('decoration')
    if decoration is not None:
        decoration = decoration.lower()
        if decoration not in DECORATIONS:
            raise _invalid(text, f'no decoration {decoration!r}')
        if lo is None and decoration != 'trv':
            raise _invalid(text, 'the empty set is decorated trv only')
        if decoration == 'com' and (lo is None or explicit_infinity):
            raise _invalid(text, 'com is for bounded non-empty intervals only')
        if decoration == 'com' and (_is_infinite(lo) or _is_infinite(hi)):
            decoration = 'dac'  # the enclosure of a far end reached infinity: as ieee1788's `[1e400]_com`
    if coerced:
        warn(PowerLimitWarning, f'a power of ten or two longer than {elementary.EXACT_RESULT_LIMIT} '
                                f'bits was not built, so its end is its tightest float enclosure',
             op='literal', operands=[repr(text)])
    return Literal(lo, hi, decoration)


def _bounds(m: Any) -> Any:
    """the two `_End`s of a matched literal, `None` for empty; ValueError for an invalid one"""
    word = (m.group('word') or '').lower()
    if word == 'nai':
        raise ValueError('NaI: the package has no NaI (D16)')
    if word == 'empty':
        return None
    if word == 'entire':
        return _exact_end(-INF), _exact_end(INF)
    if m.group('m') is not None:
        return _uncertain(m)
    lo, hi = m.group('lo'), m.group('hi')
    if m.group('comma') is None:
        if lo is None:
            return None  # `[ ]`
        x = _number_end(lo)
        if x.infinite:  # not math.isfinite, which overflows on a big int (`[1e400]`)
            raise ValueError('a point is finite')
        return x, x
    lo = _exact_end(-INF) if lo is None else _number_end(lo)
    hi = _exact_end(INF) if hi is None else _number_end(hi)
    if (lo.infinite and lo.value > 0) or (hi.infinite and hi.value < 0):
        raise ValueError('a lower bound of +inf or an upper bound of -inf')
    if _compare(lo, hi) > 0:
        raise ValueError('the lower bound exceeds the upper')
    return lo, hi


def _uncertain(m: Any) -> Any:
    """the uncertain form `m?r` with its direction and exponent"""
    whole, _, fraction = m.group('m').partition('.')
    exponent = m.group('exponent')
    digits = whole + fraction
    middle = Fraction(int(digits), 10 ** len(fraction)) if digits.strip('0') else Fraction(0)
    if m.group('sign') == '-':
        middle = -middle
    radius = m.group('radius')
    if radius == '?':
        lo, hi = _exact_end(-INF), _exact_end(INF)
    else:
        units = Fraction(1, 2) if radius is None else Fraction(int(radius))
        r = units / 10 ** len(fraction)
        lo, hi = _scaled(middle - r, exponent, 10), _scaled(middle + r, exponent, 10)
    direction = (m.group('direction') or '').lower()
    if direction == 'u':
        lo = _scaled(middle, exponent, 10)
    elif direction == 'd':
        hi = _scaled(middle, exponent, 10)
    return lo, hi


def _is_infinite(v: Any) -> bool:
    return v == INF or v == -INF


def _bare(lo: Any, hi: Any) -> MultiInterval:
    """1788's input rule: a finite end is closed and an infinite one open, since 1788 never attains
    infinity"""
    if lo is None:
        return MultiInterval()
    return MultiInterval(float(lo) if isinstance(lo, _OpenEnd) else lo, float(hi) if isinstance(hi, _OpenEnd) else hi,
                         start_closed=lo != -INF and not isinstance(lo, _OpenEnd),
                         end_closed=hi != INF and not isinstance(hi, _OpenEnd))


def text_to_interval(text: str) -> MultiInterval:
    """
    1788's `b-textToInterval`: the bare interval a 1788 literal denotes, exactly. a decorated literal
    is invalid here (1788's bare constructor refuses it too), as is any invalid one:
    `UndefinedOperationError`

    >>> text_to_interval('-10?u'), text_to_interval('0.0??d'), text_to_interval('[-1/10, 0x1p-1]')
    (MultiInterval.parse('[-10, -19/2]'), MultiInterval.parse('(-inf, 0]'), MultiInterval.parse('[-1/10, 1/2]'))
    """
    literal = parse_literal(text)
    if literal.decoration is not None:
        raise _invalid(text, 'a decorated literal is not a bare interval')
    return _bare(literal.lo, literal.hi)


def nums_to_interval(lo: Any, hi: Any) -> MultiInterval:
    """
    1788's `b-numsToInterval`: `[lo, hi]` with an infinite end open (1788's input rule). invalid,
    raising `UndefinedOperationError`: `lo > hi`, `lo = +inf`, `hi = -inf` or a `nan`. anything not
    a real number is a `TypeError`

    >>> nums_to_interval(1, 2), nums_to_interval(float('-inf'), 0.5)
    (MultiInterval.parse('[1, 2]'), MultiInterval.parse('(-inf, 0.5]'))
    """
    try:
        lo, hi = normalize_value(lo), normalize_value(hi)
    except ValueError:  # the only one normalize_value raises is for nan
        with contextlib.suppress(ValueError):
            normalize_value(hi)  # beside a nan `lo`, a `hi` that is no number is still a TypeError
        raise UndefinedOperationError(f'invalid bounds for 1788 numsToInterval: {shown(lo)}, {shown(hi)}: '
                                      f'nan') from None
    if lo > hi or lo == INF or hi == -INF:
        raise UndefinedOperationError(f'invalid bounds for 1788 numsToInterval: {shown(lo)}, {shown(hi)}')
    return _bare(lo, hi)
