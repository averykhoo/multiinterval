"""
detect first: the answers of IV-46 wave 2 that need no ziv loop (2026-12-08)

an exact argument so close to 0 (or to 1, for the logs) that the value rounds like a value just past a double used to
need a ziv loop (and, past a long enough argument, minutes). now the rounding is decided at once, before the backend and
before ziv, by exact comparisons (`elementary._beyond`), and the reverse trig ends of a huge k and a k of 0 are answered
or delegated (`rounded_inverse_trig`, `rounded_angle`). the answer is the one the slow path gives, only sooner: the
references here are `_ziv(_enclose)` itself, arb, and gmpy2. the residual of a periodic argument near a zero, a pole or an
extremum (plan 2.2), left out of wave 2 as no faster than the retry loop, is wave 3b's: looked at only once ziv is
unsettled at p = 256, it answers where that loop could not (a pole past `_MAX_PRECISION`) or gave up (a zero past the budget)

* C-TINY: every row's names at, just inside and just outside its threshold, in the three directions, equal the reference
  and (inside) run no ziv loop
* C-TRIG: `|k| >= 2**1026` overflows by k's sign; k = 0 and m = 0 equal the old enclosure path
* each former stall in one subprocess under a time bound
* C-RES: the residual's answers, each name at a zero, a pole and an extremum of several quarters, against arb, with no
  ziv iteration past the residual where the side is decided; never looked at by an ordinary call
"""
import json
import math
import random
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

from multiinterval import backend
from multiinterval import elementary
from multiinterval.rounding import DOWN
from multiinterval.rounding import MAX
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP

ROOT = Path(__file__).resolve().parent.parent
flint = pytest.importorskip('flint')  # the oracle for the sign table; the subprocess builds its arguments with it

DIRS = (DOWN, NEAREST, UP)
LEAST = math.ulp(0.0)
_ziv = elementary._ziv  # the reference below calls it by this name, whatever a test patches into the module


@pytest.fixture(autouse=True)
def _flint_precision():
    """the tests here set flint's global precision; put it back so no other test in the worker inherits it"""
    prec = flint.ctx.prec
    yield
    flint.ctx.prec = prec


def _ref(name, x, direction, base=None) -> float:
    """the slow path itself: ziv over the enclosure, with none of the shortcuts"""
    return _ziv(lambda p: elementary._enclose(name, Fraction(x), p, base), direction)


def _same(a: float, b: float) -> bool:
    return a.hex() == b.hex()  # the sign of a zero too


class _NoZiv(Exception):
    pass


def _check(monkeypatch, name, x, base=None, inside=False):
    """rounded == the reference in each direction; for a point `inside` a threshold, with no ziv loop at all"""
    want = [_ref(name, x, d, base) for d in DIRS]
    with monkeypatch.context() as m:
        if inside:
            def refuse(*args, **kwargs):
                raise _NoZiv((name, x, base))
            m.setattr(elementary, '_ziv', refuse)
        got = [elementary.rounded(name, x, d, base) for d in DIRS]
    assert all(_same(g, w) for g, w in zip(got, want)), (name, x, base, got, want)


def _pow2(e: int) -> Fraction:
    return Fraction(1, 2 ** e)


def _points(e: int, inner: int, outer: int):
    """
    +-x for x in: 2**-e, just under and over it (1 -+ 2**-40), a power of 3 just under it (1/3**j below 2**-e), and the
    outside probes `outer` bits above the threshold's size down to 0 (cheap for the reference)
    returns (inside, outside)
    """
    j = int(e / math.log2(3)) + 1  # 3**j > 2**e
    inside, outside = [], []
    for s in (1, -1):
        inside += [s * _pow2(e), s * _pow2(e) * (1 - _pow2(40)), s * Fraction(1, 3 ** j), s * Fraction(2, 3 ** j + 1) * _pow2(0), s * _pow2(e + inner)]
        outside += [s * _pow2(e) * (1 + _pow2(40)), s * _pow2(e - 1), s * _pow2(e - outer), s * Fraction(1, 3 ** (j - 2))]
    return [x for x in inside if abs(x) <= _pow2(e)], outside


# C-TINY

_T0 = ('sin', 'tan', 'sinh', 'tanh', 'asin', 'atan', 'asinh', 'atanh', 'expm1', 'log1p')


@pytest.mark.parametrize('name', _T0)
def test_a_tiny_value_at_a_tiny_argument(monkeypatch, name):
    inside, outside = _points(1077, 30, 6)
    for x in inside:
        _check(monkeypatch, name, x, inside=True)
    for x in outside:
        _check(monkeypatch, name, x)


@pytest.mark.parametrize('name', elementary.POLE_AT_ZERO)
def test_a_pole_at_zero_overflows_on_its_side(monkeypatch, name):
    inside, outside = _points(1025, 30, 20)
    for x in inside:
        _check(monkeypatch, name, x, inside=True)
    for x in outside:
        _check(monkeypatch, name, x)


@pytest.mark.parametrize('name', ('cosh', 'sec', 'cos', 'sech', 'exp', 'exp2', 'exp10'))
def test_a_value_just_off_1_at_a_tiny_argument(monkeypatch, name):
    inside, outside = _points(60, 30, 8)
    for x in inside:
        _check(monkeypatch, name, x, inside=True)
    for x in outside:
        _check(monkeypatch, name, x)


@pytest.mark.parametrize('name, base', [('log', None), ('log2', None), ('log10', None), ('log', Fraction(2)), ('log', Fraction(10)),
                                        ('log', Fraction(1, 2)), ('log', Fraction(3)), ('log', 1 + _pow2(10)),
                                        ('log', Fraction(5, 7)), ('log', 1 + _pow2(300))])
