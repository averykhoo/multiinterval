"""
IV-85: to nearest, a one-argument function of a piece with one float and one exact end holds f at each closed end, taken
alone: a float end gives its nearest double, an exact end the exact value or its open one-ulp enclosure. the float end's
double can lie past the exact end's value, and the piece was cut off there

* examples: value, type and flag, the one-double results that were wrong, the huge and the subnormal ones among them
* every one-argument function, rootn, log to a base and integer powers: f at the closed ends lies in f of the pieces,
  and no true gap or pole is filled
* the ends, exactly, on one monotone piece, against MPFR (gmpy2) at 6000 bits: the outermost of the ends' images, closed
  where one attains it (D-153 item 1)

one case is left as it is: an asin or acos piece cut at the domain's end, which is the exact ±1 (D-32)
"""
import math
import warnings
from fractions import Fraction as F

import pytest
from hypothesis import assume
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import elementary
from multiinterval import functions
from multiinterval import kernel

M = MultiInterval
INF = math.inf
POWERS = (2, 3, 7, 200, 2 ** 40 + 1, -1, -2, -3, -50)
DEGREES = (2, 3, 5, 8, -1, -2, -3, -7)
BASES = (2, 10, 0.3, F(1, 7), 2.5)
CASES = [(name, None) for name in functions.NAMES] + [('rootn', n) for n in DEGREES] + [('log', b) for b in BASES]
OTHERS = [('pow', n) for n in POWERS] + [('reciprocal', None), ('abs', None), ('neg', None)]
ids = [name if base is None else f'{name}[{base}]' for name, base in CASES + OTHERS]


def _apply(name, base, a):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        if name == 'pow':
            return a ** base
        if name in ('abs', 'neg'):
            return abs(a) if name == 'abs' else -a
        return getattr(a, name)(*(() if base is None else (base,)))


def _piece(lo, hi, lo_closed=True, hi_closed=True):
    return M(lo, hi, start_closed=lo_closed, end_closed=hi_closed)


# EXAMPLES

@pytest.mark.parametrize('name, base, a, wanted', [
    ('sqrt', None, _piece(F(49, 5), 9.8), '[3.1304951684997055, 3.130495168499706)'),
    ('rootn', 2, _piece(F(49, 5), 9.8), '[3.1304951684997055, 3.130495168499706)'),
    ('atan', None, _piece(2.3, F(23, 10)), '(1.1606689862534054, 1.1606689862534056]'),
    # an open exact end widens nothing; an open float end stays open unless both values round onto it (IV-104)
    ('sqrt', None, _piece(F(49, 5), 9.8, False, True), '[3.1304951684997055]'),
    ('sqrt', None, _piece(F(49, 5), 9.8, True, False), '[3.1304951684997055, 3.130495168499706)'),
    # a rational value is its own enclosure, and ends that rounding crossed keep their flags
    ('rootn', 5, _piece(F(1, 10 ** 30), 1.0000000000000003e-30, False, True), '[1e-06, 1/1000000)'),
    # past the largest double, below the smallest
    ('exp', None, _piece(800.5, 801), '(1.7976931348623157e+308, inf]'),
    ('exp', None, _piece(-801, -800.5), '[0.0, 5e-324)'),
    ('acot', None, _piece(-1.5e-323, 0), '[1.5707963267948966, 1.5707963267948968)'),
    ('acot', None, _piece(-1.5e-323, 0, True, False), '[1.5707963267948966]'),
    # no critical point inside: periodic, and a segment between two ends of the piece
    ('sin', None, _piece(F(1, 100), 0.01), '[0.009999833334166664, 0.009999833334166666)'),
    ('sin', None, _piece(0.12, F(3, 25)), '(0.11971220728891935, 0.11971220728891936]'),
    ('sec', None, _piece(F(1, 50), 0.02), '[1.0002000333387564, 1.0002000333387566)'),
    ('cot', None, _piece(F(1, 25), 0.04), '(24.986665244227687, 24.98666524422769]'),
])
def test_examples(name, base, a, wanted):
    assert str(_apply(name, base, a)) == wanted


