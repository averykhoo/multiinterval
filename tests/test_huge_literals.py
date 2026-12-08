"""
a literal whose power of ten (or of two, for hex) is too long to build (IV-46 OQ-1, D-117): its end is the
tightest float enclosure, open, with a `PowerLimitWarning`, in no time; every exponent that can be built
stays exact. each case runs in a subprocess under a time bound, since what failed before was taking forever
(`[1e100000000]`) or seconds (`[0e3000000]`), and a hang must not stall the suite
"""
import subprocess
import sys
import textwrap
import warnings
from fractions import Fraction

import pytest

from multiinterval import PowerLimitWarning
from multiinterval import PrecisionLimitWarning
from multiinterval import ieee1788
from multiinterval import text_to_interval
from multiinterval.elementary import EXACT_RESULT_LIMIT
from multiinterval.errors import UndefinedOperationError
from multiinterval.literals import parse_literal

MAX = sys.float_info.max
MIN = 5e-324
INF = float('inf')
BOUND = 20  # seconds: the slowest of these takes under a second, a build of 10**100000000 does not end


def run(code: str) -> str:
    """the printed output of `code` in a fresh interpreter, which must finish within the bound"""
    r = subprocess.run([sys.executable, '-c', textwrap.dedent(code)], capture_output=True, text=True, timeout=BOUND)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def shows(text: str) -> str:
    return run(f'''
        import warnings
        from multiinterval import text_to_interval
        warnings.simplefilter('error')  # any warning that is not ignored fails the run
        warnings.simplefilter('ignore', __import__('multiinterval').PowerLimitWarning)
        print(repr(text_to_interval({text!r})))''')


@pytest.mark.parametrize('text, expected', [
    ('[1e100000000]', f'({MAX!r}, inf)'),
    ('[-1e100000000]', f'(-inf, -{MAX!r})'),
    ('[1e-100000000]', f'(0.0, {MIN!r})'),
    ('[-1e-100000000]', f'(-{MIN!r}, 0.0)'),
    ('[1e+2000000]', f'({MAX!r}, inf)'),
    ('[0x1p100000000]', f'({MAX!r}, inf)'),
    ('[-0x1p-100000000]', f'(-{MIN!r}, 0.0)'),
    ('[0x1.8p100000000]', f'({MAX!r}, inf)'),
    ('[1e' + '9' * 5000 + ']', f'({MAX!r}, inf)'),  # an exponent past the 4300-digit limit is still classed
    ('[1e-' + '9' * 5000 + ']', f'(0.0, {MIN!r})'),
])
def test_far_point(text, expected):
    assert shows(text) == f"MultiInterval.parse('{expected}')"


@pytest.mark.parametrize('text, expected', [
    ('[0e3000000]', '[0]'),  # a zero mantissa is zero at once
    ('[0.000e-100000000]', '[0]'),
    ('[0x0p100000000]', '[0]'),
    ('[0e' + '9' * 5000 + ']', '[0]'),
    ('[' + '0' * 5000 + 'e100000000]', '[0]'),  # a zero of any length is zero
    ('[5, 1e2000000]', '[5, inf)'),  # a coerced end is open, an exact one closed
    ('[1e-2000000, 1]', '(0.0, 1]'),
    ('[-1e2000000, 1]', '(-inf, 1]'),
    ('[-1, 1e-2000000]', f'[-1, {MIN!r})'),
    ('[1e-100000000, 1e100000000]', '(0.0, inf)'),  # mixed
    ('[-1e100000000, 1e100000000]', '(-inf, inf)'),
    ('[1e2000000, 1e2000001]', f'({MAX!r}, inf)'),
    ('[1e2000000, 0x1p8000000]', f'({MAX!r}, inf)'),  # two far ends of two bases, ordered
    ('3?1e2000000', f'({MAX!r}, inf)'),  # the uncertain form
    ('5?5e2000000', '[0, inf)'),  # an end that is exactly zero is not a far one
    ('1?u e2000000'.replace(' ', ''), f'({MAX!r}, inf)'),
    ('1e2000000?', None),
])
def test_far_ends(text, expected):
    if expected is None:  # `1e2000000?` is not a literal at all
        with pytest.raises(UndefinedOperationError):
            text_to_interval(text)
        return
    assert shows(text) == f"MultiInterval.parse('{expected}')"


