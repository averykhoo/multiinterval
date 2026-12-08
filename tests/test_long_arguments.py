"""
long exact arguments: the pure speedups of IV-46, wave 1 (2026-12-08)

an exact argument of a few hundred thousand bits used to stall the scalar evaluator in code that has nothing to
do with the function's value: machin's pi (quadratic in the bits), `Fraction` divisions and logs of size-bit ints
(a gcd each), a `_ln_bracket` that normalised a huge `Fraction`, a newton `_iroot` that lost one bit of a long
root per step, and `asin` near 1 that retried at every precision up to the distance from 1. each is now a
quasi-linear or constant-size computation, and none changes a double or a flag (the gate's other tests, which
did not change, say so)

* C-PI: `_pi` (chudnovsky, binary splitting) overlaps machin's enclosure and arb's pi at q in 64..2**16, is at most
  4 units wide, and its ratio bound (the soundness argument in its docstring) is checked for every term it can use
* C-ROOT: `_iroot` is the floor root (the defining inequality) for long and short n; the residue prefilter never
  rejects a power
* C-BRACKET: `_ln_bracket` holds ln x, with one sign and a ratio of at most 3.1, down to the bit of the 64-bit cut
* C-FLOOR and `_sin_cos`: floors and enclosures against arb (python-flint), the integer k's rounding
* each former stall, in one subprocess under a time bound, so a regression is a red, not a hang
"""
import math
import random
import subprocess
import sys
from decimal import Decimal
from decimal import localcontext
from fractions import Fraction
from pathlib import Path

import pytest

from multiinterval import elementary

ROOT = Path(__file__).resolve().parent.parent
flint = pytest.importorskip('flint')  # the oracle for pi, floors and sin/cos/asin; the subprocess bounds need it for the values


@pytest.fixture(autouse=True)
def _flint_precision():
    """the tests here set flint's global precision; put it back so no other test in the worker inherits it"""
    prec = flint.ctx.prec
    yield
    flint.ctx.prec = prec


def _arb(q) -> 'flint.arb':
    q = Fraction(q)
    return flint.arb(flint.fmpq(q.numerator, q.denominator))


def _floor_of(a: 'flint.arb') -> int:
    """the integer floor of a ball that has one"""
    return int(a.floor().unique_fmpz())


# C-PI

def _machin(p: int):
    """the old kernel (pi = 16 atan(1/5) - 4 atan(1/239)) as an independent enclosure at p bits, in plain ints"""
    q = p + 16 + p.bit_length()

    def atan_inv(n):
        power, n2, total, k = (1 << q) // n, n * n, 0, 0
        while power:
            term = power // (2 * k + 1)
            total += -term if k % 2 else term
            power //= n2
            k += 1
        return total, 2 * k + 2
    (a, ea), (b, eb) = atan_inv(5), atan_inv(239)
    value, slack = 16 * a - 4 * b, 16 * ea + 4 * eb
    return (value - slack) >> (q - p), -(-(value + slack) >> (q - p))


def _grid():
    qs = {2 ** i for i in range(6, 17)}
    qs |= {64 * i for i in (1, 2, 3, 5, 7, 10, 33, 100, 511, 1024)}
    qs |= {q + d for q in (64, 1024, 16384, 65536) for d in (-1, 1)}
    # the term count N = (q + 64) // 45 + 2 steps here
    qs |= {45 * k - 64 + d for k in (3, 40, 400, 1400) for d in (-1, 0, 1)}
    return sorted(q for q in qs if 64 <= q <= 2 ** 16)


@pytest.mark.parametrize('q', _grid())
def test_pi_overlaps_machin_and_arb(q):
    lo, hi = elementary._pi(q)
    old_lo, old_hi = _machin(q)
    assert max(lo, old_lo) <= min(hi, old_hi), 'the two enclosures of pi are disjoint'
    assert hi - lo <= 4
    flint.ctx.prec = q + 64
    floor = _floor_of(flint.arb.pi() * (1 << q))  # pi is irrational: lo <= floor(pi 2**q) and ceil(pi 2**q) <= hi
    assert lo <= floor and floor + 1 <= hi


def _raw_pi():
    """`_pi` before `_cached` rounds it to a multiple of 64 bits (and shifts, which widens it and hides a bad end at most p)"""
    cells = [c.cell_contents for c in elementary._pi.__closure__]
    raw = [c.__wrapped__ for c in cells if hasattr(c, '__wrapped__')]
    assert len(raw) == 1
    return raw[0]