def test_a_true_gap_and_a_pole_stay():
    """a gap of a few doubles between two pieces that each reach out, and the pole between two others"""
    beyond = 9.8 + 8 * math.ulp(9.8)
    a = _piece(F(49, 5), 9.8) | _piece(beyond, 10)
    assert len(a.sqrt().cuts) == 4
    b = _piece(-1.0, F(-1, 10 ** 9)) | _piece(F(1, 10 ** 9), 1.0)
    for name in ('coth', 'csch', 'cot', 'csc', 'reciprocal'):
        assert len(_apply(name, None, b).cuts) == 4
    assert not _piece(-1.0, 1).coth().contains(0)


# OPERANDS

def _finite(v):
    return isinstance(v, float) and math.isfinite(v) or not isinstance(v, float)


_EXACT = st.one_of(
    st.builds(F, st.integers(-3000, 3000), st.sampled_from((1, 7, 10, 100, 1000))),
    st.builds(F, st.integers(-10 ** 6, 10 ** 6), st.integers(1, 10 ** 4)),
    st.builds(lambda n, e: F(n, 10 ** e), st.integers(-10 ** 9, 10 ** 9), st.sampled_from((20, 300, 310, 325, 330))),
    st.builds(lambda n, e: F(n * 10 ** e), st.integers(-10 ** 9, 10 ** 9), st.sampled_from((3, 20, 290, 299))),
    st.builds(lambda s, n, e: s * (1 + F(n, 10 ** e)), st.sampled_from((-1, 1)), st.integers(-99, 99),
              st.sampled_from((3, 15, 17, 30))),
    st.builds(lambda n, k: F(n) ** k / 7 ** k, st.integers(1, 40), st.integers(2, 5)))
_MOSTLY = st.sampled_from((True, True, True, False))
_STEPS = st.sampled_from((0, 0, 0, 0, 1, -1, 2, -3, 40))


def _beside(q, steps):
    x = math.nextafter(float(q), INF if steps > 0 else -INF, steps=abs(steps)) + 0.0
    return x if math.isfinite(x) else float(q) + 0.0


_SHORT = ('exp', 'exp2', 'exp10', 'expm1', 'sinh', 'cosh', 'tanh', 'coth', 'sech', 'csch')


def _fold(name, base, q):
    """q brought into f's domain; for `_SHORT` within 900 of 0 (powers of a huge int, and the oracle's bits, end)"""
    if name in _SHORT:
        return q if abs(q) < 900 else 900 * q / (1 + abs(q))
    if name in ('asin', 'acos', 'atanh', 'log1p'):
        return q if abs(q) < 1 else q / (1 + abs(q))
    if name in ('sqrt', 'log', 'log2', 'log10') or name == 'rootn' and base % 2 == 0:
        return abs(q)
    if name == 'acosh':
        return 1 + abs(q)
    return q + (1 if q > 0 else -1) if name == 'acoth' else q


@st.composite
def _mixed_pieces(draw, name=None, base=None):
    """one float end and one exact end, mostly within a few doubles of each other; for `name`, inside its domain"""
    q = _fold(name, base, draw(_EXACT))
    x = _beside(q if draw(st.integers(0, 9)) else _fold(name, base, draw(_EXACT)), draw(_STEPS))
    q = q.numerator if q.denominator == 1 else q
    if x == q:
        x = math.nextafter(x, 0.5 if x != 0.5 else 0.0)
    return _piece(*sorted((x, q)), draw(_MOSTLY), draw(_MOSTLY))


@st.composite
def _mixed_sets(draw, name, base):
    """up to three pieces, in f's domain half the time (`_SHORT`: always), so that some are clipped"""
    inside = (name, base) if name in _SHORT or draw(st.booleans()) else ()
    out = draw(_mixed_pieces(*inside))
    for _ in range(draw(st.sampled_from((0, 0, 1, 2)))):
        out |= draw(_mixed_pieces(*inside))
    return out


# THE PROPERTY OVER EVERY FUNCTION

def _doubles_out(v, to, steps=2):
    if v in (INF, -INF):
        return v
    try:
        return math.nextafter(float(v), to, steps=steps)
    except OverflowError:  # past the largest double: inf on that side
        end = INF if v > 0 else -INF
        return end if to == end else math.nextafter(end, to, steps=steps)


def _grown(cuts, by):
    """each piece two doubles longer at each end (`by` 1), or shorter (-1: a piece shorter than that is dropped)"""
    out = []
    for lo, _, hi, _ in kernel.pieces(cuts):
        lo, hi = _doubles_out(lo, -INF * by), _doubles_out(hi, INF * by)
        if lo < hi or by > 0:
            out.append(kernel.piece(lo, hi, by > 0 or abs(lo) != INF, by > 0 or abs(hi) != INF))
    return kernel.normalize(out)


