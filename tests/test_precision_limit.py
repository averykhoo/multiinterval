"""
the work meter and the give-up of every metered ziv site (IV-46, D-115, D-116), the powers' own (IV-45) aside, which
tests/test_pown_huge.py holds

a value at an exact argument can sit within 2^-K of a rounding boundary for any K (`sin` of a K-bit approximation
of pi/6 is within 2^-K of 1/2), and ziv then needs K bits. each metered site (`elementary.rounded`, `rounded_angle`
for m != 0, `rounded_inverse_trig` for k != 0, and `compare` where `functions` orders two ends whose doubles are
equal or neighbours) runs under one `_Work`, the active meter of a context variable, which the kernels charge by
formula; past `_WORK_BUDGET` ziv gives up, but only from an enclosure that rounds to two neighbouring doubles, with
the outward one (NEAREST: the even one) and a `PrecisionLimitWarning` naming the operation. here:

* each site's hard case past a small budget: the two doubles around the value, one tight and one loose, and warned;
  to nearest, at a midpoint, the even one and warned; the same shapes at K = 2000 tight and silent
* the warning texts (operation first, no numbers, the gmpy2 remedy exactly where gmpy2 answers tight)
* the meter: a pinned place, the same charges cold and warm, a constant charged once, no leak out of a call, none
  across threads
* C-ADJ: no give-up from an enclosure that is not that narrow (a value near a zero of sin, absolute enclosures)
* a give-up from absolute enclosures (log near 1) is from the last one; near a zero or a pole of a periodic function
  the residual is never given up, tight at any budget; the atan2 remedy for each m (wave 3b)
* the compare corner (D-116): the outer double, closed, and warned
* one subprocess: the former stalls (40-74 s each at K = 64000 before) return and warn under a time bound

the inputs are built with gmpy2's MPFR in a private context (no global state), and the tight doubles come from
values computed far past the distance to the boundary, rounded exactly
"""
import math
import re
import subprocess
import sys
import threading
import warnings
from fractions import Fraction
from pathlib import Path

import gmpy2
import pytest

from multiinterval import MultiInterval as M
from multiinterval import PrecisionLimitWarning
from multiinterval import _gmpy2
from multiinterval import elementary
from multiinterval.rounding import DOWN
from multiinterval.rounding import NEAREST
from multiinterval.rounding import UP
from multiinterval.rounding import round_rational

ROOT = Path(__file__).resolve().parent.parent
INF = math.inf
mpq = gmpy2.mpq


def _floor(value: gmpy2.mpfr, k: int) -> Fraction:
    """floor(value 2**k) / 2**k, exactly"""
    exact = Fraction(*value.as_integer_ratio())
    return Fraction(math.floor(exact * 2 ** k), 2 ** k)


def _exact(value: gmpy2.mpfr) -> Fraction:
    return Fraction(*value.as_integer_ratio())


# each site: (label, the call, the operation the warning names, whether it names the gmpy2 remedy, the inverse:
# (ctx, target) -> the argument's real value, the function: (ctx, argument) -> the value, the double D near which the
# value sits for a target D, and a midpoint target for NEAREST or None)
def _sites():
    return {
        'sin': (lambda x, d: elementary.rounded('sin', x, d), 'sin', True,
                lambda c, t: c.asin(t), lambda c, x: c.sin(x)),
        'log': (lambda x, d: elementary.rounded('log', x, d), 'log', True,
                lambda c, t: c.exp(t), lambda c, x: c.log(x)),
        'atan': (lambda x, d: elementary.rounded('atan', x, d), 'atan', True,
                 lambda c, t: c.tan(t), lambda c, x: c.atan(x)),
        'sinh': (lambda x, d: elementary.rounded('sinh', x, d), 'sinh', True,
                 lambda c, t: c.asinh(t), lambda c, x: c.sinh(x)),
        'log3': (lambda x, d: elementary.rounded('log', x, d, 3), 'log', False,  # to a base: a quotient, no gmpy2
                 lambda c, t: c.exp(c.mul(t, c.log(3))), lambda c, x: c.div(c.log(x), c.log(3))),
        'acoth': (lambda x, d: elementary.rounded('acoth', x, d), 'acoth', False,
                  lambda c, t: c.div(1, c.tanh(t)), lambda c, x: c.atanh(c.div(1, x))),
        # atan(q) + pi/2 = t: q = tan(t - pi/2) = -cot t
        'atan2': (lambda x, d: elementary.rounded_angle(x, 1, d), 'atan2', True,
                  lambda c, t: c.sub(0, c.cot(t)), lambda c, x: c.add(c.atan(x), c.div(c.const_pi(), 2))),
        # pi + asin(v) = t: v = sin(t - pi); the reverse op's name passed down (reverse.py passes it)
        'sin_rev': (lambda x, d: elementary.rounded_inverse_trig('asin', x, 1, 1, d, 'sin_rev'), 'sin_rev', False,
                    lambda c, t: c.sin(c.sub(t, c.const_pi())), lambda c, x: c.add(c.const_pi(), c.asin(x))),
    }