def test_the_logs_near_1(monkeypatch, name, base):
    """log of x within 2**-1080 of 1, and (the base's ln as a divisor) its own cut-off: the base 1 + 2**-300 is never inside here"""
    slow = base in (1 + _pow2(10), 1 + _pow2(300))  # ln b is 2**-10 or 2**-300: the row needs |x - 1| that much smaller
    for s in (1, -1):
        for e in (1080, 1090, 1079, 1075, 1000):
            x = 1 + s * _pow2(e)
            inside = e >= 1080 and not slow or (e >= 1090 and base == 1 + _pow2(10))
            _check(monkeypatch, name, x, base, inside=inside)
        x = 1 + s * Fraction(1, 3 ** 682)
        _check(monkeypatch, name, x, base, inside=not slow)


def test_a_base_near_1_is_not_taken_as_tiny():
    """the base 1 + 2**-300 makes log(1 + 2**-1080) about 2**-780: not tiny, and the row must not say so"""
    base = 1 + _pow2(300)
    x = 1 + _pow2(1080)
    assert elementary._beyond('log', x, base) is None
    assert elementary._beyond('log', x, None) == 'above 0'
    assert elementary._beyond('log', x, Fraction(1, 2)) == 'below 0'  # a base below 1 flips the side
    assert elementary._beyond('log', 1 - _pow2(1080), Fraction(1, 2)) == 'above 0'


def test_acos_and_acosh_near_1(monkeypatch):
    for e in (2160, 2200, 2161):
        _check(monkeypatch, 'acos', 1 - _pow2(e), inside=True)
        _check(monkeypatch, 'acosh', 1 + _pow2(e), inside=True)
    _check(monkeypatch, 'acos', 1 - Fraction(1, 3 ** 1363), inside=True)  # 3**1363 > 2**2160
    for e in (2159, 2150, 2100, 1500):
        _check(monkeypatch, 'acos', 1 - _pow2(e))
        _check(monkeypatch, 'acosh', 1 + _pow2(e))


_PLACES = {
    ('sin', 1077): 'above 0', ('csc', 1025): 'overflow', ('cos', 60): 'below 1', ('sec', 60): 'above 1',
    ('log2', 1080): 'above 0', ('acos', 2160): 'above 0',
}


@pytest.mark.parametrize('name, e', list(_PLACES))
def test_a_threshold_is_where_it_says(name, e):
    """one step past each power of two, exactly: 2**-e answers, the next bit up does not (an exact Fraction compare, no float)"""
    if name in ('log2', 'acos'):
        x = (1 + _pow2(e)) if name == 'log2' else 1 - _pow2(e)
        beyond = (1 + _pow2(e - 1)) if name == 'log2' else 1 - _pow2(e - 1)
    else:
        x, beyond = _pow2(e), _pow2(e - 1)
    assert elementary._beyond(name, x, None) == _PLACES[name, e]
    assert elementary._beyond(name, x * (1 + _pow2(60)), None) is None
    assert elementary._beyond(name, beyond, None) is None


@pytest.mark.parametrize('name', ('sin', 'tan', 'csc', 'cos', 'exp', 'log', 'atan'))
def test_the_dyadic_rows_agree_across_backends(name):
    """gmpy2 and the pure path give the same double at points the rows answer (the rows run before the backend)"""
    pytest.importorskip('gmpy2')
    xs = [s * _pow2(e) for s in (1, -1) for e in (1077, 1100, 60, 1025, 1500)]
    if name == 'log':
        xs = [1 + s * _pow2(e) for s in (1, -1) for e in (1080, 1200, 2000)]
    for x in xs:
        if name == 'csc' and x == 0:
            continue
        for d in DIRS:
            with backend._use('python'):
                a = elementary.rounded(name, x, d)
            with backend._use('gmpy2'):
                b = elementary.rounded(name, x, d)
            assert _same(a, b), (name, x, d, a, b)


def test_random_arguments_near_the_thresholds_equal_the_reference(monkeypatch):
    rng = random.Random(20261208)
    for _ in range(60):
        name = rng.choice(_T0 + elementary.POLE_AT_ZERO + ('cos', 'sech', 'cosh', 'sec', 'exp', 'exp2', 'exp10'))
        e = {'cos': 60, 'sech': 60, 'cosh': 60, 'sec': 60, 'exp': 60, 'exp2': 60, 'exp10': 60}.get(
            name, 1025 if name in elementary.POLE_AT_ZERO else 1077)
        x = Fraction(rng.randint(1, 2 ** 40), 2 ** rng.randint(30, 60)) * _pow2(e - 30) * rng.choice((1, -1))
        if x != 0:
            _check(monkeypatch, name, x)


# C-TRIG

def _expected(kind: str, positive: bool, direction: int) -> float:
    """the doubles of a value just past 0 (`zero`) or past the float range (`pole`) on one side"""
    if kind == 'zero':
        return {DOWN: 0.0, NEAREST: 0.0, UP: LEAST}[direction] if positive else {DOWN: -LEAST, NEAREST: 0.0, UP: 0.0}[direction]
    return {DOWN: MAX, NEAREST: math.inf, UP: math.inf}[direction] if positive else {DOWN: -math.inf, NEAREST: -math.inf, UP: -MAX}[direction]


def _arb(q) -> 'flint.arb':
    q = Fraction(q)
    return flint.arb(flint.fmpq(q.numerator, q.denominator))


_BIG_K = 1 << 1026


@pytest.mark.parametrize('name, v', [('asin', Fraction(1, 3)), ('acos', Fraction(-1, 2)), ('atan', Fraction(7)), ('atan', math.inf),
                                     ('acos', Fraction(-1)), ('asin', Fraction(1))])