def test_pi_encloses_arb_pi_at_every_precision():
    """
    a dense sweep, every p in 0..3999, of the computation itself and of the cached constant: the upper end must use
    s + 1 for sqrt(10005) 2**p in [s, s + 1); a ceiling dropped puts hi below pi 2**p at 105 of p < 6000 (95, 134,
    149, ...), none of them a multiple of 64, which is why the public `_pi` hides it and the grid above misses it
    """
    flint.ctx.prec = 4096 + 64
    pi = flint.arb.pi()
    raw = _raw_pi()
    bad = []
    for p in range(4000):
        value = pi * (1 << p)
        for name, (lo, hi) in (('raw', raw(p)), ('public', elementary._pi(p))):
            if not (flint.arb(lo) < value < flint.arb(hi)):
                bad.append((name, p))
    assert not bad, bad[:10]


def test_pi_ratio_bound_holds_for_every_term():
    """
    the claim in `_pi`'s docstring: every |t_(j+1) / t_j| is below 2**-BITS, so the first omitted term bounds the
    tail. the ratio at a = j + 1 is 24 (6a-5)(2a-1)(6a-1) (A + B a) / (a**3 C**3 (A + B (a-1))); the bound is exact
    for 10**4 terms, and past that the first factor rises to 1728 and the second falls to 1, both below their
    values at a = 2
    """
    a_, b_, c = elementary._CHUDNOVSKY_A, elementary._CHUDNOVSKY_B, elementary._CHUDNOVSKY_C
    limit = Fraction(1, 2 ** elementary._CHUDNOVSKY_BITS)
    # the formula against the terms themselves
    def term(j):
        return Fraction(math.factorial(6 * j) * (a_ + b_ * j), math.factorial(3 * j) * math.factorial(j) ** 3 * c ** (3 * j))
    for j in range(6):
        ratio = Fraction(24 * (6 * j + 1) * (2 * j + 1) * (6 * j + 5) * (a_ + b_ * (j + 1)),
                         (j + 1) ** 3 * c ** 3 * (a_ + b_ * j))
        assert term(j + 1) / term(j) == ratio
    worst = 0
    for a in range(1, 10 ** 4):
        ratio = Fraction(24 * (6 * a - 5) * (2 * a - 1) * (6 * a - 1) * (a_ + b_ * a), a ** 3 * c ** 3 * (a_ + b_ * (a - 1)))
        worst = max(worst, ratio)
    assert worst < limit
    assert worst == Fraction(24 * 1 * 1 * 5 * (a_ + b_), c ** 3 * a_)  # the first ratio is the worst
    # and the claimed tail: 2**24 > t_0
    assert a_ < 2 ** 24


def test_pi_chunks_are_the_series():
    """the binary splitting returns the exact partial sum T / Q"""
    for n in (1, 2, 3, 7, 20):
        p, q, t = elementary._chudnovsky_split(0, n)
        direct = sum((-1) ** j * Fraction(math.factorial(6 * j) * (elementary._CHUDNOVSKY_A + elementary._CHUDNOVSKY_B * j),
                                          math.factorial(3 * j) * math.factorial(j) ** 3 * elementary._CHUDNOVSKY_C ** (3 * j))
                     for j in range(n))
        assert Fraction(t, q) == direct


# C-ROOT

def _floor_root_ok(n: int, k: int, r: int) -> bool:
    return r ** k <= n < (r + 1) ** k


def test_iroot_is_the_floor_root():
    rnd = random.Random(46)
    cases = [(n, k) for n in (0, 1, 2, 3, 7, 8, 9, 10 ** 30, 2 ** 64, 2 ** 64 - 1) for k in (1, 2, 3, 5, 64, 1000)]
    for _ in range(600):
        k = rnd.choice([2, 3, 4, 5, 7, 12, 30, 97, 1000])
        n = rnd.getrandbits(rnd.choice([10, 64, 300, 3000, 20000]))
        if rnd.random() < .4:  # at, and next to, a power
            n = rnd.getrandbits(rnd.choice([5, 60, 400])) ** k + rnd.choice([-1, 0, 0, 1])
        cases.append((max(n, 0), k))
    for n, k in cases:
        r = elementary._iroot(n, k)
        assert _floor_root_ok(n, k, r), (n.bit_length(), k)


