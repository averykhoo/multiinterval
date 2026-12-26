"""
IV-109, D-176: to nearest, a reverse op is the rounding of the solutions that lie in x. a double at an end of x (the
one a closed double end is, or an int or Fraction end rounds to) stays only if a solution in x rounds to it, so with
float operands the result is empty exactly when no solution lies in x

* examples: the calls that are now empty, those that are unchanged, and `op_rev(c) & x`
* properties against exact oracles (Fractions; MPFR at 4000 bits), x with ends a few doubles from solutions, in one
  piece or two: empty iff no solution in x, and every double of the result at an end of x has a solution rounding to it
* what does not change: the outward class, exact operands, no x
"""
import math
import warnings
from fractions import Fraction as F

import pytest
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval as D
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import kernel
from multiinterval import reverse
from multiinterval.errors import PrecisionLimitWarning
from multiinterval.reverse import abs_rev
from multiinterval.reverse import cos_rev
from multiinterval.reverse import cosh_rev
from multiinterval.reverse import mul_rev
from multiinterval.reverse import pow_rev1
from multiinterval.reverse import pow_rev2
from multiinterval.reverse import pown_rev
from multiinterval.reverse import sin_rev
from multiinterval.reverse import sqr_rev
from multiinterval.reverse import tan_rev
from tests.test_mixed_reverse_ends import BITS
from tests.test_mixed_reverse_ends import OPS
from tests.test_mixed_reverse_ends import _beside
from tests.test_mixed_reverse_ends import _expected
from tests.test_mixed_reverse_ends import _fraction
from tests.test_mixed_reverse_ends import _gmpy2
from tests.test_mixed_reverse_ends import _mixed_sets
from tests.test_mixed_reverse_ends import _plain
from tests.test_mixed_reverse_ends import _rev
from tests.test_mixed_reverse_ends import _rounds
from tests.test_mixed_reverse_ends import _rounds_to
from tests.test_mixed_reverse_ends import _unreached
from tests.test_mixed_reverse_ends import _windows
from tests.test_mixed_reverse_ends import ids

M = MultiInterval
INF = math.inf
THIRD = 1 / 3  # below 1/3
ROOT = math.sqrt(2)  # above sqrt 2
BETWEEN = (F(THIRD) + F(1, 3)) / 2  # a number between the double THIRD and 1/3
NEXT = math.nextafter(THIRD, 1)


def _open(lo, hi, lo_closed=False, hi_closed=False):
    return M(lo, hi, start_closed=lo_closed, end_closed=hi_closed)


# EXAMPLES

@pytest.mark.parametrize('op, args', [
    (sin_rev, (0.5, 1e300)),
    (mul_rev, (3.0, 1.0, THIRD)),
    (mul_rev, (10.0, 1.0, 0.1)),
    (sqr_rev, (2.0, ROOT)),
    (cos_rev, (0.0, math.pi / 2)),
    (tan_rev, (1.0, math.atan(1.0))),
    (pow_rev1, (2.0, 2.0, ROOT)),
    (pow_rev2, (2.0, 3.0, math.log2(3))),
    (mul_rev, (3.0, 1.0, M(0.0, THIRD))),
    (sqr_rev, (2.0, M(ROOT, 2.0))),
    (mul_rev, (3.0, 1.0, M(0, BETWEEN))),
    (mul_rev, (3.0, 1.0, M(0, THIRD) | M(2))),
], ids=['sin far', 'mul third', 'mul tenth', 'sqr', 'cos', 'tan', 'pow1', 'pow2', 'x below', 'x above', 'fraction end',
        'two pieces'])
def test_no_solution_in_x_is_empty(op, args):
    assert op(*args) == M()


@pytest.mark.parametrize('got, wanted', [
    (lambda: sin_rev(M(-0.9, -0.8), 1e300), '[1e+300]'),  # sin(1e300) is -0.818
    (lambda: sin_rev(0.5, M(1e299, 1e300)), '[1e+299, 1e+300]'),  # solutions in x round to its ends
    (lambda: mul_rev(4.0, 1.0, 0.25), '[0.25]'),
    (lambda: sqr_rev(4.0, 2.0), '[2.0]'),
    (lambda: mul_rev(10, _open(1, 2), 0.1), '[0.1]'),  # D-26
    (lambda: mul_rev(3.0, M(0.9, 1.1), THIRD), '[0.3333333333333333]'),
    (lambda: mul_rev(3.0, 1.0, M(THIRD, 1.0)), '[0.3333333333333333]'),
    (lambda: mul_rev(3.0, 1.0, _open(THIRD, 1.0, hi_closed=True)), '[0.3333333333333333]'),  # D-26: leaves x
    (lambda: sqr_rev(2.0) & M(ROOT), '[1.4142135623730951]'),  # the answer before D-176, asked for by name
    (lambda: mul_rev(3.0, 1.0) & M(0.0, THIRD), '[0.3333333333333333]'),
], ids=['far, a solution', 'far, an interval', 'mul exact', 'sqr exact', 'D-26', 'an interval c', 'x above',
        'x open below', 'and x', 'mul and x'])