def test_a_huge_k_overflows_by_its_sign(monkeypatch, name, v):
    def refuse(*args, **kwargs):
        raise _NoZiv(name)
    monkeypatch.setattr(elementary, '_ziv', refuse)
    # acos(-1) is pi, folded into k as k + sign: start one higher there so the folded k is still at the cut
    for k in ((_BIG_K + 1, _BIG_K + 7, 10 ** 400, 1 << 400000) if (name, v) == ('acos', -1) else (_BIG_K, _BIG_K + 7, 10 ** 400, 1 << 400000)):
        for sign in (1, -1):
            for kk, positive in ((k, True), (-k, False)):
                for d in DIRS:
                    got = elementary.rounded_inverse_trig(name, v, sign, kk, d)
                    assert got == _expected('pole', positive, d), (name, v, sign, kk, d, got)


def test_a_k_below_the_cut_is_computed():
    """k = 2**1020 + 1 is far under the cut: the value is finite, and the three directions round pi k"""
    k = (1 << 1020) + 1
    flint.ctx.prec = 1300
    want = _arb(k) * flint.arb.pi()
    lo, hi = elementary.rounded_inverse_trig('atan', Fraction(0), 1, k, DOWN), elementary.rounded_inverse_trig('atan', Fraction(0), 1, k, UP)
    assert math.isfinite(hi) and lo <= float(want.mid()) <= hi and math.nextafter(lo, math.inf) == hi
    lo = elementary.rounded_inverse_trig('asin', Fraction(1, 3), 1, 1 << 1022, DOWN)
    assert math.isfinite(lo) and lo > 1e307  # 2**1022 pi is past 2**1023, under the cut and still a finite double: computed
    assert elementary.rounded_inverse_trig('asin', Fraction(1, 3), 1, 1 << 1023, UP) == math.inf  # 2**1023 pi > MAX: the ziv loop says so


def _old_inverse(name, v, sign, direction):
    """k = 0 as it was: ziv over `sign * f(v)`'s enclosure (what `rounded_inverse_trig` did itself)"""
    def enclose(p):
        lo, hi = elementary._inverse_enclosure(name, Fraction(v), p + 4)
        return (lo, hi) if sign > 0 else (-hi, -lo)
    return _ziv(enclose, direction)


def test_k_0_is_delegated_to_rounded(monkeypatch):
    rng = random.Random(7)
    cases = []
    for _ in range(80):
        name = rng.choice(('asin', 'acos', 'atan'))
        e = rng.choice((1, 3, 30, 60, 1070, 1090))
        v = Fraction(rng.randint(1, 2 ** 20), 2 ** (e + rng.randint(0, 20))) * rng.choice((1, -1))
        if name != 'atan' and rng.random() < .3:
            v = rng.choice((Fraction(1, 3), Fraction(-2, 5), 1 - _pow2(100), -1 + _pow2(100), Fraction(1, 2)))
        if name != 'atan' and abs(v) > 1:
            continue
        if name == 'acos' and abs(v) <= _pow2(100):
            v = Fraction(1, 7)
        cases.append((name, v))
    for name, v in cases:
        if elementary.exact(name, v) is not None:
            continue
        for sign in (1, -1):
            for d in DIRS:
                got = elementary.rounded_inverse_trig(name, v, sign, 0, d)
                assert _same(got, _old_inverse(name, v, sign, d)) or got == _old_inverse(name, v, sign, d) == 0, (name, v, sign, d)
    # and a tiny one runs no ziv at all
    with monkeypatch.context() as m:
        m.setattr(elementary, '_ziv', lambda *a, **kw: (_ for _ in ()).throw(_NoZiv()))
        for name in ('asin', 'atan'):
            assert elementary.rounded_inverse_trig(name, _pow2(1100000), 1, 0, UP) == LEAST
            assert elementary.rounded_inverse_trig(name, _pow2(1100000), -1, 0, DOWN) == -LEAST
        assert elementary.rounded_inverse_trig('acos', 1 - _pow2(400000), -1, 0, DOWN) == -LEAST


def test_m_0_is_delegated_to_rounded(monkeypatch):
    rng = random.Random(11)
    for _ in range(60):
        e = rng.choice((1, 5, 60, 1070, 1090))
        q = Fraction(rng.randint(1, 2 ** 30), 2 ** (e + rng.randint(0, 30))) * rng.choice((1, -1))
        for d in DIRS:
            old = _ziv(lambda p: elementary._fractions(elementary._atan_rational(q, p), p), d)
            assert _same(elementary.rounded_angle(q, 0, d), old) or elementary.rounded_angle(q, 0, d) == old == 0, (q, d)
    with monkeypatch.context() as m:
        m.setattr(elementary, '_ziv', lambda *a, **kw: (_ for _ in ()).throw(_NoZiv()))
        assert elementary.rounded_angle(_pow2(1000000), 0, UP) == LEAST



# C-RES: THE RESIDUAL OF A PERIODIC ARGUMENT (plan 2.2, wave 3b). x = floor(m2 pi/2 2**k) / 2**k, and the next dyadic up:
# the value within about 2**-k of a zero, a pole or an extremum of each name, by m2 mod 4

def _near_quarter(m2: int, k: int, side: int) -> Fraction:
    flint.ctx.prec = k + 80
    n = int((flint.arb.pi() * m2 / 2 * 2 ** k).floor().unique_fmpz())
    return Fraction(n + side, 2 ** k)


def _enclosed_at(monkeypatch):
    """the precisions `_enclose` is called at, from here on"""
    seen = []
    real = elementary._enclose

    def spy(name, x, p, base=None):
        seen.append(p)
        return real(name, x, p, base)
    monkeypatch.setattr(elementary, '_enclose', spy)
    return seen