SITES = _sites()
# a double each site's value is put near (D), and the midpoint above it for NEAREST (D + half its ulp)
TARGETS = {'sin': mpq(1, 2), 'log': 1, 'atan': mpq(1, 2), 'sinh': 1, 'log3': mpq(1, 2), 'acoth': mpq(1, 2),
           'atan2': 2, 'sin_rev': 4}


def _case(label: str, k: int, nearest: bool = False):
    """(x, the value's exact enclosure far tighter than its distance to the target, the target double D)"""
    _, _, _, inverse, function = SITES[label]
    d = Fraction(TARGETS[label])
    target = d + Fraction(math.ulp(float(d))) / 2 if nearest else d
    ctx = gmpy2.context(precision=k + 256)
    x = _floor(inverse(ctx, mpq(target.numerator, target.denominator)), k)
    value = _exact(function(ctx, mpq(x.numerator, x.denominator)))
    return x, value, float(d)


def _tight(value: Fraction, direction: int) -> float:
    return round_rational(value, direction)


@pytest.fixture
def pure(monkeypatch):
    monkeypatch.setattr(elementary.backend, 'fast', None)
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 1 << 30)


@pytest.mark.parametrize('label', list(SITES))
def test_a_hard_case_past_the_budget_gives_the_two_doubles_around_it(pure, label):
    """
    the value is within 2^-16000 of the double D: the last enclosure straddles D, so DOWN gives the double below D and
    UP the one above, each a valid bound, one of them tight and the other one ulp loose; both warn, naming the operation
    """
    call, op = SITES[label][:2]
    x, value, d = _case(label, 16000)
    down, up = _tight(value, DOWN), _tight(value, UP)
    assert (down, up) in ((math.nextafter(d, -INF), d), (d, math.nextafter(d, INF)))  # the case is what it says
    for direction, tight in ((DOWN, down), (UP, up)):
        with pytest.warns(PrecisionLimitWarning, match=rf'^{op}: .*at most one ulp wider than the tightest') as w:
            got = call(x, direction)
        assert len([m for m in w if issubclass(m.category, PrecisionLimitWarning)]) == 1
        assert got == math.nextafter(d, direction * INF)  # outward of D
        assert got == tight or math.nextafter(got, -direction * INF) == tight  # within one ulp of the tight one
        assert got * direction >= tight * direction  # a valid bound: never inside the value's side


@pytest.mark.parametrize('label', ['sin', 'log', 'atan2', 'sin_rev'])
def test_a_hard_case_at_a_midpoint_gives_the_even_neighbour(pure, label):
    """the value within 2^-16000 of the midpoint above D: to nearest the even one of the two (D), warned"""
    call, op = SITES[label][:2]
    x, value, d = _case(label, 16000, nearest=True)
    nearest = _tight(value, NEAREST)
    assert nearest in (d, math.nextafter(d, INF))
    with pytest.warns(PrecisionLimitWarning, match=rf'^{op}: .*midpoint.*may not be the nearest'):
        assert call(x, NEAREST) == d


@pytest.mark.parametrize('label', list(SITES))
def test_the_same_shapes_settle_tight_and_silent(pure, label):
    call = SITES[label][0]
    for nearest in (False, True):
        x, value, _ = _case(label, 2000, nearest)
        with warnings.catch_warnings():
            warnings.simplefilter('error', PrecisionLimitWarning)
            assert [call(x, d) for d in (DOWN, NEAREST, UP)] == [_tight(value, d) for d in (DOWN, NEAREST, UP)]