def test_what_stays(got, wanted):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', reverse.HullWarning)
        assert str(got()) == wanted


def test_a_d26_point_beyond_x_stays():
    c = M(-2.2e-309, 0, end_closed=False)
    assert str(pown_rev(c, -1, _open(-INF, -2))) == '[-inf]'


def test_a_hull_starts_at_the_first_solution_in_x():
    """D12: the end -2**52 of x has no solution rounding to it; one below x does"""
    with pytest.warns(reverse.HullWarning):
        result = tan_rev(1.0, M(-2 ** 52, -2 ** 52 + 7000))
    assert str(result) == '[-4503599627370493.0, -4503599627363497.0]'
    gmpy2 = _gmpy2()
    with gmpy2.context(precision=300):
        pi, t = gmpy2.const_pi(), gmpy2.atan(1)
        k = gmpy2.ceil((-2 ** 52 - t) / pi)
        assert float(k * pi + t) == result.inf
        assert float((k - 1) * pi + t) == -2.0 ** 52  # the solution that today's end came from


def test_the_next_double_is_still_found():
    """one solution below x rounds onto its closed end, one in x rounds onto its open end: D-26 keeps the second"""
    ulp = F(math.ulp(THIRD))
    c = M(3 * (F(THIRD) - ulp / 4)) | M(3 * (F(THIRD) + 3 * ulp / 4))
    assert mul_rev(3.0, c, _open(THIRD, NEXT, lo_closed=True)) == M(NEXT)


@pytest.mark.parametrize('op, c, x', [
    (cos_rev, M(-1.0, 0.0), M(math.pi / 2, (F(math.pi / 2) + F(1, 10 ** 30)))),  # pi/2 is above that
    (pown_rev, M(math.nextafter(1.0, 0), 1.0), M(F(8192, 8191))),
], ids=['a sliver of a gap', 'a number between two doubles'])
def test_between_two_doubles(op, c, x):
    """no solution in an x that holds no double but a closed end: the rounded preimage holds such an x, not the exact"""
    args = (c, -1, x) if op is pown_rev else (c, x)
    assert op(*args) == M()


def test_decorated():
    assert str(sqr_rev(D(M(2.0)), D(M(ROOT)))) == '{}_trv'
    assert str(mul_rev(D(M(4.0)), D(M(1.0)), D(M(0.25)))) == '[0.25]_trv'


def test_where_membership_is_not_known_the_double_stays(monkeypatch):
    monkeypatch.setattr(reverse, '_mul_solves', lambda *args: None)
    with pytest.warns(PrecisionLimitWarning) as seen:
        assert mul_rev(3.0, 1.0, M(THIRD)) == M(THIRD)
    assert len(seen) == 1
    with warnings.catch_warnings():
        warnings.simplefilter('error', PrecisionLimitWarning)
        with pytest.raises(PrecisionLimitWarning):
            mul_rev(3.0, 1.0, M(THIRD))


# UNCHANGED: the outward class, exact operands, no x

@pytest.mark.parametrize('op, args', [
    (mul_rev, (3.0, 1.0)), (sqr_rev, (2.0,)), (cos_rev, (0.0,)), (cosh_rev, (2.0,)), (abs_rev, (0.1,)),
], ids=['mul', 'sqr', 'cos', 'cosh', 'abs'])
def test_outward_is_the_preimage_and_x(op, args):
    x = OutwardMultiInterval(THIRD, ROOT)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', reverse.HullWarning)  # cos over every t is a hull
        everywhere = op(*args, OutwardMultiInterval(-100, 100))
    assert op(*args, x) == everywhere & x


def test_exact_operands():
    assert mul_rev(3, 1, M(0.0, THIRD)) == M()
    assert mul_rev(3, 1, M(0.0, BETWEEN)) == M()
    assert mul_rev(3, 1, M(0.0, 1.0)) == M(F(1, 3))
    # an end of x inside an irrational end's enclosure is kept as it is, as before
    q = (F(math.nextafter(ROOT, 0)) + F(ROOT)) / 2
    assert sqr_rev(2, M(0, q)) == _open(math.nextafter(ROOT, 0), q, hi_closed=True)