@pytest.mark.parametrize('text', ['[1e2000000, 1e1999999]', '[1e-1999999, 1e-2000000]', '[1e2000000, 1e-2000000]',
                                  '[0x1p8000000, 1e2000000]', '[-1e2000000, -1e2000001]', '[1e2000000, 5]'])
def test_order_is_decided_exactly_without_building(text):
    code = f'''
        from multiinterval import text_to_interval
        from multiinterval.errors import UndefinedOperationError
        try:
            text_to_interval({text!r})
        except UndefinedOperationError:
            print('invalid')'''
    assert run(code) == 'invalid'


def test_equal_far_ends_are_a_valid_point():
    assert shows('[1e2000000, 1.0e2000000]') == f"MultiInterval.parse('({MAX!r}, inf)')"


def test_buildable_stays_exact():
    limit = 1 << 20  # exact_power_bits(10, n) = 4n: the last exponent that is built
    assert 4 * limit <= EXACT_RESULT_LIMIT < 4 * (limit + 1)
    out = run(f'''
        from multiinterval import text_to_interval
        x = text_to_interval('[1e{limit}]')
        print(x.inf_closed, x.sup_closed, x.inf == 10 ** {limit})''')
    assert out == 'True True True'
    out = run(f'''
        from multiinterval import text_to_interval
        x = text_to_interval('[1e-{limit}]')
        print(x.inf_closed, x.inf * 10 ** {limit} == 1)''')
    assert out == 'True True'
    out = run('''
        from multiinterval import text_to_interval
        x = text_to_interval('[0x1p2097152]')
        print(x.inf == 2 ** 2097152)''')
    assert out == 'True'
    # one past it is the enclosure
    assert shows(f'[1e{limit + 1}]') == f"MultiInterval.parse('({MAX!r}, inf)')"
    assert shows(f'[0x1p{2 * limit + 1}]') == f"MultiInterval.parse('({MAX!r}, inf)')"


def test_warning_is_power_limit_and_quiet_by_default():
    import warnings
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('default')  # not an error and not ignored: record everything
        text_to_interval('[1e100000000]')
        parse_literal('[0x1p100000000]')
    assert [x.category for x in w] == [PowerLimitWarning, PowerLimitWarning]
    assert not issubclass(PowerLimitWarning, PrecisionLimitWarning)
    # an exact literal, or a zero one, warns of nothing
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        text_to_interval('[1e100]')
        text_to_interval('[0e100000000]')
        text_to_interval('[0.1, 1/3]')
    assert w == []
    # in a fresh interpreter with no filter set by hand, nothing is printed: the package ignores it
    r = subprocess.run([sys.executable, '-c', 'from multiinterval import text_to_interval\n'
                        "print(text_to_interval('[1e100000000]'))"], capture_output=True, text=True, timeout=BOUND)
    assert (r.returncode, r.stderr) == (0, '')
    with warnings.catch_warnings():
        warnings.simplefilter('error', PowerLimitWarning)  # refusal, by the documented mechanism
        with pytest.raises(PowerLimitWarning):
            text_to_interval('[1e100000000]')


def test_decorated_literal_demotes_com_when_the_enclosure_is_unbounded():
    from multiinterval.decorated import text_to_decorated_interval
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', PowerLimitWarning)
        assert parse_literal('[1e100000000]_com').decoration == 'dac'
        assert parse_literal('[-1e100000000, 5]_com').decoration == 'dac'
        assert parse_literal('[1e-100000000]_com').decoration == 'com'  # (0, MIN) is bounded
        assert parse_literal('[1e100000000]_def').decoration == 'def'
        assert str(text_to_decorated_interval('[1e100000000]_com')).endswith('_dac')
        assert text_to_decorated_interval('[1e100000000]').decoration.value == 'dac'
        with pytest.raises(UndefinedOperationError):
            parse_literal('[1e100000000, inf]_com')  # an explicit infinity is still not com


def test_ieee1788_layer():
    code = '''
        import time
        from multiinterval import ieee1788
        t = time.time()
        print(ieee1788.text_to_interval('[1e1300000]'))
        print(ieee1788.text_to_interval('[1e-100000000]'))
        print(ieee1788.text_to_decorated_interval('[1e100000000]_com'))
        print(ieee1788.text_to_decorated_interval('[1e-100000000, 1e100000000]'))
        print(time.time() - t < 5)'''
    lines = run(code).splitlines()
    assert lines == [f'[{MAX!r}, inf]', f'[0.0, {MIN!r}]', f'[{MAX!r}, inf]_dac', '[0.0, inf]_dac', 'True']