@pytest.mark.parametrize('name', elementary._PERIODIC)
def test_the_residual_against_arb(monkeypatch, name):
    """
    pure, every quarter (m2 mod 4) on both sides, at k on both sides of each row's threshold (60 for an extremum, 1026 for
    a pole, 1077 for a zero) and far past them: the three doubles equal arb's. at k = 3000 the residual decides each, so
    ziv never runs past its second iteration. and the residual asked directly (no meter) gives arb's doubles wherever it
    decides, so each row's threshold holds where ziv would have settled before p = 256 as well
    """
    monkeypatch.setattr(backend, 'fast', None)
    seen = _enclosed_at(monkeypatch)
    for k in (25, 59, 61, 1020, 1024, 1027, 1070, 1074, 1076, 1078, 3000):
        for m2 in (-6, -3, -1, 1, 2, 4, 15):
            for side in (0, 1):
                x = _near_quarter(m2, k, side)
                seen.clear()
                _agree(name, x)
                if k == 3000:
                    assert max(seen, default=0) <= 128, (name, m2, side, seen)
                want = _oracle(name, x)
                for i, d in enumerate(DIRS):  # the residual asked directly, wherever ziv would have settled first
                    try:
                        elementary._residual(name, x, d)
                    except elementary._Resolved as resolved:
                        assert _same(elementary._round_outside(resolved.where, d), want[i]), (name, m2, k, side, d)


def test_a_pole_past_the_precision_limit_is_answered(monkeypatch):
    """
    near a pole every iteration of the old loop was a `_Retry` until p passed the distance; at 2**-3000 with the guard
    patched to 2048 bits it raises, as tan at 2**-4300000 did at the real one. the residual answers it, as arb does
    """
    monkeypatch.setattr(backend, 'fast', None)
    monkeypatch.setattr(elementary, '_MAX_PRECISION', 2048)
    for name, m2 in (('tan', 1), ('tan', -3), ('sec', 1), ('cot', 2), ('csc', -2)):
        for side in (0, 1):
            x = _near_quarter(m2, 3000, side)
            with pytest.raises(ArithmeticError, match='an exact case was missed'):
                _ref(name, x, DOWN)
            _agree(name, x)


def test_an_ordinary_call_never_looks_at_the_residual(monkeypatch):
    """the residual costs an ordinary call nothing: it is looked at only once ziv is unsettled at p = 256"""
    monkeypatch.setattr(backend, 'fast', None)
    looked = []
    monkeypatch.setattr(elementary, '_residual', lambda *args: looked.append(args))
    for name in elementary._PERIODIC:
        for n in range(1, 200, 7):
            for x in (Fraction(n, 7), Fraction(n * 10 ** 6 + 1, 3)):
                for d in DIRS:
                    elementary.rounded(name, x, d)
    assert looked == []
    elementary.rounded('sin', _near_quarter(2, 1000, 0), DOWN)
    assert len(looked) == 1  # and a slow one does, once

# THE FORMER STALLS: one subprocess each, under a time bound

_PRELUDE = ('import sys, json, time, warnings\nsys.set_int_max_str_digits(0)\nwarnings.simplefilter("ignore")\nfrom fractions import Fraction\n'
            'from multiinterval import elementary\nfrom multiinterval.rounding import DOWN, NEAREST, UP\n')

_SMALL_NAMES = ['sin', 'tan', 'sinh', 'tanh', 'asin', 'atan', 'asinh', 'atanh', 'expm1', 'log1p', 'csc', 'cot', 'csch', 'coth',
                'cosh', 'sec', 'cos', 'sech', 'exp', 'exp2', 'exp10']
_TINY_CODE = _PRELUDE + '''
rows = []
for x in (Fraction(1, 2 ** 200000), -Fraction(1, 2 ** 200000), Fraction(1, 3 ** 130000), -Fraction(1, 3 ** 130000)):
    for name in %r:
        t = time.time()
        got = [elementary.rounded(name, x, d) for d in (DOWN, NEAREST, UP)]
        rows.append([name, 1 if x > 0 else -1, got, time.time() - t])
near_one = []
for x in (1 + Fraction(1, 2 ** 200000), 1 - Fraction(1, 2 ** 200000)):
    for name, base in (('log', None), ('log2', None), ('log10', None), ('log', Fraction(3)), ('log', Fraction(1, 2))):
        t = time.time()
        near_one.append([name, ('1/2' if base == Fraction(1, 2) else None), 1 if x > 1 else -1, [elementary.rounded(name, x, d, base) for d in (DOWN, NEAREST, UP)], time.time() - t])
for name, x in (('acos', 1 - Fraction(1, 2 ** 400000)), ('acosh', 1 + Fraction(1, 2 ** 400000))):
    t = time.time()
    near_one.append([name, None, 1, [elementary.rounded(name, x, d) for d in (DOWN, NEAREST, UP)], time.time() - t])
t = time.time()
ang = [elementary.rounded_angle(Fraction(1, 2 ** 1000000), 0, UP), elementary.rounded_inverse_trig('atan', Fraction(1, 2 ** 1000000), 1, 0, UP),
       elementary.rounded_inverse_trig('asin', Fraction(1, 3), 1, 1 << 332000, UP), elementary.rounded_inverse_trig('acos', Fraction(1, 3), -1, -(10 ** 100000), DOWN)]
print(json.dumps([rows, near_one, ang, time.time() - t]))
''' % (_SMALL_NAMES,)

_REVERSE_CODE = _PRELUDE + '''
from multiinterval import MultiInterval as M, sin_rev
t = time.time()
out = sin_rev(M(Fraction(1, 2), 1), M(0, 10 ** 100000))
print(json.dumps([len(out.intervals) if hasattr(out, "intervals") else 1, time.time() - t]))
'''


def _run(code: str, bound: float):
    r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


# the bounds are the time of one call (`elapsed`), measured inside: each was 36 s or more before (2026-12-08), and is milliseconds now
_ONE_CALL = 3.0