def test_no_x():
    assert str(mul_rev(3.0, 1.0)) == '[0.3333333333333333]'
    assert str(sqr_rev(2.0)) == '{ [-1.4142135623730951] , [1.4142135623730951] }'


# THE PROPERTIES

def _solutions(true, result, x, where):
    """`true` holds the exact solutions near x"""
    solutions = kernel.intersection(true, x.cuts)
    assert bool(result) == bool(solutions), f'{where}: the solutions in x are {M.from_cuts(solutions)!r}'
    extra = kernel.intersection(result.cuts, _unreached(true, x))
    assert not extra, f'{where} holds {M.from_cuts(extra)!r}, with no solution in x behind it'
    for d in (cut.value for cut in x.cuts):  # a double of x at its end that is itself a solution
        if abs(d) != INF and d == _beside(F(d), 0) and d in x and kernel.contains_point(true, F(d)):
            assert d in result, f'{where} leaves out the solution {d!r}'


@st.composite
def _holed(draw, x):
    """x, or x with a few doubles cut out of it, a second piece end beside its first"""
    if draw(st.booleans()) or x.inf == x.sup:
        return x
    mid = _beside((F(x.inf) + F(x.sup)) / 2 if abs(x.inf) != INF and abs(x.sup) != INF else F(1), 0)
    out = x - M(mid, _beside(F(mid), draw(st.integers(1, 3))), start_closed=draw(st.booleans()),
                end_closed=draw(st.booleans()))
    return out or x


@st.composite
def _float_sets(draw, name, n):
    """`_mixed_sets` with every end a double"""
    c = draw(_mixed_sets(name, n))
    cuts = [type(cut)(_beside(F(cut.value), 0) if abs(cut.value) != INF else cut.value, cut.side) for cut in c.cuts]
    pieces = [kernel.piece(lo.value, hi.value, lo.side.value < 0, hi.side.value > 0)
              for lo, hi in kernel.pairs(cuts) if lo.value < hi.value]
    return M.from_cuts(kernel.normalize(pieces))


@pytest.mark.parametrize('name, n', OPS, ids=ids)
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_empty_iff_no_solution_in_x(name, n, data):
    strategy = _float_sets if data.draw(st.booleans()) else _mixed_sets
    c = data.draw(strategy(name, n))
    if not _rounds(c):  # exact operands: an end of x inside an enclosure's slack is kept (not D-176's question)
        return
    x = data.draw(_holed(data.draw(_windows(name, n, c))))
    result = _rev(name, n, c, x)
    _solutions(_expected(name, n, c, x)[1], result, x, f'{name}_rev[{n}]({c!r}, {x!r}) = {result!r}')


def _ends_beside(draw, values):
    """an x of one or two pieces whose ends are a few doubles, or a part of one, from values"""
    ends = []
    for _ in range(draw(st.sampled_from((1, 2, 2, 4)))):
        t = draw(st.sampled_from(values))
        d = _beside(t, draw(st.integers(-2, 2)))
        ends.append(_plain(F(d) + F(math.ulp(d)) * draw(st.sampled_from((0, 0, 0, F(1, 4), F(-1, 4), F(1, 2))))))
    out = M()
    ends.sort()
    for lo, hi in zip(ends[::2], ends[1::2] or ends):
        out |= M(lo) if lo == hi else _open(lo, hi, draw(st.booleans()), draw(st.booleans()))
    return out or M(ends[0])


_POSITIVE = st.floats(0.01, 100)


@st.composite
def _narrow(draw):
    """a double, or a piece of a few doubles from one"""
    lo = draw(_POSITIVE)
    hi = _beside(F(lo), draw(st.sampled_from((0, 0, 1, 2, 10 ** 6))))
    return M(lo) if lo == hi else _open(lo, hi, draw(st.booleans()), draw(st.booleans()))


@settings(max_examples=300, deadline=None)
@given(data=st.data())
def test_mul_rev_empty_iff_no_solution_in_x(data):
    b = data.draw(_narrow())
    c = data.draw(_narrow()) | data.draw(st.one_of(st.just(M()), _narrow()))
    (lo_b, lo_b_closed, hi_b, hi_b_closed), = kernel.pieces(b.cuts)
    true = kernel.normalize([kernel.piece(F(lo) / F(hi_b), F(hi) / F(lo_b), lo_closed and hi_b_closed,
                                          hi_closed and lo_b_closed)
                             for lo, lo_closed, hi, hi_closed in kernel.pieces(c.cuts)])
    x = _ends_beside(data.draw, [F(cut.value) for cut in true])
    result = mul_rev(b, c, x)
    _solutions(true, result, x, f'mul_rev({b!r}, {c!r}, {x!r}) = {result!r}')