def test_long_mantissa_and_ratios_are_still_refused():
    for text in ['[' + '1' * 4301 + ']', '[1/' + '1' * 4301 + ']', '[' + '1' * 4301 + '/3]', '1' * 4301 + '?']:
        with pytest.raises(UndefinedOperationError):
            text_to_interval(text)


# the fix round after verify-w2 (2026-12-08): far-ness from the end's real magnitude, the order of far ends of two
# bases, exponents with leading zeros, long hex mantissas

FAR_ONLY = pytest.mark.filterwarnings('ignore::multiinterval.errors.PowerLimitWarning')


@pytest.mark.parametrize('text, lo, hi', [
    ('[0x1' + '0' * 524288 + 'p-2097153]', Fraction(1, 2), Fraction(1, 2)),  # a long whole part, p far below
    ('[0x0.' + '0' * 524287 + '1p+2097153]', 2, 2),  # a long fraction, p far above
    ('[0, 0x1' + '0' * 524288 + 'p-2097153]', 0, Fraction(1, 2)),
    ('[0.' + '0' * 4000 + '1e1052577]', 10 ** 1048576, 10 ** 1048576),  # written past the limit, built: 1e1048576
], ids=['hex-half', 'hex-two', 'hex-zero-to-half', 'decimal-built'])
def test_far_is_decided_by_the_real_magnitude(text, lo, hi):
    with warnings.catch_warnings():
        warnings.simplefilter('error')  # an exact end warns of nothing
        assert parse_literal(text)[:2] == (lo, hi)


@FAR_ONLY
@pytest.mark.parametrize('text, expected', [
    ('[100e1048575]', (MAX, INF)),  # written under the limit, but 1e1048577
    ('[0x100p2097145]', (MAX, INF)),  # 2**2097153
    ('[0.001e-1048574]', (0.0, MIN)),  # 1e-1048577
])
def test_a_short_exponent_can_still_be_far(text, expected):
    r = parse_literal(text)
    assert (float(r.lo), float(r.hi)) == expected and type(r.lo).__name__ == '_OpenEnd'


@FAR_ONLY
def test_the_hex_fraction_shifts_a_far_end():
    r = parse_literal('[0x0.1p+2097155, 0x1p+2097153]')  # 2**2097151 (built) to 2**2097153 (far)
    assert r.lo == 2 ** 2097151 and r.hi == INF
    assert parse_literal('[0x0.1p+2097160, 0x1p+2097158]')[:2] == (MAX, INF)  # 2**2097156 to 2**2097158, both far
    for text in ['[0x1p+2097158, 0x0.1p+2097160]', '[0x0.01p+2097170, 0x0.1p+2097165]']:
        with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
            parse_literal(text)


@FAR_ONLY
@pytest.mark.parametrize('text, valid', [
    ('[0.5e2000000, 9e1999999]', True),  # 5e1999999 < 9e1999999: one magnitude, the mantissas decide
    ('[9e1999999, 0.5e2000000]', False),
    ('[10e1999999, 1e2000000]', True),  # equal
    ('[1e2000000, 10e1999999]', True),
    ('[0.11e2000000, 1.0e1999999]', False),
    ('[-9e1999999, -0.5e2000000]', True),
    ('[0x10p2097160, 0x1p2097164]', True),
    ('[0x1.1p2097164, 0x10p2097160]', False),
])
def test_far_ends_of_one_base_are_ordered_by_their_real_magnitude(text, valid):
    if valid:
        parse_literal(text)
    else:
        with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
            parse_literal(text)


def _hex_near_ten_power(e10: int, bits: int, offset: int) -> str:
    """a hex number of `bits` bits, the top bits of 10**e10 (truncated) plus `offset` units in the last place"""
    v = 10 ** e10
    shift = v.bit_length() - bits
    return f'0x{(v >> shift) + offset:x}p+{shift}'


