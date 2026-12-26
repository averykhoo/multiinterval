"""
all-float operands to nearest: a gap only where the exact result has one (IV-72, D-158)

each box is rounded before the union, and two boxes that overlap by less than an ulp can both end open at one double.
the oracle below shares nothing with the library: it computes every box's exact image with Fractions (`%` by clipping
the polygon of each quotient), unions them itself, and says which doubles a rounded union may leave out.
"""
import math
import operator
import warnings
from fractions import Fraction

import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import strategies as st

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval

INF = math.inf
P = MultiInterval.parse


# THE ORACLE: pieces are (lo, lo_closed, hi, hi_closed), Fractions or ±inf

def fractions(pieces):
    return [(Fraction(lo), lc, Fraction(hi), hc) for lo, lc, hi, hc in pieces]


def flipped(p):
    lo, lc, hi, hc = p
    return -hi, hc, -lo, lc


def signed(pieces):
    """each piece cut into its negative part, its 0 and its positive part, as (sign, the part's absolute values)"""
    for lo, lc, hi, hc in pieces:
        if lo < 0:
            yield -1, flipped((lo, lc, min(hi, Fraction(0)), hc and hi < 0))
        if lo < 0 < hi or (lo == 0 and lc) or (hi == 0 and hc):
            yield 0, None
        if hi > 0:
            yield 1, (max(lo, Fraction(0)), lc and lo > 0, hi, hc)


ZERO = (Fraction(0), True, Fraction(0), True)


def add(xs, ys):
    return [(a + c, ac and cc, b + d, bc and dc) for a, ac, b, bc in xs for c, cc, d, dc in ys]


def sub(xs, ys):
    return add(xs, [flipped(y) for y in ys])


def mul(xs, ys):
    out = []
    for s, x in signed(xs):
        for t, y in signed(ys):
            if s * t == 0:
                out.append(ZERO)
                continue
            p = (x[0] * y[0], x[1] and y[1], x[2] * y[2], x[3] and y[3])
            out.append(p if s == t else flipped(p))
    return out


def div(xs, ys):
    out = []
    for s, x in signed(xs):
        for t, y in signed(ys):
            if t == 0:
                continue  # only ±inf, which no finite gap turns on
            if s == 0:
                out.append(ZERO)
                continue
            p = (x[0] / y[2], x[1] and y[3], x[2] / y[0] if y[0] else INF, x[3] and y[1])
            out.append(p if s == t else flipped(p))
    return out


def clip(polygon, f):
    """the part of a convex polygon where the linear f is >= 0"""
    out = []
    for i, p in enumerate(polygon):
        q = polygon[i - 1]
        fp, fq = f(p), f(q)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fq / (fq - fp)
            out.append((q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])))
        if fp >= 0:
            out.append(p)
    return out


def mean(points):
    return tuple(sum(c) / len(points) for c in zip(*points))


def mod(xs, ys):
    """one polygon per quotient k: x in the piece, y in the piece, 0 <= x - k y < y (for y > 0)"""
    out = []
    for t, y in signed(ys):
        if t == 0:
            continue
        for x in xs:
            a, ac, b, bc = x if t > 0 else flipped(x)
            c, cc, d, dc = y
            quotients = [math.floor(u / v) for u in (a, b) for v in (c, d)]
            for k in range(min(quotients), max(quotients) + 1):
                rules = [(lambda p: p[0] - a, ac), (lambda p: b - p[0], bc), (lambda p: p[1] - c, cc),
                         (lambda p: d - p[1], dc), (lambda p: p[0] - k * p[1], True),
                         (lambda p: (k + 1) * p[1] - p[0], False)]

                def holds(p):
                    return all(f(p) >= 0 if closed else f(p) > 0 for f, closed in rules)

                polygon = [(a, c), (b, c), (b, d), (a, d)]
                for f, _ in rules:
                    polygon = clip(polygon, f)
                if not polygon or not holds(mean(list(set(polygon)))):
                    continue  # a convex set is empty unless the middle of its closure is in it
                values = [u - k * v for u, v in polygon]
                ends = []
                for v in (min(values), max(values)):
                    face = list({p for p, w in zip(polygon, values) if w == v})
                    ends += [v, any(holds(p) for p in (*face, mean(face)))]
                p = tuple(ends)
                out.append(p if t > 0 else flipped(p))
    return out


EXACT = {'add': add, 'sub': sub, 'mul': mul, 'div': div, 'mod': mod}
OPS = {'add': operator.add, 'sub': operator.sub, 'mul': operator.mul, 'div': operator.truediv, 'mod': operator.mod}