@pytest.mark.parametrize('label', list(SITES))
def test_the_warning_names_the_operation_and_the_remedies_and_no_number(pure, label):
    call, op, gmpy2_remedy = SITES[label][:3]
    x, _, _ = _case(label, 16000)
    for direction in (DOWN, UP):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            call(x, direction)
        texts = [str(m.message) for m in w if issubclass(m.category, PrecisionLimitWarning)]
        assert len(texts) == 1
        text = texts[0]
        assert text.startswith(f'{op}: ')
        assert 'to fail instead: warnings.simplefilter("error", PrecisionLimitWarning)' in text
        assert ('MULTIINTERVAL_BACKEND=gmpy2' in text) == gmpy2_remedy
        assert not re.search(r'\d', text.replace('gmpy2', '').replace('atan2', ''))


def test_the_gmpy2_names_are_the_backends():
    """the remedy is named where `_gmpy2.rounded` answers: its NATIVE names, and atan and acot of any rational"""
    assert elementary._GMPY2_NAMES == _gmpy2.NATIVE | {'atan', 'acot'}
    assert not elementary._gmpy2_answers('log', 3) and elementary._gmpy2_answers('log', None)
    assert not elementary._gmpy2_answers('acoth', None)
    assert elementary._gmpy2_answers('rootn', 5) and not elementary._gmpy2_answers('rootn', -5)
    assert not elementary._gmpy2_answers('rootn', _gmpy2.ROOTN_LIMIT)


def test_the_reverse_ops_name_themselves(pure):
    """`sin_rev`'s branch end at a hard v: the set-level call passes its name down to the warning"""
    from multiinterval import sin_rev
    x, _, _ = _case('sin_rev', 16000)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        r = sin_rev(M(-x), M(3, 5))  # the branch k = 1 holds pi - asin(-x) = pi + asin(x), about 4
    texts = [str(m.message) for m in w if issubclass(m.category, PrecisionLimitWarning)]
    assert texts and all(t.startswith('sin_rev: a branch end of the reverse of a periodic function') for t in texts)
    assert len(r.pieces) == 1 and 4 in r


# THE METER

def _checks(monkeypatch):
    """the (units charged by the iteration, total spent after it, whether the next fits) at each give-up check"""
    seen = []
    real = elementary._Work.can_double

    def spy(self):
        now = self.now
        result = real(self)
        seen.append((now, self.spent, result))
        return result
    monkeypatch.setattr(elementary._Work, 'can_double', spy)
    return seen


def test_the_meter_gives_up_at_a_pinned_place(pure, monkeypatch):
    """
    sin of a 16000-bit approximation of pi/6, DOWN, at 2**30: the charge of each iteration from 64 bits on and where
    it stops. a check before charging, an uncharged kernel, a charged cache computation or another predictor moves them
    """
    x, _, _ = _case('sin', 16000)
    seen = _checks(monkeypatch)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', PrecisionLimitWarning)
        elementary.rounded('sin', x, DOWN)
    assert seen == PINNED_SIN, seen


PINNED_SIN = [(12640, 12640, True), (55296, 67936, True), (227136, 295072, True), (1084910, 1379982, True),
              (5139904, 6519886, True), (25405380, 31925266, True), (128845632, 160770898, True),
              (654245100, 815015998, False)]  # 2026-12-09: gives up after the check at p = 8192


def _clear_caches():
    for constant in (elementary._pi, elementary._ln2, elementary._ln10):
        constant.cache_clear()
    elementary._inverse_enclosure_at.cache_clear()


@pytest.mark.parametrize('label', ['sin', 'log', 'atan2', 'sin_rev'])
def test_the_charges_are_the_same_cold_and_warm(pure, monkeypatch, label):
    """the constants' and the inverse enclosures' caches cleared, then warm: the same checks, charged the same"""
    call = SITES[label][0]
    x, _, _ = _case(label, 16000)
    seen = _checks(monkeypatch)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', PrecisionLimitWarning)
        _clear_caches()
        call(x, DOWN)
        cold, seen[:] = list(seen), []
        call(x, DOWN)
    assert cold and cold == seen and cold[-1][2] is False