@FAR_ONLY
def test_far_ends_of_two_bases_that_differ_in_the_300th_bit_are_ordered():
    # verify-w2 tie.py: H < 10**1048577 < H1, both far, apart by about 2**-300 relative
    h, h1 = _hex_near_ten_power(1048577, 300, 0), _hex_near_ten_power(1048577, 300, 1)
    for text in [f'[{h}, 1e1048577]', f'[1e1048577, {h1}]', f'[-1e1048577, -{h}]', f'[-{h1}, -1e1048577]']:
        assert parse_literal(text).lo is not None
    for text in [f'[{h1}, 1e1048577]', f'[1e1048577, {h}]', f'[-{h}, -1e1048577]', f'[-1e1048577, -{h1}]']:
        with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
            parse_literal(text)
    # and down to 2**-6000
    lo, hi = _hex_near_ten_power(1048577, 6000, 0), _hex_near_ten_power(1048577, 6000, 1)
    parse_literal(f'[{lo}, 1e1048577]')
    parse_literal(f'[1e1048577, {hi}]')
    with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
        parse_literal(f'[{hi}, 1e1048577]')


@FAR_ONLY
def test_a_convergent_of_log2_10_is_ordered_or_refused_never_misordered():
    # verify-w2 cf.py: 10**q > 2**p by about 2**-150 relative, q of 45 digits
    q = 518779572741310365626237421988716170017581551
    p = 1723348437743020957642100327294942588191181367
    parse_literal(f'[0x1p{p}, 1e{q}]')  # valid; ordered (within the budget)
    with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
        parse_literal(f'[1e{q}, 0x1p{p}]')


@FAR_ONLY
def test_equal_far_ends_of_two_bases_are_a_point():
    # 1e1048577 written in hex is 5**1048577 * 2**1048577: no log enclosure ever parts them, so the order is decided
    # by integers (HEAD built both and accepted them; so does this)
    e = 1048577
    h = f'0x{5 ** e:x}p{e}'
    for text in [f'[{h}, 1e{e}]', f'[1e{e}, {h}]', f'[-1e{e}, -{h}]', f'[-{h}, -1e{e}]', f'[{h}]']:
        r = parse_literal(text)
        assert r.lo is not None
    assert parse_literal(f'[{h}, 1e{e}]')[:2] == (MAX, INF)
    a = 1000000  # the decimal end is built, only the hex one is far
    h = f'0x{5 ** a:x}p{a}'
    for text in [f'[1e{a}, {h}]', f'[{h}, 1e{a}]']:
        assert parse_literal(text).lo is not None


@FAR_ONLY
@pytest.mark.parametrize('bits', [9000, 12000])
def test_near_ties_of_two_bases_past_the_log_budget_are_ordered(bits):
    # the logs part only past about 8000 bits: the exact integer order decides, in both directions and below one
    e = 1048577
    lo, hi = _hex_near_ten_power(e, bits, 0), _hex_near_ten_power(e, bits, 1)
    parse_literal(f'[{lo}, 1e{e}]')
    parse_literal(f'[1e{e}, {hi}]')
    parse_literal(f'[-1e{e}, -{lo}]')
    for text in [f'[{hi}, 1e{e}]', f'[1e{e}, {lo}]', f'[-{lo}, -1e{e}]']:
        with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
            parse_literal(text)
    # the tiny side: m = floor(2**s / 10**e), so m * 2**-s < 10**-e < (m + 1) * 2**-s
    s = 3482998 + bits
    m = (1 << s) // 10 ** e
    parse_literal(f'[0x{m:x}p-{s}, 1e-{e}]')
    parse_literal(f'[1e-{e}, 0x{m + 1:x}p-{s}]')
    for text in [f'[1e-{e}, 0x{m:x}p-{s}]', f'[0x{m + 1:x}p-{s}, 1e-{e}]']:
        with pytest.raises(UndefinedOperationError, match='exceeds the upper'):
            parse_literal(text)