@pytest.mark.parametrize('op', ['pow_rev1', 'pow_rev2'])
@settings(max_examples=200, deadline=None)
@given(data=st.data())
def test_pow_empty_iff_no_solution_in_x(op, data):
    """`t ** base in c` (a root of c) and `base ** s in c` (a logarithm of c), c above 1"""
    gmpy2 = _gmpy2()
    base = data.draw(st.sampled_from((2.0, 3.0, 0.5 if op == 'pow_rev2' else 5.0)))
    c = data.draw(_narrow()) | data.draw(st.one_of(st.just(M()), _narrow()))
    c = M.from_cuts(c.cuts) + 1.0
    pieces = []
    for lo, lo_closed, hi, hi_closed in kernel.pieces(c.cuts):
        with gmpy2.context(precision=BITS):
            values = [gmpy2.rootn(gmpy2.mpfr(v), int(base)) if op == 'pow_rev1'
                      else gmpy2.log2(gmpy2.mpfr(v)) / gmpy2.log2(gmpy2.mpfr(base)) for v in (lo, hi)]
        ends = sorted(zip(map(_fraction, values), (lo_closed, hi_closed)))
        pieces.append(kernel.piece(ends[0][0], ends[1][0], ends[0][1], ends[1][1]) if ends[0][0] < ends[1][0]
                      else kernel.piece(ends[0][0], ends[0][0]))
    true = kernel.normalize(pieces)
    x = _ends_beside(data.draw, [F(cut.value) for cut in true])
    result = getattr(reverse, op)(base, c, x)
    _solutions(true, result, x, f'{op}({base!r}, {c!r}, {x!r}) = {result!r}')


def test_the_oracle_rounds_as_python_does():
    for v in (F(1, 3), F(10) ** 400, -F(2) ** 1024 + F(2) ** 970, F(1, 2 ** 1075)):
        try:
            d = float(v)
        except OverflowError:
            d = INF if v > 0 else -INF
        assert kernel.contains_point(_rounds_to(d), v), v


@pytest.mark.parametrize('c, x', [
    (M(0.0, INF), M(10 ** 400, 10 ** 401)), (M(0.0, INF), M(10 ** 400, INF)), (M(0.0, INF), M(1e308, INF)),
], ids=['exact ends past the doubles', 'to inf', 'a double end near the top'])
def test_an_end_of_x_cosh_cannot_evaluate(c, x):
    """whether a solution is at such an end is decided without enclosing cosh there"""
    assert cosh_rev(c, x) == x


@pytest.mark.parametrize('name', ['sin', 'cos', 'tan'])
@pytest.mark.parametrize('lo, hi', [(1, 2), (F(3, 2), F(8, 5)), (3, F(7, 2)), (F(1, 3), F(1, 2))])
def test_an_exact_end_of_c_beside_the_value_at_an_end(name, lo, hi):
    """
    `_ends_meet` orders f itself against an end of c that is no double, over a pole of tan and an extremum too. a c just
    past the value at an end of s, on the side f does not go, holds no value; just short of it, one
    """
    gmpy2 = _gmpy2()
    s = kernel.normalize([kernel.piece(F(lo), F(hi))])
    with gmpy2.context(precision=600):
        samples = [_fraction(getattr(gmpy2, name)(gmpy2.mpq(F(lo) + (F(hi) - F(lo)) * k / 400))) for k in range(401)]
    for value in (samples[0], samples[-1]):
        for offset in (F(-1, 10 ** 40), F(1, 10 ** 40)):
            c = value + offset
            # every piece of f's values between two samples that are near each other, a pole's jump left out
            wanted = c in samples or any(min(a, b) < c < max(a, b) for a, b in zip(samples, samples[1:])
                                         if abs(a - b) < 1)
            if name == 'tan' and not wanted and abs(c) > 2:
                continue  # steep beside a pole: the samples do not bracket it
            got = reverse._any(reverse._ends_meet(name, p, kernel.normalize([kernel.piece(c, c)]))
                               for p in kernel.pairs(s))
            assert got == wanted, (name, lo, hi, float(c))


# MANY PIECES (IV-97): what is asked at an end of x is asked of what lies about it

def _many(n, lo, hi):
    return M.from_pieces([(10 * i + lo, 10 * i + hi) for i in range(n)])