def test_a_constant_is_charged_once_whatever_it_calls():
    """ln 10 computes ln 2 inside: under a meter the call charges ln 10's units only, cold or warm"""
    for _ in range(2):
        elementary._ln2.cache_clear()
        elementary._ln10.cache_clear()
        with elementary._metered(elementary._Work()) as work:
            elementary._ln10(1000)
        assert work.now == elementary._constant_units(1024)
        with elementary._metered(elementary._Work()) as work:
            elementary._ln10(1000)
        assert work.now == elementary._constant_units(1024)


def test_pi_is_charged_what_it_costs():
    """
    pi at 2**20, 2**21 and 2**22 bits, in units of the nominal 0.25 ns: 1.4 s, 10.4 s and 30.9 s, against 1.6 s, 8.8 to
    10.0 s and 29.1 to 30.6 s measured cold (2026-12-09, this laptop). past 2**20 the formula's units were 2.5 times too
    few (wave 3b): a pi at 2**22 was charged 12 s and took 30 s
    """
    assert [elementary._pi_units(1 << k) for k in (20, 21, 22)] == [5637144576, 41754296320, 123480309760]


def test_the_residual_stops_at_its_bound(monkeypatch):
    """
    the residual of a periodic argument decides by Mahler's bound on |pi - P/Q| (Q**-42), so its guard cannot fire on a
    real argument; with r's enclosure forced to straddle 0 at every precision it raises at the first precision past
    42 (bits(d) + size) + 2, never before (a smaller exponent is not a proof) and never loops
    """
    calls = []

    def straddle(x, size, p):
        calls.append(p)
        if p > 1 << 16:  # far past the bound below: a guard that is not there
            raise RuntimeError('the residual ran past its bound')
        return 2, (-1, 1), p + size + 8
    monkeypatch.setattr(elementary, '_quarter', straddle)
    x = Fraction(round(Fraction(22, 7) * 2 ** 200), 2 ** 200)  # 201 bits of denominator, size 3
    limit = 42 * (201 + 3) + 2
    with pytest.raises(ArithmeticError, match='the residual of a periodic argument never decided'):
        elementary._residual('sin', x, DOWN)
    assert calls[-2] < limit <= calls[-1], calls


def test_no_meter_is_left_active_after_a_call(pure):
    """after a value settled, after a give-up, and after a give-up raised as an error: no meter outside"""
    x, _, _ = _case('sin', 16000)
    assert elementary._METER.get() is None
    elementary.rounded('sin', Fraction(1, 3), DOWN)
    assert elementary._METER.get() is None
    with pytest.warns(PrecisionLimitWarning):
        elementary.rounded('sin', x, DOWN)
    assert elementary._METER.get() is None
    with warnings.catch_warnings():
        warnings.simplefilter('error', PrecisionLimitWarning)
        with pytest.raises(PrecisionLimitWarning):
            elementary.rounded('sin', x, DOWN)
    assert elementary._METER.get() is None


def test_a_meter_is_charged_by_its_own_thread_only(pure):
    """
    a meter active in this thread while another thread rounds a value (its own meter) and charges directly: this
    one's count is untouched (a context variable, not a module global: D-108's trap)
    """
    started, done = threading.Event(), threading.Event()
    other = {}

    def worker():
        started.wait()
        other['meter'] = elementary._METER.get()
        elementary._charge(10 ** 6)
        other['value'] = elementary.rounded('exp', Fraction(1, 3), DOWN)
        done.set()

    thread = threading.Thread(target=worker)
    thread.start()
    with elementary._metered(elementary._Work()) as work:
        started.set()
        assert done.wait(60)
        assert work.now == 0
    thread.join()
    assert other['meter'] is None and other['value'] == elementary.rounded('exp', Fraction(1, 3), DOWN)


# C-ADJ: A GIVE-UP ONLY FROM AN ENCLOSURE THAT ROUNDS TO TWO NEIGHBOURING DOUBLES

def _near_zero(k: int) -> Fraction:
    """a k-bit approximation of pi: sin there is about 2**-k, enclosed absolutely, so not narrow before p passes k"""
    return _floor(gmpy2.context(precision=k + 64).const_pi(), k)