def test_a_tiny_argument_returns_at_once_for_every_name():
    rows, near_one, ang, total = _run(_TINY_CODE, 60)
    for name, sign, got, elapsed in rows:
        assert elapsed < _ONE_CALL, (name, sign, elapsed)
        positive = sign > 0
        if name in ('csc', 'cot', 'csch', 'coth'):
            want = [_expected('pole', positive, d) for d in DIRS]
        elif name in ('cosh', 'sec'):
            want = [1.0, 1.0, math.nextafter(1.0, 2.0)]
        elif name in ('cos', 'sech'):
            want = [math.nextafter(1.0, 0.0), 1.0, 1.0]
        elif name in ('exp', 'exp2', 'exp10'):
            want = [1.0, 1.0, math.nextafter(1.0, 2.0)] if positive else [math.nextafter(1.0, 0.0), 1.0, 1.0]
        else:
            want = [_expected('zero', positive, d) for d in DIRS]
        assert got == want, (name, sign, got, want)
    for name, base, side, got, elapsed in near_one:
        assert elapsed < _ONE_CALL, (name, side, elapsed)
        if base == '1/2':  # a base below 1 flips the side
            side = -side
        assert got == [_expected('zero', side > 0, d) for d in DIRS], (name, base, side, got)
    assert ang[:3] == [LEAST, LEAST, math.inf] and ang[3] == -math.inf and total < 2.0  # the last: -10**100000 pi - acos(1/3), rounded down


_LONG_DENOMINATOR_CODE = _PRELUDE + '''
import flint
flint.ctx.prec = 3100
n = int((flint.arb.pi() * 2 ** 3000).floor().unique_fmpz())
elementary.backend.fast = None

def calibrate():
    # a fixed bit of bigint work (about 15 ms on an idle laptop), timed just before each row so that it
    # feels the same machine load the row does; the best of three
    best = 1e9
    for _ in range(3):
        t = time.perf_counter()
        v = 3 ** 4000
        for _ in range(600):
            w = v * v
        best = min(best, time.perf_counter() - t)
    return best


rows = []
for name, e in (('tan', 20), ('tan', 21), ('sin', 22)):
    x = Fraction(n, 2 ** 3000) + Fraction(1, 2 ** (1 << e))
    cal = calibrate()
    t = time.perf_counter()
    got = elementary.rounded(name, x, DOWN)
    rows.append([name, e, got, time.perf_counter() - t, cal])
print(json.dumps(rows))
'''


def test_a_long_denominator_near_a_zero_costs_what_r_needs():
    """
    x a hair (2**-2**e) off a 3000-bit approximation of pi: |r| about 2**-3000, the denominator 2**20 to 2**22 bits. the
    residual's precision doubles to about 4564 bits; it once jumped to the denominator's length (1.7 s, 8 s, 34 s, where
    the old ziv loop took 0.02 s, 0.05 s, 0.1 s; 2026-12-09). tan below its zero, sin above it, DOWN

    the bound is relative to the machine (IV-61, PROVISIONAL): a row may cost at most 15 times a fixed bigint workload timed
    in the same process just before it (`calibrate`), and never less than 0.5 s. a loaded machine slows both, so load no
    longer fails it (a fixed 0.5 s did, at 0.57 s, under a fuzz run); the regression was 85 to 340 times what the rows cost
    (1.7 s, 8 s, 34 s against 0.02 s to 0.1 s), far past 15 times a calibration of the same order as a row
    """
    rows = _run(_LONG_DENOMINATOR_CODE, 60)
    assert [(name, e, got) for name, e, got, *_ in rows] == [('tan', 20, -LEAST), ('tan', 21, -LEAST), ('sin', 22, 0.0)]
    for name, e, _, elapsed, cal in rows:
        assert elapsed < max(0.5, 15 * cal), (name, e, elapsed, cal)

def test_sin_rev_over_a_huge_exact_range_returns():
    out = _run(_REVERSE_CODE, 60)
    assert out[1] < 30, out  # more than 60 s before


# INDEPENDENT ORACLES: every row's answer against arb (python-flint) and against MPFR's directed rounding (gmpy2), never
# against the library's own slow path. at points on both sides of each threshold (2**-e for e past it by a few and by a lot),
# both signs, three directions. the library is asked for `elementary.rounded`, so the rows run first (and, on the gmpy2
# backend, whatever the rows leave goes to MPFR); the oracle rounds a rational enclosure itself (`_dbl`)

_ARB_PLAIN = ('sin', 'tan', 'sinh', 'tanh', 'asin', 'atan', 'asinh', 'atanh', 'expm1', 'log1p', 'csc', 'cot', 'csch', 'coth',
              'cosh', 'sec', 'cos', 'sech', 'exp', 'acos', 'acosh')


def _dbl(q: Fraction, direction: int) -> float:
    """a rational rounded to a double, by exact comparison, with the library's zero convention (+0.0, never -0.0)"""
    try:
        f = float(q)  # the nearest double (an int division, correctly rounded)
    except OverflowError:
        f = math.inf if q > 0 else -math.inf
    if math.isinf(f):
        return (MAX if direction == DOWN else f) if f > 0 else (-MAX if direction == UP else f)
    if direction == DOWN and Fraction(f) > q:
        f = math.nextafter(f, -math.inf)
    elif direction == UP and Fraction(f) < q:
        f = math.nextafter(f, math.inf)
    return f + 0.0


def _bounds(ball) -> tuple:
    """the exact rational ends of an arb ball"""
    out = []
    for end in (ball.lower(), ball.upper()):
        man, exp = end.man_exp()
        out.append(Fraction(int(man)) * Fraction(2) ** int(exp))
    return tuple(out)


def _arb_value(name, X, base):
    if name in _ARB_PLAIN:
        return getattr(X, name)()
    ln2, ln10 = flint.arb(2).log(), flint.arb(10).log()
    if name == 'exp2':
        return (X * ln2).exp()
    if name == 'exp10':
        return (X * ln10).exp()
    if name == 'log':
        return X.log() if base is None else X.log() / _arb(base).log()
    return X.log() / (ln2 if name == 'log2' else ln10)