def _exact_image(name, base, cuts):
    return _apply(name, base, M.from_cuts(kernel.normalize(
        kernel.piece(F(lo) if _finite(lo) else lo, F(hi) if _finite(hi) else hi, lo_closed, hi_closed)
        for lo, lo_closed, hi, hi_closed in kernel.pieces(cuts)))).cuts


def _check_closed_ends(name, base, a):
    result = _apply(name, base, a)
    where = f'{name}[{base}] of {a!r}: {result!r}'
    domain = kernel.REALS if (name, base) in OTHERS else functions.domain(name, base)
    inside = kernel.restrict(a.cuts, domain)
    clipped = inside != a.cuts and name in ('asin', 'acos')
    points = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(inside):
        points += [v for v, closed in ((lo, lo_closed), (hi, hi_closed)) if closed]
    for v in points:
        if not (clipped and abs(v) == 1):  # D-32: a float end at the cut is the exact end there
            at = _apply(name, base, M(v))
            assert at.issubset(result), f'{where} lacks {at!r}, its value at {v!r}'

    # no true gap filled: within a few doubles of the exact set's image, by the unchanged all-exact code
    assert kernel.is_subset(result.cuts, _grown(_exact_image(name, base, a.cuts), 1)), where
    # none added: each piece's image lies in the result, and by itself has no gap the exact one lacks
    for p in kernel.pairs(a.cuts):
        image = _apply(name, base, M.from_cuts(p)).cuts
        assert kernel.is_subset(image, result.cuts), where
        assert kernel.is_subset(_grown(_exact_image(name, base, p), -1), image), where
    if name in functions.MONOTONE and name not in functions.EVEN:  # one-to-one
        assert len(result.cuts) <= len(inside), where


@pytest.mark.parametrize('name, base', CASES + OTHERS, ids=ids)
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_f_at_the_closed_ends_lies_in_f_of_the_pieces(name, base, data):
    a = data.draw(_mixed_sets(name, base))
    _check_closed_ends(name, base, a)


@pytest.mark.parametrize('name, base', CASES + OTHERS, ids=ids)
def test_f_at_the_closed_ends_of_the_examples(name, base):
    for a in (_piece(F(49, 5), 9.8), _piece(2.3, F(23, 10)), _piece(-1.5e-323, 0),
              _piece(0, 0.18367346938775508, False) | _piece(F(9, 49), 0.18367346938775622, False),
              _piece(0.3, F(3, 10)) | _piece(F(-3, 10), -0.3)):
        _check_closed_ends(name, base, a)


# THE ENDS, AGAINST MPFR

BITS = 6000


def _mpfr_value(name, base, x):
    """f(x) at 6000 bits as a Fraction, by gmpy2; None at an infinity"""
    gmpy2 = pytest.importorskip('gmpy2')
    ctx = gmpy2.context(precision=BITS, emax=gmpy2.get_emax_max(), emin=gmpy2.get_emin_min())
    with ctx:
        t = gmpy2.mpfr(gmpy2.mpq(F(x)))
        if name == 'acot':
            v = gmpy2.atan2(gmpy2.mpfr(1), t)
        elif name == 'acoth':
            v = gmpy2.atanh(1 / t) if t else gmpy2.nan()
        elif name == 'rootn':
            v = gmpy2.rootn(t, abs(base))
            v = v if base > 0 else 1 / v
        elif base is not None:
            v = gmpy2.log(t) / gmpy2.log(gmpy2.mpfr(gmpy2.mpq(F(base))))
        else:
            v = getattr(gmpy2, name)(t)
        if not gmpy2.is_finite(v):
            return None
        q = gmpy2.mpq(v)
        return F(int(q.numerator), int(q.denominator))