def test_no_give_up_before_the_enclosure_is_narrow(pure, monkeypatch):
    """
    at a budget spent at once (2**20), every give-up is from an enclosure rounding to two neighbouring doubles, and
    a value whose enclosure is not that narrow (sin near pi: about 2**-k, enclosed to 2**-p) goes on and is tight
    (since wave 3b the residual of plan 2.2 answers it, at any budget). and no hard case runs unsettled and not
    that narrow past p = 2200 + the argument's bits (the plan's C-ADJ)
    """
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 1 << 20)
    wide = []
    real_ziv, real_give_up = elementary._ziv, elementary._give_up

    def ziv(enclose, direction, *a, **kw):
        def spy(p):
            lo, hi = enclose(p)
            lo_d, hi_d = round_rational(lo, direction), round_rational(hi, direction)
            if lo_d != hi_d and math.nextafter(lo_d, hi_d) != hi_d:
                wide.append(p)
            return lo, hi
        return real_ziv(spy, direction, *a, **kw)

    def give_up(last, direction, *a):
        lo, hi = round_rational(last[0], direction), round_rational(last[1], direction)
        assert math.nextafter(lo, hi) == hi, (lo, hi)
        return real_give_up(last, direction, *a)
    monkeypatch.setattr(elementary, '_ziv', ziv)
    monkeypatch.setattr(elementary, '_give_up', give_up)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', PrecisionLimitWarning)
        for label in SITES:
            for k in (2000, 16000):
                x, _, _ = _case(label, k)
                wide.clear()
                for d in (DOWN, NEAREST, UP):
                    SITES[label][0](x, d)
                size = max(abs(x.numerator).bit_length(), x.denominator.bit_length())
                assert all(p <= 2200 + size for p in wide), (label, k, wide)
    for k in (1100, 2000):
        x = _near_zero(k)
        ctx = gmpy2.context(precision=4 * k)
        value = _exact(ctx.sin(mpq(x.numerator, x.denominator)))
        with warnings.catch_warnings():
            warnings.simplefilter('error', PrecisionLimitWarning)
            for d in (DOWN, NEAREST, UP):
                assert elementary.rounded('sin', x, d) == _tight(value, d)


# A GIVE-UP FROM ABSOLUTE ENCLOSURES (wave 3b): log of x just above 1, its value about 2**-200 and within 2**-2800 of a
# double. the enclosures are absolute, so the early ones span many doubles and only the last rounds to two neighbours:
# the give-up must be from the last one (an earlier one held over makes `_give_up` assert)

def _log_near_1(e: int, k: int):
    """(x, the value) with log x within about 2**-k of the double 2**-e"""
    ctx = gmpy2.context(precision=k + 256)
    x = _floor(ctx.exp(gmpy2.mpfr(2.0 ** -e)), k)
    return x, _exact(gmpy2.context(precision=4 * k).log(mpq(x.numerator, x.denominator)))


def test_a_give_up_from_absolute_enclosures_is_from_the_last_one(pure, monkeypatch):
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 1 << 16)
    x, value = _log_near_1(200, 3000)
    d = 2.0 ** -200
    assert abs(value - Fraction(d)) < Fraction(1, 2 ** 2990)
    for direction in (DOWN, UP):
        with pytest.warns(PrecisionLimitWarning, match=r'^log: .*at most one ulp wider than the tightest') as w:
            got = elementary.rounded('log', x, direction)
        assert len([m for m in w if issubclass(m.category, PrecisionLimitWarning)]) == 1
        assert got == math.nextafter(d, direction * INF)  # outward of D
        tight = _tight(value, direction)
        assert got * direction >= tight * direction and (got == tight or math.nextafter(got, -direction * INF) == tight)


# NEAR A ZERO OR A POLE OF A PERIODIC FUNCTION THE RESIDUAL IS NEVER GIVEN UP (wave 3b, D-116 OQ-5): its cost is bounded by
# the argument's length, so at any budget the answer is tight and silent, and ziv stops at its second iteration

def _enclosed_at(monkeypatch):
    """the precisions `_enclose` is called at, from here on"""
    seen = []
    real = elementary._enclose

    def spy(name, x, p, base=None):
        seen.append(p)
        return real(name, x, p, base)
    monkeypatch.setattr(elementary, '_enclose', spy)
    return seen