def _settled(lo_hi_of, bits=4096, cap=1 << 17):
    """double the working precision until the enclosure's ends round to one double in each direction: the three doubles"""
    while bits <= cap:
        flint.ctx.prec = bits
        lo, hi = lo_hi_of()
        got = tuple(_dbl(lo, d) for d in DIRS)
        if got == tuple(_dbl(hi, d) for d in DIRS):
            return got
        bits *= 2
    raise AssertionError('the oracle never settled')


def _oracle(name, x, base=None) -> tuple:
    return _settled(lambda: _bounds(_arb_value(name, _arb(x), base)))


def _agree(name, x, base=None, rounded=None):
    want = _oracle(name, x, base)
    got = tuple(elementary.rounded(name, x, d, base) for d in DIRS)
    assert all(_same(g, w) for g, w in zip(got, want)), (name, base, x if abs(x.numerator) < 1 << 64 else float(x), got, want)


def _scan(name, es, base=None, around=0):
    """+-2**-e (or 1 +- 2**-e, `around` = 1), and +- 3**-j just under 2**-e, for each e"""
    for e in es:
        j = int(e / math.log2(3)) + 1
        for s in (1, -1):
            for x in (s * _pow2(e), s * _pow2(e) * (1 + _pow2(40)), s * Fraction(1, 3 ** j), s * Fraction(1, 3 ** (j - 1))):
                _agree(name, around + x, base)


def test_the_oracle_itself_rounds_right():
    """the oracle is believed only if it can be seen to be right, and wrong: known doubles, and a ball that straddles one"""
    third = _dbl(Fraction(1, 3), NEAREST)
    assert third == 1 / 3 and _dbl(Fraction(1, 3), DOWN) == third and _dbl(Fraction(1, 3), UP) == math.nextafter(third, 1.0)
    assert _dbl(Fraction(1, 2 ** 1100), UP) == LEAST and _dbl(Fraction(-1, 2 ** 1100), DOWN) == -LEAST
    assert _dbl(Fraction(-1, 2 ** 1100), UP) == 0.0 and math.copysign(1, _dbl(Fraction(-1, 2 ** 1100), NEAREST)) == 1
    assert _dbl(Fraction(2) ** 1024, DOWN) == MAX and _dbl(Fraction(2) ** 1024, NEAREST) == math.inf
    assert _dbl(-Fraction(2) ** 1030, UP) == -MAX and _dbl(Fraction(2) ** 1023, NEAREST) == 2.0 ** 1023
    assert _oracle('exp', _pow2(1000)) == (1.0, 1.0, math.nextafter(1.0, 2.0))
    assert _oracle('cos', _pow2(200)) == (math.nextafter(1.0, 0.0), 1.0, 1.0)
    assert _oracle('log', 1 - _pow2(1080), Fraction(1, 2)) == (0.0, 0.0, LEAST)


@pytest.mark.parametrize('name', _T0)
def test_oracle_the_tiny_value_rows(name):
    _scan(name, (1070, 1073, 1074, 1075, 1076, 1077, 1078, 1079, 1100, 1500, 20000))


@pytest.mark.parametrize('name', elementary.POLE_AT_ZERO)
def test_oracle_the_pole_rows(name):
    _scan(name, (1018, 1020, 1022, 1023, 1024, 1025, 1026, 1027, 1030, 1100, 20000))


@pytest.mark.parametrize('name', ('cosh', 'sec', 'cos', 'sech', 'exp', 'exp2', 'exp10'))
def test_oracle_the_just_off_1_rows(name):
    """including 2**-200 and 2**-1000, which no backend sees any more (test_backend's HARD points moved here)"""
    _scan(name, (20, 24, 25, 26, 27, 28, 40, 50, 52, 53, 54, 55, 57, 58, 59, 60, 61, 62, 64, 100, 200, 1000, 1500, 20000))


_BASES = (None, Fraction(2), Fraction(10), Fraction(3), Fraction(1, 2), Fraction(5, 7), Fraction(1, 10), 1 + _pow2(8), 1 - _pow2(8),
          1 + _pow2(20), 1 + _pow2(300))
_LOG_ES = (1060, 1070, 1074, 1075, 1076, 1077, 1078, 1079, 1080, 1081, 1083, 1085, 1086, 1087, 1090, 1095, 1096, 1097, 1098, 1100, 1110, 1200,
           1370, 1375, 1376, 1377, 1378, 1380, 1400, 2000)


@pytest.mark.parametrize('name, base', [(n, None) for n in ('log', 'log2', 'log10')] + [('log', b) for b in _BASES[1:]])
def test_oracle_the_logs_near_1(name, base):
    """bases above and below 1, and three near 1 (the base's ln is the divisor: the row's cut-off moves with it)"""
    _scan(name, _LOG_ES, base, around=1)


@pytest.mark.parametrize('name, side', [('acos', -1), ('acosh', 1)])
def test_oracle_acos_and_acosh_near_1(name, side):
    for e in tuple(range(2140, 2170)) + (2200, 2400, 3000):
        j = int(e / math.log2(3)) + 1
        for x in (_pow2(e), _pow2(e) * (1 + _pow2(40)), Fraction(1, 3 ** j), Fraction(1, 3 ** (j - 1))):
            _agree(name, 1 + side * x if side > 0 else 1 - x)


# the inverse trig and the angle

_V = [('asin', Fraction(1, 3)), ('acos', Fraction(-1, 2)), ('atan', Fraction(7)), ('atan', math.inf), ('acos', Fraction(-1)),
      ('asin', Fraction(1)), ('acos', Fraction(1)), ('asin', Fraction(0)), ('atan', Fraction(0))]
_KS = (1 << 1022, (1 << 1022) + 1, (1 << 1023) - 1, 1 << 1023, 1 << 1024, 1 << 1025, (1 << 1026) - 1, 1 << 1026, (1 << 1026) + 1,
       1 << 1027, 10 ** 400, 1 << 20000)