@pytest.mark.parametrize('call', [
    lambda n: abs_rev(M(0.0, 1e9), _many(n, 0.5, 7.5)),
    lambda n: sqr_rev(M(1.0, 1e9), _many(n, F(1, 7), F(5, 7))),
    lambda n: mul_rev(M(1.0, 3.0), M(1.0, 1e9), _many(n, F(1, 7), F(5, 7))),
    lambda n: mul_rev(3.0, _many(n, 3.0, 3.0), _many(n, 0.5, 1.0)),
    lambda n: sin_rev(M(-0.5, 0.5), _many(n, F(1, 7), F(5, 7))),
    # each x ends at the double nearest a solution, which is none: asked of what of x rounds to it
    lambda n: mul_rev(3.0, M.from_pieces([(30.0 * i + 1, 30.0 * i + 1) for i in range(n)]),
                      M.from_pieces([((30 * i + 1) / 3 - 0.1, (30 * i + 1) / 3) for i in range(n)])),
], ids=['abs', 'sqr, fraction ends', 'mul, fraction ends', 'mul, many c', 'sin', 'ends beside solutions'])
def test_many_pieces_of_x_take_no_sweep_of_them_all_for_each_end(monkeypatch, call):
    """what the sweeps read grows with the pieces, not with their square: ten times the pieces, ten times the work"""
    read = []
    sweep = kernel.sweep

    def counted(cut_tuples, *args, **kwargs):
        cut_tuples = tuple(cut_tuples)
        read.append(sum(map(len, cut_tuples)))
        return sweep(cut_tuples, *args, **kwargs)
    monkeypatch.setattr(kernel, 'sweep', counted)
    work = []
    for n in (30, 300):
        read.clear()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', reverse.HullWarning)
            call(n)
        work.append(sum(read))
    assert work[1] < 20 * work[0], work


# A SOLUTION AT A CLOSED END OF X that rounding left out

@pytest.mark.parametrize('c', [
    _open(1.0, 1.0000000000000002, lo_closed=True) | M(1.0000000000000004, F(9007199254740997, 9007199254740992)),
    _open(1, 1.0000000000000002, lo_closed=True) | M(1.0000000000000004, F(9007199254740997, 9007199254740992)),
], ids=['float', 'exact low end'])
def test_a_solution_at_a_closed_end_of_x_is_held(c):
    """a piece's end rounded onto the end of x and open there: the cut to x dropped the end, a solution, whole"""
    d = 0.7853981633974484  # tan(d) is in [1, 1.0000000000000002)
    gmpy2 = _gmpy2()
    with gmpy2.context(precision=300):
        assert 1 < gmpy2.tan(gmpy2.mpfr(d)) < 1.0000000000000002
    x = M(d, 0.7853981633974486)
    assert d in tan_rev(c, x)
    _check_tan(c, x)


def _check_tan(c, x):
    result = tan_rev(c, x)
    _solutions(_expected('tan', None, c, x)[1], result, x, f'tan_rev({c!r}, {x!r}) = {result!r}')


def test_a_hull_holds_a_solution_at_a_closed_end_of_x():
    """D12: the hull gets its ends from `_to_own_ends`; one over an x whose only solution is that end is the point"""
    c = _open(1.0, 1.0000000000000002, lo_closed=True)
    d = 0.7853981633974484
    with pytest.warns(reverse.HullWarning):
        result = tan_rev(c, M(d, 7000.0))
    assert result.inf == d and result.inf_closed


# TWO PIECES OF X BETWEEN ONE PAIR OF DOUBLES

def test_each_piece_of_x_in_a_gap_answers_for_itself():
    u = F(math.ulp(THIRD))
    # solutions in [THIRD + u/8, THIRD + 3u/5], which rounds to the doubles on both sides of the gap
    c = M(3 * (F(THIRD) + u / 8), 3 * (F(THIRD) + 3 * u / 5))
    solved = M(F(THIRD) + u / 6)
    other = M(F(THIRD) + 4 * u / 5)
    assert mul_rev(3.0, c, other) == M()
    assert mul_rev(3.0, c, solved | other) == mul_rev(3.0, c, solved)


def test_a_squeeze_that_cannot_tell_keeps_both_doubles(monkeypatch):
    """`_keep_squeezed`: a part whose solver gave up on both ends of its gap keeps both, as before it could ask"""
    c = _open(F(2476099, 2492906), 0.9932580690968694, lo_closed=True) \
        | M(F(559154583733425, 562949953421312), 0.9932580690968696)
    x = M(7.737796263485003, 12.737796263485002)
    assert 7.737796263485004 not in sin_rev(c, x)
    monkeypatch.setattr(reverse, '_trig_solves', lambda *args: False)
    assert 7.737796263485004 in sin_rev(c, x)