@pytest.mark.parametrize('budget', [12, 16, 18])
def test_a_zero_or_a_pole_past_the_budget_is_tight(pure, monkeypatch, budget):
    """
    sin and tan just below pi (a zero, about 2**-3000), tan and sec just below pi/2 (a pole), three directions, at budgets
    spent at once (wave 3's give-up was -/+ a least subnormal at a zero, and a pole ran to `_MAX_PRECISION`)
    """
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 1 << budget)
    ctx = gmpy2.context(precision=12000)
    zero, pole = _near_zero(3000), _floor(ctx.div(ctx.const_pi(), 2), 3000)
    seen = _enclosed_at(monkeypatch)
    with warnings.catch_warnings():
        warnings.simplefilter('error', PrecisionLimitWarning)
        for name, x in (('sin', zero), ('tan', zero), ('tan', pole), ('sec', pole)):
            value = _exact(getattr(ctx, name)(mpq(x.numerator, x.denominator)))
            for d in (DOWN, NEAREST, UP):
                seen.clear()
                assert elementary.rounded(name, x, d) == _tight(value, d), (name, d)
                assert max(seen) <= 128, (name, d, seen)


# THE ATAN2 REMEDY: named exactly where `_gmpy2.rounded_angle` answers, m = +-1 and the m = +-2 side inside [-pi, pi]

# m: the targets (a double near which atan(q) + m pi/2 sits) for q > 0 and for q < 0
_ANGLE_TARGETS = {1: (2, 1), -1: (-1, -2), 2: (4, 2.5), -2: (-2.5, -4), 3: (5, 4), -3: (-4, -5)}


@pytest.mark.parametrize('m', list(_ANGLE_TARGETS))
def test_the_atan2_remedy_is_named_where_gmpy2_answers(pure, monkeypatch, m):
    """
    a hard case of each m and side of q past a small budget: the warning names MULTIINTERVAL_BACKEND=gmpy2 for m = +-1,
    m = 2 with q < 0 and m = -2 with q > 0 (pinned here), which is where `_gmpy2.rounded_angle` answers, and there it
    answers that very q tight
    """
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 1 << 22)
    ctx = gmpy2.context(precision=6400)
    for sign, target in zip((1, -1), _ANGLE_TARGETS[m]):
        q = _floor(ctx.tan(ctx.sub(target, ctx.mul(m, ctx.div(ctx.const_pi(), 2)))), 6000)
        assert (q > 0) == (sign > 0), (m, sign, q > 0)
        value = _exact(ctx.add(ctx.atan(mpq(q.numerator, q.denominator)), ctx.mul(m, ctx.div(ctx.const_pi(), 2))))
        assert abs(value - Fraction(target)) < Fraction(1, 2 ** 5990)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            elementary.rounded_angle(q, m, DOWN)
        texts = [str(c.message) for c in w if issubclass(c.category, PrecisionLimitWarning)]
        assert len(texts) == 1 and texts[0].startswith('atan2: '), (m, sign, texts)
        named = 'MULTIINTERVAL_BACKEND=gmpy2' in texts[0]
        assert named == (m in (1, -1) or (m == 2 and sign < 0) or (m == -2 and sign > 0)), (m, sign)
        answer = _gmpy2.rounded_angle(q, m, DOWN)
        assert named == (answer is not None), (m, sign)
        if named:
            assert answer == _tight(value, DOWN)


# THE COMPARE CORNER (D-116): one end to nearest, the other directed, their values within 2^-K

def _corner(k: int) -> Fraction:
    """pi - 1 - delta, 0 < delta < 2**-k: sin there is sin(1 + delta), just above sin 1.0"""
    return _floor(gmpy2.context(precision=k + 64).const_pi(), k) - 1


def test_the_compare_corner_settles_silent(pure):
    x = _corner(2000)
    with warnings.catch_warnings():
        warnings.simplefilter('error', PrecisionLimitWarning)
        r = M(1.0, x).sin()
    lo = elementary.rounded('sin', Fraction(1.0), NEAREST)  # sin 1.0 is the lower: the float end, closed
    assert r == M(lo, 1)


def test_the_compare_corner_past_the_budget_gives_the_outer_double_closed(pure):
    x = _corner(16000)
    lo_float = elementary.rounded('sin', Fraction(1.0), NEAREST)
    lo_exact = elementary.rounded('sin', x, DOWN)
    assert lo_exact in (lo_float, math.nextafter(lo_float, -INF), math.nextafter(lo_float, INF))
    with pytest.warns(PrecisionLimitWarning, match=r'^sin: the values at two ends of a piece are too close to order'):
        r = M(1.0, x).sin()
    assert r == M(min(lo_float, lo_exact), 1)  # closed; the right end is sin 1.0's double, closed