def _f(name, v):
    X = flint.arb.pi() / 2 if (name == 'atan' and v == math.inf) else _arb(v)
    return X if (name == 'atan' and v == math.inf) else getattr(X, name)()


@pytest.mark.parametrize('name, v', _V)
def test_oracle_a_k_around_the_cut(name, v):
    """k pi + sign f(v), k from 2**1022 (finite) to far past 2**1026 (the cut), both signs of k and of f(v)"""
    for k in _KS:
        for kk in (k, -k):
            for sign in (1, -1):
                want = _settled(lambda: _bounds(flint.arb.pi() * kk + sign * _f(name, v)), bits=max(4096, abs(kk).bit_length() + 512))
                got = tuple(elementary.rounded_inverse_trig(name, v, sign, kk, d) for d in DIRS)
                assert all(_same(g, w) for g, w in zip(got, want)), (name, v, sign, k.bit_length(), kk > 0, got, want)


@pytest.mark.parametrize('name', ('asin', 'acos', 'atan'))
def test_oracle_k_0(name):
    """k = 0 delegates to `rounded` (sign * f(v), the directions swapped for a minus): tiny, ordinary, near the ends"""
    vs = [Fraction(1, 3), Fraction(-2, 5), Fraction(1, 7)]
    vs += [s * _pow2(e) for s in (1, -1) for e in (1070, 1074, 1075, 1076, 1077, 1078, 1100, 20000)]
    if name == 'atan':
        vs += [Fraction(10) ** 30, -Fraction(10) ** 30, Fraction(2) ** 1100, -Fraction(2) ** 1100]
    else:
        vs += [s * (1 - _pow2(e)) for s in (1, -1) for e in (2, 60, 1000, 2159, 2160, 2200)]
    for v in vs:
        for sign in (1, -1):
            if name == 'acos' and abs(v) == 1:
                continue
            want = _settled(lambda: tuple(sorted(sign * b for b in _bounds(_f(name, v)))))
            got = tuple(elementary.rounded_inverse_trig(name, v, sign, 0, d) for d in DIRS)
            # a negation swaps the directions: the oracle ran sign * f's enclosure, so its three are already (DOWN, NEAREST, UP) of it
            assert all(_same(g, w) for g, w in zip(got, want)), (name, v if abs(v.numerator) < 1 << 64 else float(v), sign, got, want)
    for sign in (1, -1):  # atan(+-inf) = +-pi/2 at k = 0
        want = _settled(lambda: tuple(sorted(sign * b for b in _bounds(flint.arb.pi() / 2)))) if name == 'atan' else None
        if name == 'atan':
            got = tuple(elementary.rounded_inverse_trig('atan', math.inf, sign, 0, d) for d in DIRS)
            assert all(_same(g, w) for g, w in zip(got, want)), (sign, got, want)


def test_oracle_atan2_with_m_0_and_beyond():
    """`atan(q) + m pi/2`: m = 0 is the row path (`rounded('atan', q)`), others the enclosure; q tiny, ordinary, huge, both signs"""
    qs = [s * q for s in (1, -1) for q in (_pow2(1070), _pow2(1074), _pow2(1075), _pow2(1076), _pow2(1077), _pow2(1078), _pow2(1100),
                                            _pow2(20000), Fraction(1, 3), Fraction(7), Fraction(2) ** 1100, Fraction(1, 3 ** 700))]
    for q in qs:
        for m in (0, 1, -1, 2, -3):
            want = _settled(lambda: _bounds(_arb(q).atan() + flint.arb.pi() / 2 * m))
            got = tuple(elementary.rounded_angle(q, m, d) for d in DIRS)
            assert all(_same(g, w) for g, w in zip(got, want)), (float(q) if abs(q) > 2.0 ** -1000 else str(q.numerator)[:6], m, got, want)
    assert elementary.rounded_angle(Fraction(0), 0, UP) == 0.0


# MPFR with directed rounding: an exact dyadic argument, the function rounded down and up at 3600 bits, both then to doubles

def _mpfr_oracle(name, x: Fraction) -> tuple:
    gm = pytest.importorskip('gmpy2')

    def both():
        ends = []
        for mode in (gm.RoundDown, gm.RoundUp):
            with gm.context(precision=3600, round=mode):
                X = gm.mpfr(x.numerator) / gm.mpfr(x.denominator)  # exact: a dyadic of under 3600 bits
                ends.append(Fraction(*getattr(gm, name)(X).as_integer_ratio()))
        return tuple(ends)
    return _settled(both)


_MPFR_CASES = [(n, 0, (1070, 1074, 1075, 1076, 1077, 1078, 1100, 5000)) for n in _T0] \
              + [(n, 0, (1022, 1023, 1024, 1025, 1026, 1100)) for n in elementary.POLE_AT_ZERO] \
              + [(n, 0, (25, 26, 27, 50, 53, 54, 58, 59, 60, 61, 100, 200, 1000, 1500)) for n in ('exp', 'exp2', 'exp10', 'cos', 'cosh', 'sec', 'sech')] \
              + [(n, 1, tuple(range(1070, 1090)) + (1500, 3000)) for n in ('log', 'log2', 'log10')] \
              + [('acos', -1, tuple(range(2144, 2166)) + (3000,)), ('acosh', 1, tuple(range(2144, 2166)) + (3000,))]


@pytest.mark.parametrize('name, around, es', _MPFR_CASES, ids=[f'{n}-{a}' for n, a, _ in _MPFR_CASES])
def test_mpfr_the_rows_against_directed_rounding(name, around, es):
    for e in es:
        for s in (1, -1):
            if around and name in ('acos', 'acosh') and s != around:
                continue  # their domains
            x = (1 + s * _pow2(e)) if around else s * _pow2(e)
            want = _mpfr_oracle(name, x)
            got = tuple(elementary.rounded(name, x, d) for d in DIRS)
            assert all(_same(g, w) for g, w in zip(got, want)), (name, e, s, got, want)