def _rational(name, base, x, v):
    """f(x) where it is rational, x exact and not 0, else None; `v` is f(x) at 6000 bits"""
    x = F(x)
    if v == 0:  # acos 1, log 1
        return v
    if name in ('exp2', 'exp10'):
        return F(int(name[3:])) ** int(x) if x.denominator == 1 else None
    n = {'sqrt': 2, 'cbrt': 3, 'rootn': base}.get(name)
    if n is not None:
        near = v.limit_denominator(10 ** 350)
        return near if near and near ** n == x else None
    if name in ('log', 'log2', 'log10', 'acosh') and (x == 1 or name in ('log2', 'log10') or base is not None):
        near = v.limit_denominator(10 ** 60)  # a ratio of two exponents, both short
        return near if abs(v - near) < F(1, 2 ** (BITS - 60)) else None
    return None


def _image(name, base, x, closed):
    """f at one end alone: `((low, closed), (high, closed), f(x))`; None where it is infinite"""
    v = _mpfr_value(name, base, x)
    if v is None:
        return None
    near = _rational(name, base, x, v)
    if isinstance(x, float):  # a rational value is itself: 6000 bits put log2(2**-1074) just past -1074
        r = elementary.round_rational(v, 0)
        return (r, closed), (r, closed), v if near is None else near
    if near is not None:
        return (near, closed), (near, closed), near
    return (elementary.round_rational(v, -1), False), (elementary.round_rational(v, 1), False), v


def _monotone_on(name, base, lo, hi):
    """by the arguments alone: no extremum or pole in [lo, hi]"""
    if name in functions.PERIODIC or name in functions.RECIPROCAL_TRIG:
        gmpy2 = pytest.importorskip('gmpy2')
        with gmpy2.context(precision=BITS):
            quarters = {int(gmpy2.floor(2 * gmpy2.mpfr(gmpy2.mpq(F(v))) / gmpy2.const_pi())) for v in (lo, hi)}
        return len(quarters) == 1 and 0 not in (lo, hi)
    return lo > 0 or hi < 0


def _check_ends(name, base, a):
    (lo, lo_closed, hi, hi_closed), = kernel.pieces(a.cuts)
    images = [_image(name, base, lo, lo_closed), _image(name, base, hi, hi_closed)]
    if None in images:  # an infinite value: a pole's own end
        return
    low, high = sorted(images, key=lambda image: image[2])
    start, end = low[0], high[1]
    if start[0] > end[0]:  # rounding crossed them
        start, end = end, start
    for closed, image in zip((lo_closed, hi_closed), images):
        if closed:
            start = min(start, image[0], key=lambda e: (e[0], not e[1]))
            end = max(end, image[1], key=lambda e: (e[0], e[1]))
    # D-175: an open end whose double is strictly between f at the two ends is in f of the piece
    start, end = ((e[0], e[1] or isinstance(e[0], float) and low[2] < e[0] < high[2]) for e in (start, end))
    nearest = {elementary.round_rational(image[2], 0) for image in images}
    if len(nearest) == 1 and isinstance(lo, float) != isinstance(hi, float):  # IV-104: held, as two float ends hold it
        start, end = ((e[0], e[1] or e[0] in nearest) for e in (start, end))
    if start[0] == end[0]:
        wanted = [(start[0], True, end[0], True)]
    else:
        wanted = [(*start, *end)]
    got = _apply(name, base, a)
    assert list(kernel.pieces(got.cuts)) == wanted, f'{name}[{base}] of {a!r}'
    if start[0] != end[0]:  # an exact end is a rational value's own number
        assert [isinstance(cut.value, float) for cut in got.cuts] == [isinstance(e[0], float) for e in (start, end)]


@pytest.mark.parametrize('name, base', CASES, ids=ids[:len(CASES)])
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_the_ends_of_one_piece_against_mpfr(name, base, data):
    a = data.draw(_mixed_pieces(name, base))
    assume(kernel.is_subset(a.cuts, functions.domain(name, base)) and _monotone_on(name, base, a.inf, a.sup))
    _check_ends(name, base, a)


@pytest.mark.parametrize('name, base, a', [
    ('sqrt', None, _piece(F(49, 5), 9.8)), ('sqrt', None, _piece(F(49, 5), 9.8, True, False)),
    ('log', 2, _piece(F(1, 10 ** 325), 5e-324, True, False)),
    ('atan', None, _piece(2.3, F(23, 10))), ('sec', None, _piece(F(9, 10), 0.9)),
    ('expm1', None, _piece(F(1, 10 ** 30), 1.0000000000000003e-30, False, True))])
def test_the_ends_of_the_examples_against_mpfr(name, base, a):
    _check_ends(name, base, a)