@FAR_ONLY
def test_a_near_tie_too_costly_for_the_integers_is_refused_not_ordered():
    # the exact order takes 5**e, 2.32 e bits: allowed to EXACT_RESULT_LIMIT bits plus the hex mantissa's length. a
    # hex mantissa too short for that cannot tie (its 5-adic valuation is under e), but can be within 2**-9000 of
    # 10**e, which the logs do not part within the work count: refused, with the order of neither end said
    e = 1900000
    assert 232 * e > 100 * (EXACT_RESULT_LIMIT + 9000)
    v = 5 ** e << e
    shift = v.bit_length() - 9000
    h = f'0x{v >> shift:x}p+{shift}'
    for text in [f'[{h}, 1e{e}]', f'[1e{e}, {h}]', f'[-1e{e}, -{h}]']:
        with pytest.raises(UndefinedOperationError, match='too close to order'):
            parse_literal(text)
    # one that the logs do part is still ordered, however long the exponent
    assert parse_literal(f'[0x1p{(v.bit_length() - 1)}, 1e{e}]').lo is not None


@FAR_ONLY
def test_a_far_end_against_an_infinity_is_ordered_by_its_sign():
    for text in ['[-inf, -1e2000000]', '[,-1e2000000]', '[1e2000000, inf]', '[1e2000000,]', '[-inf, -0x1p9000000]',
                 '[-1e-2000000, inf]', '[-inf, -1e-2000000]']:
        assert parse_literal(text).lo is not None
    for text in ['[-1e2000000, -inf]', '[inf, 1e2000000]']:
        with pytest.raises(UndefinedOperationError):
            parse_literal(text)


def test_a_far_upper_end_warns_too():
    for text in ['[1, 1e2000000]', '[-inf, -1e2000000]', '[0, 0x1p9000000]', '[-1e2000000, 1]', '[1e2000000]']:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            parse_literal(text)
        assert [x.category for x in w] == [PowerLimitWarning], text


def test_a_power_of_ten_just_inside_the_limit_is_exact_as_a_fraction_mantissa():
    # 10 ** -1048576 reached through a mantissa that is itself a power of ten: the boundary is `>=`, not `>`
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        r = parse_literal('0.1?0e-1048575')
    assert r.lo == r.hi == Fraction(1, 10 ** 1048576)


@FAR_ONLY
def test_an_exponent_with_leading_zeros_is_read():
    assert parse_literal('[1e' + '0' * 4995 + '5]')[:2] == (100000, 100000)
    assert parse_literal('[1e-' + '0' * 4995 + '5]')[:2] == (Fraction(1, 100000), Fraction(1, 100000))
    assert parse_literal('[0x1p+' + '0' * 5000 + '3]')[:2] == (8, 8)
    assert parse_literal('[1e' + '0' * 5000 + '2000000]')[:2] == (MAX, INF)
    assert text_to_interval('1.5?1e' + '0' * 5000 + '1') == text_to_interval('[14, 16]')


def test_a_long_hex_mantissa_is_read_as_before():
    # int(s, 16) has no digit limit: a hex mantissa of any length was read before IV-46 and still is
    assert parse_literal('[0x1' + '0' * 5000 + 'p0]').lo == 16 ** 5000
    assert parse_literal('[0x1' + '0' * 5000 + 'p-20000]')[:2] == (1, 1)
    assert parse_literal('[0x' + 'f' * 5000 + 'p-20000]').lo == 1 - Fraction(1, 2 ** 20000)


@pytest.mark.parametrize('base, mant, e', [
    (2, Fraction((1 << 9000) + 12345), 3000000),  # a long numerator: truncated, every low bit accounted for
    (2, Fraction((1 << 9000) - 1, 3), -3000000),
    (10, Fraction(10 ** 3000 + 7, 10 ** 2999 + 1), 1100000),
    (10, Fraction(3, (1 << 9000) + 1), -1100000),  # a long denominator
    (2, Fraction(0xf14cfb4253ca0e37000dffffffffff), -40),  # no ln 2 term (twos = 0): the numerator's +1 is needed
], ids=['hex-long-numerator', 'hex-long-ratio', 'decimal', 'long-denominator', 'no-ln2-term'])
def test_the_log_enclosure_holds_the_log(base, mant, e):
    import flint
    from multiinterval import elementary
    from multiinterval.literals import _End
    from multiinterval.literals import _ln_enclosure
    for q in (64, 256, 1024):
        work = elementary._Work()
        work.begin(q)
        lo, hi = _ln_enclosure(_End(None, 1, base, mant, e, 0), q, work)
        with flint.ctx.workprec(20000):
            exact = flint.arb(mant.numerator).log() - flint.arb(mant.denominator).log() + e * flint.arb(base).log()
            assert lo < exact * 2 ** q < hi, (q, base)