def union(pieces):
    """sorted, disjoint, merged where they share or touch at an attained point"""
    out = []
    for lo, lc, hi, hc in sorted(pieces, key=lambda p: (p[0], not p[1])):
        if out and (lo < out[-1][2] or (lo == out[-1][2] and (lc or out[-1][3]))):
            if hi > out[-1][2]:
                out[-1][2:] = [hi, hc]
            elif hi == out[-1][2]:
                out[-1][3] = out[-1][3] or hc
        else:
            out.append([lo, lc, hi, hc])
    return [tuple(p) for p in out]


def rounded(p):
    lo, lc, hi, hc = p
    lo, hi = float(lo), float(hi)
    return (lo, True, hi, True) if lo == hi else (lo, lc, hi, hc)


def expected(boxes, answers=()):
    """
    the union of the rounded boxes and of python's own answers for closed operand ends, and with it each double at which
    one piece of the exact result is left cut in two, and each at which two pieces end
    """
    whole = [rounded(p) for p in union(boxes)]
    pieces = union([*map(rounded, boxes), *((v, True, v, True) for v in answers)])
    cuts = [p[2] for p, q in zip(pieces, pieces[1:]) if p[2] == q[0]]
    false = [d for d in cuts if any(p[2] == d and lo <= p[0] and d < hi for p in pieces for lo, _, hi, _ in whole)]
    return pieces, [d for d in false if any(lo < d < hi for lo, _, hi, _ in whole)], cuts


def closed_where_held(pieces, exact):
    """D-175: each finite end of the rounded pieces closed where that double is in the exact union `exact`"""
    def held(d):
        return abs(d) != INF and any(lo < d < hi or (d == lo and lc) or (d == hi and hc) for lo, lc, hi, hc in exact)
    return union([(lo, lc or held(lo), hi, hc or held(hi)) for lo, lc, hi, hc in pieces])


def ends(m):
    return [(p.inf, p.inf_closed, p.sup, p.sup_closed) for p in m.pieces]


def built(pieces):
    out = MultiInterval()
    for lo, lc, hi, hc in pieces:
        out = out | MultiInterval(lo, hi, start_closed=lc, end_closed=hc)
    return out


def quiet(f, *args):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return f(*args)


def finite_flags(pieces):
    """no flag at ±inf (a pole's attainment is not this file's subject), and no piece that is ±inf alone"""
    return [(lo, lc or abs(lo) == INF, hi, hc or abs(hi) == INF) for lo, lc, hi, hc in pieces if lo != hi or abs(lo) != INF]


def closed_ends(pieces):
    return [v for lo, lc, hi, hc in pieces for v, closed in ((lo, lc), (hi, hc)) if closed]


def check(name, xs, ys):
    """the result is that union with its false gaps filled and no other; returns (false, real) gaps"""
    a, b = built(xs), built(ys)
    result = quiet(OPS[name], a, b)
    answers = [OPS[name](x, y) for x in closed_ends(xs) for y in closed_ends(ys)
               if name != 'mod' and (y or name != 'div')]  # `%` can miss one at an outer end
    boxes = EXACT[name](fractions(xs), fractions(ys))
    rounded_boxes, false, cuts = expected(boxes, answers)
    want = closed_where_held(union([*rounded_boxes, *((d, True, d, True) for d in false)]), union(boxes))
    want, got = finite_flags(want), finite_flags(ends(result))
    if name == 'mod':  # an attained remainder a hair inside an open end can round onto it, and which box shows it
        # turns on how the boxes are cut: no flag but where two pieces end, and a gap the exact result has stays
        want, got = ([(lo, lc and lo in cuts, hi, hc and hi in cuts) for lo, lc, hi, hc in pieces] for pieces in (want, got))
    assert got == want, (name, str(a), str(b), false)
    return len(false), len(cuts) - len(false)


# floats whose sums, products and remainders often fall within an ulp of each other
NUMBERS = (0.0, 0.1, 0.3, 0.5, 1.0, 1.1, 1.5, 2.0, 2.5, 3.0, 4.4, 7.9, 9.6, 1e-20, 1e-17,
           math.nextafter(1.0, 0.0), math.nextafter(1.0, 2.0), math.nextafter(2.0, 0.0), math.nextafter(0.1, 1.0))
numbers = st.one_of(st.sampled_from(NUMBERS + tuple(-v for v in NUMBERS[1:])),
                    st.integers(-90, 90).map(lambda n: n / 10), st.floats(-10, 10).filter(lambda v: abs(v) > 1e-30))