@pytest.mark.parametrize('n, k', [
    (10 ** 200000, 3), (7 ** 100000, 1000), (2 ** 600001, 3), ((10 ** 70001 + 1) ** 3, 3), (3 ** 150003, 3), (2 ** 399999, 7),
], ids=['10^2e5 k3', '7^1e5 k1000', '2^600001 k3', '(10^70001+1)^3 k3', '3^150003 k3', '2^399999 k7'])
def test_iroot_of_a_long_n(n, k):
    """the long-n branch (the seed from the top bits) holds the defining inequality at lengths the old loop took many seconds on"""
    assert _floor_root_ok(n, k, elementary._iroot(n, k))


def test_the_residue_prefilter_never_rejects_a_power():
    rnd = random.Random(7)
    for _ in range(800):
        k = rnd.choice([2, 3, 4, 5, 6, 7, 12, 30, 97, 1000])
        m = rnd.getrandbits(rnd.choice([2, 8, 40, 200])) + 2
        if rnd.random() < .3:
            m *= rnd.choice([3, 7, 1999, 1997 * 3])  # divisible by a prime the filter tries
        n = m ** k
        assert not elementary._not_a_power(n, k), (m, k)
        assert elementary._exact_root(Fraction(n, 3 ** k), k) == Fraction(m, 3)
        if k % 2:
            assert elementary._exact_root(Fraction(-n), k) == -m


def test_the_residue_prefilter_rejects_what_it_is_for():
    """a guard that passes by finding nothing guards nothing: it says 'no' to these, so the root is never run"""
    assert elementary._not_a_power(2 ** 400001 + 1, 3)
    assert elementary._not_a_power(10 ** 100000, 3)
    assert elementary._not_a_power(7 ** 100000 + 2, 1000)
    assert elementary._exact_root(Fraction(10 ** 100000), 3) is None
    assert elementary._exact_root(Fraction(7 ** 100000), 1000) == Fraction(7 ** 100)


# C-BRACKET

def _decimal_of(q: Fraction) -> Decimal:
    return Decimal(q.numerator) / Decimal(q.denominator)