def _corner_apart(k: int):
    """
    a float a whose sin lies below its nearest double D, and x = pi~k - a: sin x is sin(a + e), a hair above sin a and
    still below D, so DOWN gives the double below D. the lower end is sin a: D to nearest, closed
    """
    a = 0.6
    while elementary.rounded('sin', Fraction(a), DOWN) == elementary.rounded('sin', Fraction(a), NEAREST):
        a = math.nextafter(a, INF)
    return a, _floor(gmpy2.context(precision=k + 64).const_pi(), k) - Fraction(a)


def test_the_compare_corner_with_two_doubles_gives_the_lower_one_closed(pure):
    """the two candidates' doubles differ by one ulp: settled it is D, given up the double below it (the outer), closed"""
    a, x = _corner_apart(2000)
    d = elementary.rounded('sin', Fraction(a), NEAREST)
    assert elementary.rounded('sin', x, DOWN) == math.nextafter(d, -INF)
    with warnings.catch_warnings():
        warnings.simplefilter('error', PrecisionLimitWarning)
        assert M(a, x).sin() == M(d, 1)
    a, x = _corner_apart(16000)
    with pytest.warns(PrecisionLimitWarning, match=r'^sin: the values at two ends of a piece'):
        assert M(a, x).sin() == M(math.nextafter(d, -INF), 1)


def test_a_segment_in_the_compare_corner_gives_the_outer_doubles_closed(pure, monkeypatch):
    """cot over [1.0, 1 + 2**-k]: one segment, its ends to nearest and DOWN/UP, the values 2**-k apart"""
    for k, warns in ((1000, False), (16000, True)):
        x = 1 + Fraction(1, 2 ** k)
        f = elementary
        ends = [f.rounded('cot', Fraction(1.0), NEAREST), f.rounded('cot', x, DOWN), f.rounded('cot', x, UP)]
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            r = M(1.0, x).cot()
        given = [m for m in w if issubclass(m.category, PrecisionLimitWarning)]
        assert bool(given) == warns
        if warns:
            assert str(given[0].message).startswith('cot: the values at two ends of a piece')
            assert r == M(min(ends), max(ends))
        else:  # cot falls: [cot(x) DOWN, open; cot 1.0 to nearest, closed]
            assert r == M.parse(f'({ends[1]!r}, {ends[0]!r}]')


# THE FORMER STALLS, UNDER A TIME BOUND

_STALLS = '''
import sys, time, warnings
sys.path.insert(0, {tests!r})
from fractions import Fraction
from multiinterval import elementary, MultiInterval as M, PrecisionLimitWarning
from test_precision_limit import SITES, _case, _corner
elementary.backend.fast = None
elementary._WORK_BUDGET = 1 << 32
for label in ('sin', 'log', 'atan', 'sinh', 'atan2', 'sin_rev', 'corner'):
    x = _corner(64000) if label == 'corner' else _case(label, 64000)[0]
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        t = time.perf_counter()
        M(1.0, x).sin() if label == 'corner' else SITES[label][0](x, -1)
        elapsed = time.perf_counter() - t
    print(label, round(elapsed, 2), sum(issubclass(m.category, PrecisionLimitWarning) for m in w))
'''


def test_the_former_stalls_return_and_warn():
    """
    the hard cases at K = 64000 and the compare corner, pure, at 2**32: before the meter 12 s (sinh) to 74 s
    (sin_rev) each, and 33 s for the corner (docs/evidence/IV-46-wave3-meter-and-give-up-2026-12-09.md); now each is done in
    under 4 s (this test's bound; 2026-12-09, this laptop)
    """
    code = _STALLS.format(tests=str(ROOT / 'tests'))
    r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    rows = [line.split() for line in r.stdout.splitlines()]
    assert [row[0] for row in rows] == ['sin', 'log', 'atan', 'sinh', 'atan2', 'sin_rev', 'corner']
    for label, elapsed, warned in rows:
        assert float(elapsed) < 4, (label, elapsed)
        assert warned == '1', (label, warned)