divisors = numbers.filter(lambda v: abs(v) >= 0.1)


def piece_lists(ends_from, one_sign=False):
    def piece(v):
        lo, hi = sorted(v[:2])
        if one_sign and lo < 0 < hi:
            lo, hi = sorted((-lo, hi))
        return (lo, True, hi, True) if lo == hi else (lo, v[2], hi, v[3])
    return st.lists(st.tuples(ends_from, ends_from, st.booleans(), st.booleans()).map(piece), min_size=1, max_size=3)


def disjoint(pieces):
    """as the set holds them, so that the oracle's boxes are the library's"""
    return ends(built(pieces))


@pytest.mark.parametrize('name', ['add', 'sub', 'mul', 'div'])
@given(xs=piece_lists(numbers), ys=piece_lists(numbers))
@example(xs=[(-1e-20, False, 1.0, False)], ys=[(0.0, True, 0.0, True), (1.0, True, 1.0, True)])
@example(xs=[(-3.2, True, 0.3, False)], ys=[(-2.5, False, 4.4, True), (7.9, False, 9.6, True)])
@example(xs=[(1.0, True, 2.0, True)], ys=[(-1.0, True, 1.0, True)])
def test_arithmetic_has_a_gap_only_where_the_exact_result_has_one(name, xs, ys):
    check(name, disjoint(xs), disjoint(ys))


@given(xs=piece_lists(numbers), ys=piece_lists(divisors, one_sign=True))
@example(xs=[(-1e-20, False, 1.0, False)], ys=[(1.0, True, 1.0, True), (2.0, True, 2.0, True)])
def test_modulo_has_a_gap_only_where_the_exact_result_has_one(xs, ys):
    check('mod', disjoint(xs), disjoint(ys))


PINNED = [
    ('(-1e-20, 1.0)', operator.add, '[0.0] | [1.0]', 1.0),
    ('(0.1, 0.2)', operator.sub, '[0.9] | [1.0]', -0.8),
    ('(0.1, 0.3)', operator.mul, '[1.0] | [2.9999999999999996]', 0.3),
    ('(0.1, 0.3)', operator.truediv, '[0.03333333333333334] | [0.1]', 3.0),
    ('(-0.2, -0.1) | (2.9, 2.95)', operator.mod, '[3.0]', 2.9),
]
positive = st.one_of(st.integers(1, 90).map(lambda n: n / 10), st.floats(0.1, 9))


@pytest.mark.parametrize('name', ['add', 'sub', 'mul', 'div'])
@given(low=positive, width=positive, first=positive)
@example(low=1.7, width=0.1, first=0.3)
def test_two_boxes_that_meet_at_one_double(name, low, width, first):
    """the second scalar is solved for, so that its box starts where the first one's ends, give or take the rounding:
    about a third of these have a false gap, a third a real one of one double"""
    high = low + width
    a, b, c = Fraction(low), Fraction(high), Fraction(first)
    second = float({'add': b + c - a, 'sub': a - b + c, 'mul': b * c / a, 'div': a * c / b}[name])
    check(name, [(low, False, high, False)], disjoint([(v, True, v, True) for v in (first, second)]))


@given(y=st.integers(1, 9).map(float), part=st.floats(0.01, 0.45), sign=st.sampled_from([1, -1]))
@example(y=7.0, part=0.1, sign=1)
def test_two_remainders_that_meet_at_one_double(y, part, sign):
    """`-v % y` is y - v, rounded, and the second piece starts at that double"""
    v = part * y
    start = float(Fraction(y) - Fraction(v))
    xs = [(-(v + y) / 2, False, -v, False), (start, False, (start + y) / 2, False)]
    if sign < 0:
        xs = [flipped(x) for x in xs]
    check('mod', disjoint(xs), [(sign * y, True, sign * y, True)])


def test_the_pinned_gaps_are_filled():
    assert P('(-1e-20, 1.0)') + (MultiInterval(0.0) | MultiInterval(1.0)) == P('(-1e-20, 2.0)')
    assert P('[-3.2, 0.3)') + P('(-2.5, 4.4] | (7.9, 9.6]') == P('(-5.7, 9.9)')
    # (a, op, b, the double the boxes leave out)
    for a, op, b, missing in PINNED:
        got = op(P(a), P(b))
        assert len(got.pieces) == 1, (a, op, b, str(got))
        assert missing in got