def _bracket_cases():
    xs = [Fraction(1, 2), Fraction(2), Fraction(1, 2) + Fraction(1, 2 ** 90), 2 - Fraction(1, 2 ** 90), Fraction(3, 2), Fraction(2, 3),
          Fraction(5, 3), Fraction(3, 5)]
    for k in (10, 62, 63, 64, 65, 66, 100, 150):
        xs += [1 + Fraction(1, 2 ** k), 1 - Fraction(1, 2 ** k), 2 - Fraction(1, 2 ** k), Fraction(1, 2) + Fraction(1, 2 ** k),
               1 + Fraction(3, 2 ** k) + Fraction(1, 7 ** 40), 1 - Fraction(5, 2 ** k) + Fraction(1, 3 ** 60)]
    rnd = random.Random(99)
    for _ in range(300):
        d = rnd.getrandbits(rnd.choice([3, 40, 70, 130])) + 1
        xs.append(Fraction(rnd.randint(max(1, d // 2), 2 * d), d))
    return [x for x in xs if x != 1 and Fraction(1, 2) <= x <= 2]


@pytest.mark.parametrize('x', _bracket_cases(), ids=lambda x: f'{x.numerator.bit_length()}/{x.denominator.bit_length()}')
def test_ln_bracket_holds_ln_to_the_bit_of_the_cut(x):
    lo, hi = elementary._ln_bracket(x)
    with localcontext() as ctx:
        ctx.prec = 200
        assert _decimal_of(lo) <= _decimal_of(x).ln() <= _decimal_of(hi)
    assert (lo > 0) == (hi > 0) == (x > 1) and hi / lo <= Fraction(31, 10)
    # the cut keeps its promise: the lower end is at most 2 |t| and the upper at least 9/4 |t| (ln x = 2 atanh t is
    # between 2 |t| and 9/4 |t|, with slack to spare, which is why the ln check above cannot see a cut that rounds the wrong way)
    t = abs((x - 1) / (x + 1))
    small, big = sorted((abs(lo), abs(hi)))
    assert small <= 2 * t and big >= Fraction(9, 4) * t


def test_ln_bracket_outside_half_to_two_is_unchanged():
    """the other branch reads bit lengths only"""
    for x in (Fraction(3), Fraction(10 ** 50), Fraction(1, 3), Fraction(1, 10 ** 50), Fraction(7, 2 ** 300)):
        lo, hi = elementary._ln_bracket(x)
        with localcontext() as ctx:
            ctx.prec = 100
            assert _decimal_of(lo) <= _decimal_of(x).ln() <= _decimal_of(hi)
        assert hi / lo <= Fraction(31, 10)


# C-FLOOR and the sin/cos split

def _arb_floor_over_pi(x: Fraction, offset: Fraction, prec: int) -> int:
    flint.ctx.prec = prec
    return _floor_of(_arb(x) / flint.arb.pi() - _arb(offset))


@pytest.mark.parametrize('offset', [Fraction(0), Fraction(1, 2), Fraction(-1, 2)])
def test_floor_over_pi_against_arb(offset):
    rnd = random.Random(5)
    xs = [Fraction(1), Fraction(-1), Fraction(3), Fraction(-4), Fraction(22, 7), Fraction(10 ** 30), Fraction(-10 ** 30) + Fraction(1, 3),
          Fraction(1, 10 ** 40), Fraction(-3, 10 ** 40)]
    # next to multiples of pi, on both sides, close enough to need more than the first precision
    for k in (-3, -1, 1, 2, 7, 1000):
        flint.ctx.prec = 400
        near = Fraction(_floor_of(flint.arb.pi() * _arb(k + offset) * (1 << 300)), 1 << 300)
        xs += [near, near + Fraction(1, 1 << 290), near - Fraction(1, 1 << 290)]
    xs += [Fraction(rnd.getrandbits(80) - 2 ** 79, rnd.getrandbits(40) + 1) for _ in range(30)]
    for x in xs:
        if x == 0:
            continue
        k, on_it = elementary.floor_over_pi(x, offset)
        assert not on_it
        assert k == _arb_floor_over_pi(x, offset, 600), (x, offset)


def test_floor_over_pi_of_zero_and_a_long_x():
    assert elementary.floor_over_pi(0, Fraction(0)) == (0, True)
    assert elementary.floor_over_pi(0, Fraction(1, 2)) == (-1, False)
    x = Fraction(10 ** 100000)
    k, on_it = elementary.floor_over_pi(x, Fraction(1, 2))
    assert not on_it
    assert k == _arb_floor_over_pi(x, Fraction(1, 2), 332256 + 200)


def _contains(pair, ball: 'flint.arb', p: int) -> bool:
    """the enclosure (lo, hi) at p bits (ints, in units of 2**-p) holds the (irrational) value of a ball tight enough to have a floor"""
    fl = _floor_of(ball * (1 << p))
    return pair[0] <= fl and fl + 1 <= pair[1]


def _contains_fractions(pair, ball: 'flint.arb', p: int) -> bool:
    return _contains((math.floor(pair[0] * (1 << p)), math.ceil(pair[1] * (1 << p))), ball, p)


@pytest.mark.parametrize('x', [Fraction(3, 4), -Fraction(3, 4), Fraction(3, 4) + Fraction(1, 10 ** 9), Fraction(1, 3), Fraction(-2, 3),
                               Fraction(1, 10 ** 30), Fraction(7, 10), Fraction(8, 10), Fraction(1), Fraction(-5), Fraction(1000),
                               Fraction(10 ** 40) + Fraction(1, 3), Fraction(-10 ** 25), Fraction(355, 113)])
def test_sin_cos_split_encloses(x):
    for p in (64, 200):
        flint.ctx.prec = p + 300
        s, c = elementary._sin_cos(x, p)
        assert _contains(s, _arb(x).sin(), p), (x, p)
        assert _contains(c, _arb(x).cos(), p), (x, p)


def test_round_half_even_is_round():
    """the integer k of `_sin_cos` is `round`'s, ties to the even one (any k would be sound; this keeps it the same k)"""
    rnd = random.Random(3)
    cases = [(n, d) for d in (1, 2, 3, 4, 6, 10) for n in range(-40, 41)]
    cases += [(rnd.randint(-10 ** 30, 10 ** 30), rnd.randint(1, 10 ** 12)) for _ in range(300)]
    cases += [(2 * j + 1, 2) for j in range(-30, 30)] + [(d * (2 * j + 1), 2 * d) for d in (5, 10 ** 20) for j in range(-5, 5)]
    for num, den in cases:
        assert elementary._round_half_even(num, den) == round(Fraction(num, den)), (num, den)


# asin near +-1

@pytest.mark.parametrize('x', [1 - Fraction(1, 2 ** 20), 1 - Fraction(1, 10 ** 30), Fraction(-1) + Fraction(1, 2 ** 300), Fraction(51, 100),
                               Fraction(-51, 100), Fraction(1, 2) + Fraction(1, 2 ** 80), Fraction(1, 2), Fraction(-1, 2), Fraction(1, 3),
                               Fraction(3, 5), Fraction(-99, 100)])
def test_asin_encloses_on_both_routes(x):
    for p in (64, 300):
        flint.ctx.prec = p + 400
        assert _contains_fractions(elementary._enclose('asin', x, p), _arb(x).asin(), p), (x, p)


# THE FORMER STALLS: one subprocess each, under a time bound

_BOUNDS = {  # seconds: what each took before is in the name's comment; a bound is a few times what it takes now, and below what it took
    'floor_over_pi(10**100000)': 5,  # 8 s
    'sin(10**100000)': 5,  # 8 s
    'cbrt(10**10**6)': 20,  # 32 s
    'rootn(7**10**6, 1000)': 20,  # over 60 s
    '_ln_bracket(2 - 2**-2000000)': 10,  # 19 s
    'asin(1 - 2**-400000)': 8,  # 14 to 32 s
    '_pi(332256)': 5,  # 7 s
}
_STALLS = {
    'floor_over_pi(10**100000)': ('print(elementary.floor_over_pi(10 ** 100000, Fraction(0))[0])',
                                  lambda out: _big(out) == _arb_floor_over_pi(Fraction(10 ** 100000), Fraction(0), 332256 + 200)),
    'sin(10**100000)': ('print(elementary.rounded("sin", Fraction(10 ** 100000), 0))',
                        lambda out: float(out) == _nearest(lambda: _arb(Fraction(10 ** 100000)).sin(), 332256 + 200)),
    'cbrt(10**10**6)': ('print(elementary.rounded("cbrt", Fraction(10 ** 10 ** 6), -1), elementary.rounded("cbrt", Fraction(10 ** 10 ** 6), 1))',
                        lambda out: out == '1.7976931348623157e+308 inf'),  # 10**333333 is past the doubles
    'rootn(7**10**6, 1000)': ('print(elementary.exact("rootn", Fraction(7 ** 10 ** 6), 1000) == 7 ** 1000, '
                              'elementary.rounded("rootn", Fraction(7 ** 10 ** 6), 1, 1000))',
                              lambda out: out == 'True inf'),
    '_ln_bracket(2 - 2**-2000000)': ('lo, hi = elementary._ln_bracket(2 - Fraction(1, 2 ** 2000000)); print(float(lo), float(hi), hi / lo <= Fraction(31, 10))',
                                     lambda out: out.endswith('True') and 0.6 < float(out.split()[0]) < float(out.split()[1]) < 0.9),
    'asin(1 - 2**-400000)': ('print(elementary.rounded("asin", 1 - Fraction(1, 2 ** 400000), -1), elementary.rounded("asin", 1 - Fraction(1, 2 ** 400000), 1))',
                             lambda out: out == '1.5707963267948966 1.5707963267948968'),
    '_pi(332256)': ('lo, hi = elementary._pi(332256); print(hi - lo <= 4, lo.bit_length())',
                    lambda out: out == 'True 332258'),
}


def _big(text: str) -> int:
    """`int(text)` past python's int-str limit, restoring the limit after: other modules' doctests rely on it"""
    limit = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        return int(text)
    finally:
        sys.set_int_max_str_digits(limit)


def _nearest(ball, prec: int) -> float:
    """the double nearest the midpoint of the ball `ball()` computes at `prec` bits (a ball this tight has one)"""
    flint.ctx.prec = prec
    return float(ball().mid())


@pytest.mark.parametrize('name', list(_STALLS))
def test_a_former_stall_returns_within_a_bound(name):
    """a regression is a `TimeoutExpired` (red), not a hang: each took 7 to 60 s or more before (2026-12-08), and now at most a second or two"""
    code = ('import sys, warnings\nsys.set_int_max_str_digits(0)\nwarnings.simplefilter("ignore")\nfrom fractions import Fraction\n'
            'from multiinterval import elementary\n' + _STALLS[name][0] + '\n')
    r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=_BOUNDS[name])
    assert r.returncode == 0, r.stderr
    assert _STALLS[name][1](r.stdout.strip()), (name, r.stdout[:200])