# C-LOGBASE: log to a base within 2**-K of 1 (IV-50: it stalled, a `_Retry` at every precision up to K)

_BASE_XS = (Fraction(3), Fraction(1, 3), 1 + _pow2(5), 1 - _pow2(5), Fraction(10 ** 30), Fraction(1, 10 ** 30))


@pytest.mark.parametrize('k', (1030, 1100, 1500))
def test_a_base_near_1_overflows_like_the_slow_path(monkeypatch, k):
    """the row against `_ziv(_enclose)`: both signs of base - 1 and of ln x, in the three directions, with no ziv loop"""
    for base in (1 + _pow2(k), 1 - _pow2(k)):
        for x in _BASE_XS:
            _check(monkeypatch, 'log', x, base, inside=k >= 1100)


@pytest.mark.parametrize('k', (1020, 1023, 1024, 1025, 1026, 1027, 1030))
def test_the_base_row_does_not_pass_the_ziv_threshold(monkeypatch, k):
    """around the exact edge (ln 3 / 2**-k near 2**1024 at k = 1025) the row is a true statement or silent: equal to the reference"""
    for base in (1 + _pow2(k), 1 - _pow2(k)):
        for x in (Fraction(3), Fraction(1, 3), 1 + _pow2(6), Fraction(5, 2), Fraction(2, 5), Fraction(21, 10)):
            _check(monkeypatch, 'log', x, base)


def test_the_base_row_names_the_sign_by_both_sides_of_1():
    for k in (2000, 100000):
        up, down = 1 + _pow2(k), 1 - _pow2(k)
        for base, x, want in ((up, 3, 'overflow'), (up, Fraction(1, 3), '-overflow'),
                              (down, 3, '-overflow'), (down, Fraction(1, 3), 'overflow')):
            assert elementary._beyond('log', Fraction(x), base) == want, (k, base, x)
    assert elementary._beyond('log', Fraction(3), Fraction(2)) is None  # an ordinary base
    assert elementary._beyond('log', Fraction(3), 1 + _pow2(5)) is None
    assert elementary._beyond('log', Fraction(3), Fraction(1, 2)) is None
    assert elementary._beyond('log', 1 + _pow2(2000), 1 + _pow2(2010)) is None  # x as near 1 as the base: a ratio of 2**10


@pytest.mark.parametrize('k', (16000, 100000, 400000))
def test_a_base_near_1_returns_within_a_bound(k):
    """1.3 s at k = 16000 and 11.6 s at 32000 before the row; both signs of the base and of x"""
    import time
    start = time.perf_counter()
    for base in (1 + _pow2(k), 1 - _pow2(k)):
        for x in (Fraction(3), Fraction(1, 3)):
            for d in DIRS:
                elementary.rounded('log', x, d, base)
    assert time.perf_counter() - start < 5
    assert elementary.rounded('log', Fraction(3), DOWN, 1 + _pow2(k)) == MAX
    assert elementary.rounded('log', Fraction(3), UP, 1 + _pow2(k)) == math.inf
    assert elementary.rounded('log', Fraction(3), DOWN, 1 - _pow2(k)) == -math.inf
    assert elementary.rounded('log', Fraction(3), UP, 1 - _pow2(k)) == -MAX
    assert elementary.rounded('log', Fraction(1, 3), UP, 1 - _pow2(k)) == math.inf


@pytest.mark.parametrize('k', (16000, 100000))
def test_x_as_near_1_as_the_base_is_answered(k):
    """an ordinary ratio (no row): the quotient is computed, in time that grows with k (0.4 s at 100000 on 2026-12-10)"""
    import time
    start = time.perf_counter()
    for base in (1 + _pow2(k), 1 - _pow2(k)):
        for x in (1 + _pow2(k - 5), 1 - _pow2(k - 1000)):
            assert math.isfinite(elementary.rounded('log', x, NEAREST, base))
    assert time.perf_counter() - start < 20


def test_x_as_near_1_as_the_base_is_answered_past_the_precision_cap(monkeypatch):
    """a scale model of k > _MAX_PRECISION: the logs carry their own distance to 1, so no `_Retry` runs ziv out of precision"""
    monkeypatch.setattr(elementary, '_MAX_PRECISION', 1 << 12)
    k = 6000
    for base in (1 + _pow2(k), 1 - _pow2(k)):
        for x in (1 + _pow2(k - 5), 1 - _pow2(k - 7)):
            assert math.isfinite(elementary.rounded('log', x, NEAREST, base))


def test_the_base_row_reads_the_outward_end_of_each_bracket(monkeypatch):
    """ln x is read at the end of its bracket nearer 0, ln b at the far one: with brackets a factor 2 wide the row
    claims only what the worst end of each keeps (a bracket is no tighter than 12% in general, so a swapped end
    needs a point no real argument reaches: a stand-in bracket pins it)"""
    x, base = Fraction(3), 1 + _pow2(2000)
    big = Fraction(2) ** 1024
    unit = Fraction(1, 8)  # a base's ln under 1, or the row is not asked

    def fake(lo_x, hi_x, lo_b, hi_b):
        monkeypatch.setattr(elementary, '_ln_bracket',
                            lambda v: (lo_x, hi_x) if v == x else (lo_b, hi_b))
        return elementary._base_overflows(x, base)

    assert fake(2 * unit * big, 4 * unit * big, unit, unit) is True
    assert fake(unit * big, 2 * unit * big, unit, unit) is False  # ln x's lower end is not past it
    assert fake(2 * unit * big, 4 * unit * big, unit / 2, 2 * unit) is False  # ln b's upper end counts, not its lower
    assert fake(2 * unit * big, 4 * unit * big, unit / 2, unit) is True
    assert fake(unit * big / 2, 4 * unit * big, unit, unit) is False  # ln x's upper end does not count