def test_a_gap_the_exact_result_has_stays():
    assert str(P('(0.0, 1.0)') + (MultiInterval(0.0) | MultiInterval(1.0))) == '{ (0.0, 1.0) , (1.0, 2.0) }'
    # exact ends either side of the double 1.0, a real sliver between them
    got = P('(-1.0, 1.0)') + (MultiInterval(-1e-20) | MultiInterval(2.0))
    assert len(got.pieces) == 2
    assert 1.0 not in got


def test_the_outward_class_is_unchanged():
    """it never had such a gap: its ends move apart"""
    got = OutwardMultiInterval.parse('(-1e-20, 1.0)') + (OutwardMultiInterval(0.0) | OutwardMultiInterval(1.0))
    assert len(got.pieces) == 1
    assert 1.0 in got


# THE FURTHER OPS

@given(xs=piece_lists(numbers), distance=numbers.map(abs))
@example(xs=[(-4.1, False, 4.0, False), (4.0, False, 8.5, True)], distance=1e-23)
def test_expand_is_adding_the_interval(xs, distance):
    xs = disjoint(xs)
    boxes = add(fractions(xs), fractions([(-distance, True, distance, True)]))
    pieces, false, _ = expected(boxes)
    assert ends(built(xs).expand(distance)) == closed_where_held([*pieces, *((d, True, d, True) for d in false)],
                                                                 union(boxes))


def values(m):
    """the ends without their flags: a closed end of one piece that rounds onto the other's end closes it"""
    return [(p.inf, p.sup) for p in m.pieces]


@pytest.mark.parametrize('name, reach', [('cosh', 10), ('sech', 10), ('cos', 3.1), ('sec', 1.5)])
@given(xs=piece_lists(numbers))
@example(xs=[(-0.1, False, 0.0, True), (math.nextafter(0.1, 0.0), False, 1.0, False)])
def test_an_even_function_is_the_function_of_the_absolute_values(name, reach, xs):
    """|x| of a float is exact, so `abs(a)` is the exact union the pieces of f(a) are to follow"""
    a = built(xs) & MultiInterval(-reach, reach)
    if a:
        assert values(getattr(a, name)()) == values(getattr(abs(a), name)())


@given(xs=piece_lists(numbers.map(lambda v: v * 1e-162)), n=st.sampled_from([2, 4, -2]))
@example(xs=[(-3e-162, False, -1e-162, True), (math.nextafter(3e-162, 0.0), False, 1e-160, False)], n=2)
def test_an_even_power_is_the_power_of_the_absolute_values(xs, n):
    """two doubles have squares that round to one only where these are subnormal"""
    a = built(xs)
    assert values(quiet(operator.pow, a, n)) == values(quiet(operator.pow, abs(a), n))


@given(ys=piece_lists(numbers), xs=piece_lists(numbers.map(abs).filter(bool)))
@example(ys=[(1.2, False, 2.0, False)], xs=[(3.24, True, 3.24, True), (5.4, True, 5.4, True)])
def test_atan2_has_no_more_pieces_than_the_exact_quotient(ys, xs):
    """in the right half plane the angle rises with y / x"""
    assert len(built(ys).atan2(built(xs)).pieces) <= len(union(div(fractions(disjoint(ys)), fractions(disjoint(xs)))))


@given(xs=piece_lists(numbers.map(abs).filter(lambda v: v > 0.05)), ys=st.lists(st.integers(-3, 3), min_size=1, max_size=3))
@example(xs=[(1.5, False, 1.7, False), (2.8899999999999997, False, 3.8899999999999997, False)], ys=[1, 2])
def test_pow_has_no_more_pieces_than_the_exact_powers(xs, ys):
    exact = []
    for lo, lc, hi, hc in fractions(disjoint(xs)):
        for n in ys:
            exact.append((lo ** n, lc, hi ** n, hc) if n > 0 else (hi ** n, hc, lo ** n, lc) if n else (1, True, 1, True))
    exponents = built([(float(n), True, float(n), True) for n in ys])
    assert len((built(xs) ** exponents).pieces) <= len(union(exact))


def test_a_repair_stops_before_a_later_real_gap():
    a = MultiInterval(-1e-20, 1.0, start_closed=False, end_closed=False)
    result = a + MultiInterval(0.0).union(MultiInterval(1.0), MultiInterval(5.0))
    assert repr(result) == repr(MultiInterval.parse('{ (-1e-20, 2.0) , [5.0, 6.0) }'))  # 5.0 is above 5 - 1e-20 (D-175)