@pytest.mark.parametrize('side', [1, -1])
@pytest.mark.parametrize('name', ['sqrt', 'log', 'sec', 'exp'])
def test_where_a_rounding_gives_up(monkeypatch, name, side):
    """an f(q) too close to a double to round within the budget is one double wider: the piece still holds it"""
    d = {'sqrt': 1.5, 'log': 0.0, 'sec': 1.0, 'exp': 1.0}[name]
    q = {'sqrt': F(d) ** 2, 'log': F(1), 'sec': F(0), 'exp': F(0)}[name] + side * F(1, 2 ** 400)
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 0)
    monkeypatch.setattr(elementary, '_beyond', lambda *args: None)
    for x in (math.nextafter(float(q), INF), math.nextafter(float(q), -INF), float(q)):
        if x == q:  # a piece of one exact number
            continue
        a = _piece(*sorted((x, q)))
        assert _apply(name, None, M(q)).issubset(_apply(name, None, a)), (d, a)
        assert _apply(name, None, M(x)).issubset(_apply(name, None, a)), (d, a)


# WHAT DOES NOT CHANGE

def test_outward_keeps_its_ends():
    a = OutwardMultiInterval(F(49, 5), 9.8)
    assert str(a.sqrt()) == '(3.1304951684997055, 3.130495168499706)'
    assert str(OutwardMultiInterval(2.3, F(23, 10)).atan()) == '(1.1606689862534054, 1.1606689862534056)'


@pytest.mark.parametrize('a, calls', [
    (_piece(1, 2.0), 2), (_piece(1.5, 2), 2), (_piece(F(1, 10 ** 320), 1e-300), 2), (_piece(3.0, 10 ** 400), 2),
    (_piece(F(49, 5), 9.8), 3)])
def test_a_piece_with_ends_far_apart_costs_two_values(monkeypatch, a, calls):
    seen = []
    end = functions._Function.end
    monkeypatch.setattr(functions._Function, 'end', lambda self, *args: seen.append(args) or end(self, *args))
    a.atan()
    assert len(seen) == calls


@pytest.mark.parametrize('name, near', [('cos', 0), ('cos', 1), ('sin', 0.5), ('sin', -0.5)])
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_the_ends_of_a_piece_with_an_extremum_inside_against_mpfr(name, near, data):
    """IV-81: the end that is not the extremum's ±1 is the outer of the two ends' images; of two equal ones the closed one,
    then the exact one. the ends lie on both sides of `near` pi, at about the same distance"""
    reach = data.draw(st.one_of(st.floats(0.01, 1.5), st.integers(1, 150).map(lambda n: n / 100)))
    centre = F(near * math.pi)
    v = float(centre - F(reach))
    w = 2 * centre - F(v) + data.draw(st.sampled_from([0, F(1, 10 ** 30), F(-1, 10 ** 30), F(1, 10 ** 17), F(-1, 10 ** 17)]))
    w = w.limit_denominator(10 ** data.draw(st.sampled_from([2, 17, 60])))
    ends = [(v, data.draw(st.booleans())), (w, data.draw(st.booleans()))]
    assume(F(v) < centre < w)
    if data.draw(st.booleans()):
        ends = [(-w, ends[1][1]), (-v, ends[0][1])]
        centre = -centre
    a = M(ends[0][0], ends[1][0], start_closed=ends[0][1], end_closed=ends[1][1])
    images = [_image(name, None, *end) for end in ends]
    result = _apply(name, None, a)
    if _mpfr_value(name, None, centre) > 0:
        wanted = min((image[0] for image in images), key=lambda e: (e[0], not e[1], isinstance(e[0], float)))
        got, one = (result.inf, result.inf_closed), (result.sup, result.sup_closed)
        assert one == (1, True)
    else:
        wanted = max((image[1] for image in images), key=lambda e: (e[0], e[1], not isinstance(e[0], float)))
        got, one = (result.sup, result.sup_closed), (result.inf, result.inf_closed)
        assert one == (-1, True)
    values = [image[2] for image in images]
    if isinstance(wanted[0], float):  # D-175: in (min f, 1], or [-1, max f)
        past = min(values) < wanted[0] if got[0] == result.inf else wanted[0] < max(values)
        wanted = wanted[0], wanted[1] or past
    assert repr(got) == repr(wanted), f'{name} of {a!r}'
