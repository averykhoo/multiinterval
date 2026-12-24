"""
multiinterval.solver's `solve`: square systems in several variables (M16, H3's second part)

the oracle is constructed systems with every real zero known: `F(x) = A · G(B x + c)` with A and B
invertible integer matrices, c integers and `G_i(u) = Π_j g_ij(u_i)`, each factor `u - z` (z an int,
a fraction or a float), `u ** 2 - q` (q squarefree, a different q in each coordinate) or, not C¹ at
its zero, `abs(u - z)` or `(u - z).cbrt()`. since A and B are invertible, `F(x) = 0` iff `B x + c` is
a point of the grid of the factors' zeros, so the zeros are `B⁻¹ (u - c)` over the grid: exact
fractions, or `r + Σ a_q sqrt(q)` decided with arb (retried at a higher precision, `assume(False)`
past the last, as `tests/test_autodiff.py::_check`). the properties:
* soundness: every zero in the box is in a returned `RootBox`, whatever `tol` and `max_steps`
* a `RootBox` marked unique holds exactly one of the zeros
* each component connected and inside the input's; the boxes pairwise disjoint and sorted
and by example: simple zeros proved unique (irrational ones by krawczyk, on the box or on its
inflation; simple rational ones as exact points), the first step's split, the C¹ gate shown
necessary, the private helpers one rule at a time, n == 1 as `newton`, and the evaluation budgets
"""
import inspect
import math
from fractions import Fraction
from itertools import product

import pytest
from flint import arb
from flint import ctx
from hypothesis import assume
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import REALS
from multiinterval import DecoratedInterval
from multiinterval import Decoration
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval import set_dec
from multiinterval import solver
from multiinterval.autodiff import Dual
from multiinterval.autodiff import derivative
from multiinterval.autodiff import gradient
from multiinterval.solver import RootBox
from multiinterval.solver import newton
from multiinterval.solver import solve
from tests.test_autodiff import _arb
from tests.test_autodiff import _inside

M = MultiInterval
O = OutwardMultiInterval
D = DecoratedInterval
Q = Fraction
PRECISIONS = (200, 1000)
MAX = 1.7976931348623157e308


# THE ORACLE: CONSTRUCTED SYSTEMS

def _inverse(B):
    """B⁻¹ in Fractions (B invertible)"""
    n = len(B)
    A = [[Q(v) for v in row] + [Q(int(i == j)) for j in range(n)] for i, row in enumerate(B)]
    for c in range(n):
        p = next(r for r in range(c, n) if A[r][c] != 0)
        A[c], A[p] = A[p], A[c]
        A[c] = [v / A[c][c] for v in A[c]]
        for r in range(n):
            if r != c and A[r][c] != 0:
                f = A[r][c]
                A[r] = [a - f * b for a, b in zip(A[r], A[c])]
    return [row[n:] for row in A]


def _det(B):
    if len(B) == 1:
        return B[0][0]
    return sum((-1) ** j * B[0][j] * _det([row[:j] + row[j + 1:] for row in B[1:]]) for j in range(len(B)))


def _factor(kind, z):
    return {
        'lin': lambda u: u - z,
        'sq': lambda u: u ** 2 - z,
        'abs': lambda u: abs(u - z),
        'cbrt': lambda u: (u - z).cbrt(),
    }[kind]


def _roots(kind, z):
    """a factor's zeros, each (rational part, ((coefficient, q), ...)) for `r + Σ a sqrt(q)`"""
    if kind == 'sq':
        return [(Q(0), ((Q(s), z),)) for s in (1, -1)]
    return [(Q(z), ())]


def system(A, B, c, Z):
    """F and its zeros: `F(x) = A G(B x + c)`, `G_i` the product of the factors `Z[i]`"""
    n = len(B)

    def F(*x):
        u = [sum((B[i][j] * x[j] for j in range(n) if B[i][j]), 0) + c[i] for i in range(n)]
        g = []
        for i in range(n):
            y = 1
            for kind, z in Z[i]:
                y = _factor(kind, z)(u[i]) * y
            g.append(y)
        return tuple(sum((A[i][k] * g[k] for k in range(n) if A[i][k]), 0) for i in range(n))
    Binv = _inverse(B)
    zeros = set()
    for us in product(*[[r for kind, z in row for r in _roots(kind, z)] for row in Z]):
        point = []
        for k in range(n):
            rational = sum((Binv[k][j] * (us[j][0] - c[j]) for j in range(n)), Q(0))
            terms = {}
            for j in range(n):
                for a, q in us[j][1]:
                    terms[q] = terms.get(q, 0) + Binv[k][j] * a
            terms = tuple(sorted((a, q) for q, a in terms.items() if a))
            point.append(rational if not terms else (rational, terms))
        zeros.add(tuple(point))
    return F, zeros


def _member(v, s):
    """v in s: exact for a Fraction, by arb for `r + Σ a sqrt(q)`; None if arb cannot tell"""
    if isinstance(v, Q):
        return v in s
    rational, terms = v
    old = ctx.prec
    try:
        for prec in PRECISIONS:
            ctx.prec = prec
            ball = _arb(rational) + sum((_arb(a) * arb(q).sqrt() for a, q in terms), arb(0))
            verdict = _inside(s, ball)
            if verdict is not None:
                return verdict
    finally:
        ctx.prec = old
    return None


def _in_box(z, box):
    verdicts = [_member(v, s) for v, s in zip(z, box)]
    if False in verdicts:
        return False
    return None if None in verdicts else True


def _decided(verdict):
    if verdict is None:
        assume(False)  # arb could not tell at the last precision: reject the example
    return verdict


def check_roots(roots, xs, zeros):
    """every zero of the box xs is in a RootBox; a unique one holds exactly one zero; each component
    connected and inside xs; the boxes pairwise disjoint (in some coordinate) and sorted"""
    for z in zeros:
        if _decided(_in_box(z, xs)):
            assert any(_decided(_in_box(z, r.box)) for r in roots), ('lost', z, roots)
    for r in roots:
        assert len(r.box) == len(xs) and all(c.is_contiguous and c.issubset(x) for c, x in zip(r.box, xs)), r
        if r.unique:
            assert sum(_decided(_in_box(z, r.box)) for z in zeros) == 1, ('unique holds', r, zeros)
    for i, a in enumerate(roots):
        for b in roots[i + 1:]:
            assert any(p.isdisjoint(q) for p, q in zip(a.box, b.box)), (a, b)
    keys = [tuple(c.sort_key for c in r.box) for r in roots]
    assert keys == sorted(keys), roots


matrices = st.lists(st.integers(-2, 2), min_size=4, max_size=4).map(lambda v: [v[:2], v[2:]]).filter(
    lambda m: _det(m) != 0)
rational_zeros = st.one_of(st.integers(-3, 3), st.fractions(-3, 3, max_denominator=7),
                           st.floats(-3, 3, allow_nan=False, allow_infinity=False))


def _factors(qs, not_c1, most):
    kinds = [rational_zeros.map(lambda z: ('lin', z)), st.sampled_from(qs).map(lambda q: ('sq', q))]
    if not_c1:
        kinds += [rational_zeros.map(lambda z: ('abs', z)), rational_zeros.map(lambda z: ('cbrt', z))]
    return st.lists(st.one_of(*kinds), min_size=1, max_size=most)


def systems(not_c1=False, most=2):
    """(A, B, c, Z) for n = 2, up to `most` factors per coordinate; the square roots of coordinate 0
    and 1 apart (2, 3 against 5, 7)"""
    return st.tuples(matrices, matrices, st.lists(st.integers(-1, 1), min_size=2, max_size=2),
                     st.tuples(_factors((2, 3), not_c1, most), _factors((5, 7), not_c1, most)))


BOXES = [
    (M(-6, 6), M(-6, 6)),
    (M(-6, 6, start_closed=False, end_closed=False), M(-6, 6, end_closed=False)),
    (M(-6, -1) | M(1, 6), M(-6, 6)),
    (M(-2, 3), M(-3, 2)),  # integer faces, where zeros sit
]
SYSTEM_3 = ([[-2, 1], [-1, 1]], [[1, -1], [0, 2]], [1, 1], ([('lin', 2), ('lin', Q(-11, 5))], [('lin', 2), ('lin', -3)]))
SYSTEM_7 = ([[-2, 2], [-1, 0]], [[0, -2], [-1, -1]], [0, 1], ([('lin', Q(10, 3))], [('lin', Q(-1, 4)), ('lin', Q(-20, 3))]))
IDENTITY = [[1, 0], [0, 1]]


@settings(max_examples=10, deadline=None)
@given(systems(most=1), st.sampled_from(BOXES))
@example(SYSTEM_7, BOXES[0])   # a rational zero, (35/12, -5/3)
@example(SYSTEM_3, BOXES[0])   # four zeros on split faces: (-26/5, -2), (-27/10, 1/2), (-1, -2), (3/2, 1/2)
@example(SYSTEM_3, (M(-1, 2), M(-2, Q(1, 2))))   # zeros on the input's faces and corners
@example(([[1, 1], [1, -1]], IDENTITY, [0, 0], ([('lin', 1), ('lin', 1)], [('lin', 0)])), BOXES[0])  # a double zero
@example(([[1, 1], [1, -1]], IDENTITY, [0, 0], ([('lin', 1), ('lin', 1 + Q(1, 10 ** 12))], [('lin', 0)])), BOXES[0])  # two close zeros
@example(([[1, 0], [1, 1]], [[1, 1], [1, -1]], [0, 1], ([('sq', 2)], [('sq', 5), ('lin', 1)])), BOXES[0])  # irrational zeros
def test_every_zero_is_enclosed(params, xs):
    """one factor per coordinate when drawn (two in the examples), and max_steps=2000: soundness and
    the truth of the unique claims hold under any budget, and systems of two factors per coordinate
    have a tail of costly ones (4677 calls, 201 s, on 2026-09-28)"""
    F, zeros = system(*params)
    check_roots(solve(F, xs, max_steps=2000), xs, zeros)


@settings(max_examples=40, deadline=None)
@given(systems(not_c1=True), st.sampled_from(BOXES), st.integers(1, 30), st.sampled_from([1e-3, 1e-10, 0]))
@example(([[1, 0], [0, 1]], [[1, 1], [1, -1]], [0, 0], ([('abs', Q(1, 3))], [('cbrt', Q(1, 2)), ('lin', -1)])),
         BOXES[0], 30, 1e-3)
def test_every_zero_is_enclosed_on_a_budget(params, xs, max_steps, tol):
    """with factors not C¹ at their zeros too (`abs`, `cbrt`), which the gate keeps the step off:
    unbudgeted, they are bisected to tol, 500 to 1500 calls a system (2026-09-28), so they are drawn
    only here"""
    F, zeros = system(*params)
    check_roots(solve(F, xs, tol=tol, max_steps=max_steps), xs, zeros)


def test_three_variables():
    """one zero, (169/105, 134/105, -92/105), proved by krawczyk"""
    A = [[1, 0, 1], [0, 2, -1], [1, 1, 1]]
    B = [[1, -1, 0], [0, 1, 1], [1, 0, 2]]
    Z = ([('lin', Q(1, 3))], [('lin', Q(2, 5))], [('lin', Q(-1, 7))])
    F, zeros = system(A, B, [0, 0, 0], Z)
    xs = (M(-6, 6),) * 3
    roots = solve(F, xs)
    check_roots(roots, xs, zeros)
    assert len(roots) == len(zeros) == 1 and roots[0].unique


TWO_ZEROS_3 = {   # (the system, a bound on the calls of F: about 1.4x the count of 2026-12-22)
    'sqrt 2': (([[1, 0, 1], [0, 2, -1], [1, 1, 1]], [[1, -1, 0], [0, 1, 1], [1, 0, 2]], [0, 0, 0],
                ([('sq', 2)], [('lin', Q(2, 5))], [('lin', Q(-1, 7))])), 510),   # 363, was 3325
    'cyclic': (([[1, 1, 0], [0, 1, 1], [1, 0, 1]], [[1, 1, 0], [0, 1, 1], [1, 0, 1]], [0, 1, 0],
                ([('sq', 2)], [('lin', Q(2, 5))], [('lin', Q(-1, 7))])), 540),   # 386, was 766
}


@pytest.mark.parametrize('name', TWO_ZEROS_3)
def test_three_variables_two_zeros(name):
    """two zeros on [-6, 6]³, both proved, within a budget of calls (IV-15): over a box across the fold of
    `u ** 2 - 2` the preconditioned step does nothing, and F's own rows and the choice of the coordinate to
    split are what make it cheap"""
    params, budget = TWO_ZEROS_3[name]
    F, zeros = system(*params)
    xs = (M(-6, 6),) * 3
    counted = Counted(F)
    roots = solve(counted, xs)
    check_roots(roots, xs, zeros)
    assert len(roots) == len(zeros) == 2 and all(r.unique for r in roots), roots
    assert counted.calls <= budget


matrices_3 = st.lists(st.sampled_from([0, 1, -1, 2, -2]), min_size=9, max_size=9).map(
    lambda v: [v[:3], v[3:6], v[6:]]).filter(lambda m: _det(m) != 0)


@settings(max_examples=10, deadline=None)
@given(matrices_3, matrices_3, st.lists(st.integers(-1, 1), min_size=3, max_size=3),
       st.tuples(_factors((2, 3), False, 1), _factors((5, 7), False, 1), _factors((11, 13), False, 1)),
       st.sampled_from([M(-6, 6), M(-2, 3), M(-1, 4, end_closed=False)]), st.integers(1, 40))
def test_every_zero_of_three_variables_is_enclosed(A, B, c, Z, x, max_steps):
    """random n = 3 systems with up to eight known zeros, on a budget (a dense one can take over 1000
    calls): soundness and the truth of the unique claims hold under any (IV-15)"""
    F, zeros = system(A, B, c, Z)
    xs = (x,) * 3
    check_roots(solve(F, xs, max_steps=max_steps), xs, zeros)


# SIMPLE ZEROS, PROVED

S = 2 ** -0.5
IRRATIONAL = {
    'sqrt 2 on the diagonal': (lambda x, y: (x ** 2 - 2, y - x), [M(-10, 10)] * 2, [(-2 ** 0.5, -2 ** 0.5), (2 ** 0.5, 2 ** 0.5)]),
    'circle and line': (lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [M(-10, 10)] * 2, [(-S, -S), (S, S)]),
    'circle and line, the reals': (lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [REALS] * 2, [(-S, -S), (S, S)]),
    'circle and line, 1e300': (lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [M(-1e300, 1e300)] * 2, [(-S, -S), (S, S)]),
    'sphere': (lambda x, y, z: (x ** 2 + y ** 2 + z ** 2 - 1, x - y, y - 2 * z), [M(-3, 3)] * 3,
               [(-2 / 3, -2 / 3, -1 / 3), (2 / 3, 2 / 3, 1 / 3)]),
    'exp': (lambda x, y: (x.exp() - y, x + y - 2), [M(-5, 5)] * 2,
            [(0.44285440100238858, 2 - 0.44285440100238858)]),   # x = 2 - W(e ** 2), arb 2026-09-28
    'sin': (lambda x, y: ((x + y).sin(), x - 2 * y), [M(-4, 4)] * 2,
            [(-2 * math.pi / 3, -math.pi / 3), (0, 0), (2 * math.pi / 3, math.pi / 3)]),
    # one row pins a coordinate: gauss-seidel makes it degenerate or an ulp wide at once, so krawczyk
    # on the box can never prove it; the inflation, clipped to the box's region, does (critique B1)
    'pinned 1/4': (lambda x, y: (x ** 2 - 2, y - Q(1, 4)), [M(-10, 10)] * 2, [(-2 ** 0.5, 0.25), (2 ** 0.5, 0.25)]),
    'pinned 1/3': (lambda x, y: (x ** 2 - 2, 3 * y - 1), [M(-10, 10)] * 2, [(-2 ** 0.5, 1 / 3), (2 ** 0.5, 1 / 3)]),
    'pinned 0.1': (lambda x, y: (x ** 2 - 2, y - 0.1), [M(-10, 10)] * 2, [(-2 ** 0.5, 0.1), (2 ** 0.5, 0.1)]),
    'pinned circle': (lambda x, y: (x ** 2 + y ** 2 - 1, y - Q(1, 4)), [M(-3, 3)] * 2,
                      [(-15 ** 0.5 / 4, 0.25), (15 ** 0.5 / 4, 0.25)]),
    # the first step's row 0 pins x to [1/4], then its row 1 splits y at the gap around 0: the pieces'
    # regions must keep x wide, or the inflation cannot prove them
    'pinned, then split': (lambda x, y: (x - Q(1, 4), x ** 2 + y ** 2 - 4), [M(-3, 3)] * 2,
                           [(0.25, -63 ** 0.5 / 4), (0.25, 63 ** 0.5 / 4)]),
}


@pytest.mark.parametrize('name', IRRATIONAL)
def test_simple_zeros_are_proved_unique(name):
    """each zero in one unique RootBox, less than 1e-12 wide and within 1e-12 of it"""
    F, xs, zeros = IRRATIONAL[name]
    roots = solve(F, xs)
    assert len(roots) == len(zeros) and all(r.unique for r in roots), roots
    for r, z in zip(roots, zeros):
        for c, v in zip(r.box, z):
            assert c.wid() < 1e-12 and abs(float(c.mid()) - v) < 1e-12, (name, r, z)


EXACT = {
    'cusp': (lambda x, y: (x ** 2 - y, y - x ** 3), [M(-2, 2)] * 2, [(0, 0), (1, 1)]),
    'pole': (lambda x, y: (1 / x - y, x - y), [M(-2, 2)] * 2, [(-1, -1), (1, 1)]),
    'kink': (lambda x, y: (abs(x) + x / 2 - y, y - Q(1, 4)), [M(-1, 3), M(-1, 1)], [(Q(-1, 2), Q(1, 4)), (Q(1, 6), Q(1, 4))]),
    'sin at 0': (lambda x, y: ((x + y).sin(), x - 2 * y), [M(-4, 4)] * 2, [(0, 0)]),   # and two irrational ones
}


@pytest.mark.parametrize('name', EXACT)
def test_simple_rational_zeros_are_exact_points(name):
    """a zero at a simple rational, on a split face or where a coordinate became degenerate: output
    as the exact point, unique, by the simplest point of its converged box"""
    F, xs, zeros = EXACT[name]
    roots = solve(F, xs)
    if name != 'sin at 0':   # every zero rational
        check_roots(roots, xs, {tuple(Q(v) for v in z) for z in zeros})
    for z in zeros:
        assert RootBox(tuple(O(v) for v in z), True) in roots, (name, z, roots)


def test_the_first_step_splits_the_box():
    """J's (0, 0) entry over [-10, 10]² is [-20, 20]: gauss-seidel's row 0 is two pieces, so one
    step splits the box in two, no bisection (`newton`'s first step, one dimension up). each piece is then
    narrowed by F's own rows: `y - x`, linear, gives y the piece's x (IV-15)"""
    roots = solve(lambda x, y: (x ** 2 - 2, y - x), [M(-10, 10)] * 2, max_steps=1)
    assert roots == (RootBox((O.parse('[-10, -0.09999999999999999)'),) * 2, False),
                     RootBox((O.parse('(0.09999999999999999, 10]'),) * 2, False))


def test_a_split_cuts_the_regions_before_the_rows_narrow_the_pieces(monkeypatch):
    """`_regions` cuts between two pieces that differ in one coordinate, the split one. narrowed by F's own
    rows first they differ in x and in y, and a cut in the wrong one would give a region a zero that its box
    does not hold, for the inflation to prove there (IV-15)"""
    seen = []
    regions = solver._regions

    def spy(region, boxes):
        seen.append(boxes)
        return regions(region, boxes)
    monkeypatch.setattr(solver, '_regions', spy)
    roots = solve(lambda x, y: (x ** 2 - 2, y - x), [M(-10, 10)] * 2, max_steps=1)
    (a, b), = seen
    assert [p == q for p, q in zip(a, b)] == [False, True], seen
    assert all(p != q for p, q in zip(*(r.box for r in roots)))   # the rows did narrow both


# THE C¹ GATE

KINK = (lambda x, y: (abs(x) + x / 2 - y, y - Q(1, 4)), [M(-1, 3), M(-1, 1)], (Q(-1, 2), Q(1, 4)))
COUPLED = (lambda x, y: (abs(x) + y / 2 - Q(1, 4), y - x), [M(-1, 3)] * 2, (Q(-1, 2), Q(-1, 2)))


@pytest.mark.parametrize('F, xs, zero', [KINK, COUPLED])
def test_not_c1_is_not_stepped(F, xs, zero):
    """abs's derivative is def across 0: the gate keeps the step off, and both zeros are proved"""
    roots = solve(F, xs)
    assert len(roots) == 2 and all(r.unique for r in roots), roots
    assert any(all(v in c for v, c in zip(zero, r.box)) for r in roots)


@pytest.mark.parametrize('F, xs, zero', [KINK, COUPLED])
def test_not_c1_would_lose_a_zero(monkeypatch, F, xs, zero):
    """the sabotage the test above guards: the step run on a box where F is not C¹"""
    def smooth(F, box):
        return original(F, box)[0], True
    original = solver._jacobian
    monkeypatch.setattr(solver, '_jacobian', smooth)
    roots = solve(F, xs)
    assert not any(all(v in c for v, c in zip(zero, r.box)) for r in roots), roots


def test_a_jump_is_caught_by_the_value_decoration():
    """sign(x) with its derivative 0, a true enclosure of the derivative wherever there is one: only
    the value's decoration (def across the jump) says F is not C¹. `newton`'s test, one dimension up"""
    def step(x):
        return Dual(x.value.sign(), x.derivative * 0) if isinstance(x, Dual) else x.sign()
    roots = solve(lambda x, y: (step(x), y), [M(-1, 1)] * 2)
    assert RootBox((O(0), O(0)), True) in roots, roots


def test_c1_is_decided_on_the_closed_hull():
    """krawczyk's theorem is for a compact box: F must be C¹ on the closed hull, which holds a pole
    at an open end"""
    def F(x, y):
        return (1 / x, y)
    assert not solver._jacobian(F, (O(0, 1, start_closed=False), O(0, 1)))[1]
    J, smooth = solver._jacobian(F, (O(Q(1, 2), 1), O(0, 1)))
    assert smooth and J == ((O(-4, -1), O(0)), (O(0), O(1)))


# THE HELPERS, ONE RULE AT A TIME

I2 = ((O(1), O(0)), (O(0), O(1)))


@pytest.mark.filterwarnings('ignore::multiinterval.errors.EmptySetPropagationWarning')  # the empty K
def test_krawczyk_proves_only_inside_the_interior():
    """with Mx = I the K set is `m - b`, the zero of a linear F, so each condition shows alone"""
    m = (Q(1, 2), Q(1, 2))
    box = (O(0, 1), O(0, 1))
    assert solver._krawczyk(box, I2, (O(Q(1, 6)), O(Q(1, 4))), m)   # the zero (1/3, 1/4): inside
    assert not solver._krawczyk(box, I2, (O(Q(-1, 2)), O(Q(1, 4))), m)   # (1, 1/4): on the face
    assert not solver._krawczyk((O(0, 1), O(Q(1, 2))), I2, (O(Q(1, 6)), O(0)), m)  # a degenerate component
    assert not solver._krawczyk(box, I2, (O(), O(Q(1, 4))), m)   # an empty K
    # K on the closed hull: with Mx[0][0] = 0 the set K[0] is the box's component itself, which is
    # inside its own interior only if its open ends are kept
    open_box = (O(0, 1, start_closed=False, end_closed=False), O(0, 1))
    assert not solver._krawczyk(open_box, ((O(0), O(0)), (O(0), O(1))), (O(0), O(0)), m)
    # m off the midpoint, so m - b and m + b are not mirror images: the sign of b shows (review S1)
    q = (Q(1, 4), Q(1, 4))
    assert solver._krawczyk(box, I2, (O(Q(-1, 2)), O(0)), q)       # the zero (3/4, 1/4): inside
    assert not solver._krawczyk(box, I2, (O(Q(1, 2)), O(0)), q)    # the zero (-1/4, 1/4): outside


def test_gauss_seidel_step():
    box = (O(-3, 3), O(-3, 3))
    m = (0, 0)
    # row 0 narrows x to [1]; row 1's diagonal holds 0: two boxes, x as narrowed so far
    Mx = ((O(1), O(0)), (O(0), O(-1, 1)))
    assert solver._gauss_seidel(box, Mx, (O(-1), O(1)), m) == ((O(1), O(-3, -1)), (O(1), O(1, 3)))
    # an empty row drops the box: the step is intersected with the box
    assert solver._gauss_seidel(box, I2, (O(10), O(0)), m) == ()
    # mul_rev: [0] * t = [0] holds for every t, where [0] / [0] is empty (D7)
    Mx = ((O(0), O(0)), (O(0), O(1)))
    assert solver._gauss_seidel(box, Mx, (O(0), O(-1)), m) == ((O(-3, 3), O(1)),)
    # gauss-seidel, not jacobi: row 1 uses row 0's narrowing, x = [1] and y = -x
    Mx = ((O(1), O(0)), (O(1), O(1)))
    assert solver._gauss_seidel(box, Mx, (O(-1), O(0)), m) == ((O(1), O(-1)),)


@pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')
def test_by_rows():
    """by hand: row 0, `x + y = 1` (F(m) = 2 at m = (0, 3)), with y in [2, 4]
    gives x in [-3, -1]; an empty row drops the box; a gap leaves the hull"""
    one, wide, zero = O(1), O(-9, 9), O(0)
    J = ((one, one), (wide, wide))
    box = (O(-4, 4), O(2, 4))
    m = (0.0, 3.0)
    assert solver._by_rows(box, J, (O(2), O(0)), m) == (O(-3, -1), O(2, 4))
    assert solver._by_rows((O(0, 4), O(2, 4)), J, (O(6), O(0)), (1.0, 3.0)) is None   # x + y = 1, y >= 2, x >= 0
    assert solver._by_rows(box, ((zero, zero), (wide, wide)), (O(1), O(0)), m) is None   # 1 = 0
    # t * [-1, 1] = -1 on [0.5, 4]: t >= 1, the other side of the gap is outside; on [-4, 4] the hull is all
    assert solver._by_rows((O(0.5, 4), O(1)), ((O(-1, 1), zero), (zero, zero)), (O(1), O(0)), (0.0, 1.0)) == (O(1, 4), O(1))
    assert solver._by_rows((O(-4, 4), O(1)), ((O(-1, 1), zero), (zero, zero)), (O(1), O(0)), (0.0, 1.0)) == (O(-4, 4), O(1))
    huge = O(10 ** 400)
    assert solver._by_rows(box, ((huge, one), (wide, wide)), (O(2), O(0)), m) == box   # floats cannot tell: kept


small = st.fractions(-4, 4, max_denominator=8)


@settings(deadline=None)
@given(st.data(), st.integers(2, 3), st.booleans())
def test_by_rows_keeps_every_zero(data, n, every):
    """a zero z of the box with `F(m) + A (z - m) = 0` for a real A in J stays in it, whichever steps the
    floats choose (`every`: all of them); and the box only shrinks"""
    def around(v):
        return O(v - data.draw(st.sampled_from([0, Q(1, 9), 1, 5])), v + data.draw(st.sampled_from([0, Q(1, 9), 1, 5])))
    A = [[data.draw(small) for _ in range(n)] for _ in range(n)]
    z = [data.draw(small) for _ in range(n)]
    J = tuple(tuple(around(a) for a in row) for row in A)
    box = tuple(around(v) for v in z)
    m = tuple(float(c.mid()) if float(c.mid()) in c else v for c, v in zip(box, z))
    fm = tuple(O(-sum(a * (v - Q(p)) for a, v, p in zip(row, z, m))) for row in A)
    with pytest.MonkeyPatch.context() as patch:
        if every:
            patch.setattr(solver, '_foresee', lambda *args: True)
        narrowed = solver._by_rows(box, J, fm, m)
    assert narrowed is not None and all(v in c and c.issubset(b) for v, c, b in zip(z, narrowed, box)), narrowed


def test_choose_by_the_jacobian():
    """the coordinate that moves F most, rows scaled alike, is bisected; one under 1/8 of the widest only
    last; the widest where the jacobian is not finite"""
    def choice(box, J):
        return solver._choose(box, 0, J)[0]
    box = (O(1, 3), O(1, 2))
    assert choice(box, None) == 0
    assert choice(box, ((O(1), O(-8, 0)), (O(100), O(-900)))) == 1
    assert choice((O(1, 3), O(1, 1.125)), ((O(1), O(1000)), (O(1), O(1000)))) == 0
    assert choice(box, ((O(1), O(-8, math.inf)), (O(1), O(9)))) == 0
    assert choice(box, ((O(0), O(0)), (O(0), O(0)))) == 0


def test_inverse():
    """float gauss-jordan with partial pivoting; None where it cannot"""
    assert solver._inverse([[0.0, 1.0], [1.0, 0.0]]) == [[0.0, 1.0], [1.0, 0.0]]   # needs the row swap
    assert solver._inverse([[2.0, 0.0], [0.0, 4.0]]) == [[0.5, 0.0], [0.0, 0.25]]
    assert solver._inverse([[1.0, 2.0], [2.0, 4.0]]) is None
    assert solver._inverse([[math.inf, 0.0], [0.0, 1.0]]) is None


def test_precondition_falls_back_to_the_identity():
    """a midpoint beyond the doubles (an exact int end) cannot be a float: Y is the identity, which
    keeps the step valid, only weaker"""
    J = ((O(10 ** 400, 10 ** 401), O(0)), (O(0), O(1)))
    Mx, b = solver._precondition(J, (O(1), O(2)))
    assert Mx == J and b == (O(1), O(2))
    Mx, b = solver._precondition(((O(2), O(0)), (O(0), O(4))), (O(1), O(2)))
    assert Mx == I2 and b == (O(0.5), O(0.5))
    # an exact 0 of Y skips its term: 0 * [inf] is empty (D2), the real product 0 (review S6)
    assert solver._combine((0.0, 1.0), (O(math.inf), O(2))) == O(2)


def test_simplest_between():
    assert solver._simplest_between(Q(0.999), Q(1.001)) == 1
    assert solver._simplest_between(Q(-1), Q(1)) == 0
    assert solver._simplest_between(Q(-3, 10), Q(-2, 10)) == Q(-1, 4)
    assert solver._simplest_between(Q(314, 100), Q(315, 100)) == Q(22, 7)
    assert solver._simplest_between(Q(2), Q(3)) == 2
    assert solver._simplest_between(Q(1, 3), Q(1, 3)) == Q(1, 3)


def test_the_simplest_point_needs_an_exact_zero():
    """sin(x) - sin(x) + 1e-300 holds 0 by its enclosure, but is not 0: on a box whose simplest
    point is (1, 0), no unique point is claimed (critique B3: a box, since a point is step 2)"""
    def F(x, y):
        return (x.sin() - x.sin() + 1e-300, y)
    roots = solve(F, [M(0.999, 1.001), M(-0.001, 0.001)], tol=0.01)
    assert roots and not any(r.unique for r in roots), roots


def test_a_point_is_unique_only_when_f_is_exactly_zero():
    def F(x, y):
        return (x.sin() - x.sin() + 1e-300, y)
    assert solve(F, [1, 0]) == (RootBox((O(1), O(0)), False),)
    assert solve(lambda x, y: (x - 1, y), [1, 0]) == (RootBox((O(1), O(0)), True),)


def test_inflation_is_clipped_to_the_region():
    """a box with no zero, beside the zero (1/2, 1/2) of another region: the inflated box would hold
    that zero, and krawczyk would prove it; clipped to the box's own region it cannot"""
    def F(x, y):
        return (x - Q(1, 2), y - Q(1, 2))
    box = (O(0.5 + 1e-13, 0.5 + 2e-13), O(0.5 - 1e-13, 0.5 + 1e-13))
    H = solver._inflate(box, box)
    assert H == tuple(c.closed_hull for c in box)
    assert not solver._inflated_unique(F, box, box)
    region = (O(0.5 + 1e-13, 1), O(0, 1))
    H = solver._inflate(box, region)
    assert all(b.issubset(h) and h.issubset(r.closed_hull) for b, h, r in zip(box, H, region)), H
    assert H[0].inf == 0.5 + 1e-13 and H[1].inf < 0.5 - 1e-13
    # the region holding the zero: proved (the box holding it too)
    box = (O(0.5 - 1e-13, 0.5 + 1e-13), O(0.5))
    assert solver._inflated_unique(F, box, (O(0, 1), O(0, 1)))
    assert not solver._inflated_unique(F, box, (O(0, 1), O(0.5)))   # a degenerate region: no interior


def test_inflation_takes_its_own_jacobian():
    """J and the C¹ gate over the inflated box H'', not over the box: a spy F records the
    decorated passes"""
    seen = []

    def F(x, y):
        if isinstance(x, Dual):
            seen.append((x.value.interval, y.value.interval))
        return (x ** 2 - 2, y - Q(1, 4))
    box = (O(1.414213562373095, 1.4142135623730951), O(Q(1, 4)))
    region = (O(1, 2), O(0, 1))
    assert solver._inflated_unique(F, box, region)
    H = solver._inflate(box, region)
    assert seen == [H]


def _n_passes(F, box):
    """the jacobian and the C¹ verdict as n decorated passes give them, one variable seeded in each"""
    hull = [D(c.closed_hull) for c in box]
    ys = [F(*(Dual.variable(c) if k == j else Dual.constant(c) for k, c in enumerate(hull))) for j in range(len(box))]
    smooth = all(d.decoration >= Decoration.DAC for column in ys for y in column for d in (y.value, y.derivative))
    return tuple(tuple(column[i].derivative.interval for column in ys) for i in range(len(box))), smooth


READS = lambda x, y, z: (Dual(x.value.sign(), x.derivative * 0), y ** 3, z.atan() * x)  # noqa: E731  a table's row
JACOBIANS = [
    lambda x, y, z: (x * y.sin() - z, (x / (z ** 2 + 1)).exp(), y - x * z),
    lambda x, y, z: (abs(x) - y, x.sqrt() + z, 1 / y),                     # not C¹ on most of the boxes
    READS,
    lambda x, y, z: (abs(z) + x, y, x),                                     # only partials say it is not C¹
]


@pytest.mark.filterwarnings('ignore::multiinterval.IntervalWarning')
@pytest.mark.parametrize('F', JACOBIANS)
@pytest.mark.parametrize('box', [(O(1, 2), O(Q(1, 3), 3), O(-1, 1)), (O(0, 1), O(-1, 1), O(0.5)),
                                 (O(-2, -1), O(2, 3, start_closed=False), O(Q(1, 7), 0.25))])
def test_the_one_pass_jacobian_is_the_n_passes(F, box):
    """the same sets and the same C¹ verdict, from one call of F (IV-65)"""
    calls = []

    def counted(*xs):
        calls.append(xs)
        return F(*xs)
    J = solver._jacobian(counted, box)
    assert len(calls) == (4 if F is READS else 1)  # one that reads a derivative gets the n passes after it
    assert repr(J) == repr(_n_passes(F, box))


def test_an_f_that_reads_a_derivative_is_solved_by_n_passes():
    """an F that looks at a Dual's derivative is not answered by the one pass; the zeros are those of the plain F"""
    def plain(x, y):
        return (x ** 2 + y ** 2 - 1, x - y)

    def reads(x, y):
        assert not isinstance(x, Dual) or x.derivative.interval.is_degenerate
        return plain(x, y)
    box = (O(0.5, 1), O(0.5, 1))
    assert repr(solver._jacobian(reads, box)) == repr(solver._jacobian(plain, box))
    assert solve(reads, [M(-10, 10)] * 2) == solve(plain, [M(-10, 10)] * 2)


def _one(x):
    """1 as a point of x's kind, for an inner derivative in a function that `newton` or `solve` calls"""
    return DecoratedInterval(O(1)) if isinstance(x, Dual) else O(1)


def test_a_gradient_inside_a_system():
    """an inner gradient whose function uses an outer variable (IV-95). `(x * y - 4, x - y)` has zeros at (2, 2) and
    (-2, -2), which were lost before IV-90"""
    def F(x, y):
        return (y * gradient(lambda a, b: a + b + x, [_one(x)] * 2)[0] - 1, x - y)

    def G(x, y):
        return (y * derivative(lambda a: a * x, _one(x)) - 4, x - y)

    def H(x, y):  # `(x * y - 4, x - y)` again, by a Dual without a tag
        return (y * derivative(lambda a: x * (Dual(a.value, a.derivative) if isinstance(a, Dual) else a), _one(x)) - 4, x - y)
    assert solve(F, [M(-10, 10)] * 2) == (RootBox((O(1), O(1)), True),)
    for system in (G, H):
        roots = solve(system, [M(-10, 10)] * 2)
        assert [r.unique for r in roots] == [True, True]
        assert all(k in s for k, r in zip((-2, 2), roots) for s in r.box)


def test_a_gradient_inside_a_system_apart_from_its_variables():
    def F(x, y):
        return (y * gradient(lambda a, b: a * a * b, [_one(x)] * 2)[0] - 2, x - y)
    assert solve(F, [M(-10, 10)] * 2) == (RootBox((O(1), O(1)), True),)


def test_inflation_needs_the_c1_gate():
    """F's values and partials those of a linear F, its decorations trv: nothing is proved"""
    def F(x, y):
        u, v = x - Q(1, 2), y - Q(1, 2)
        if isinstance(x, Dual):
            u = Dual(set_dec(u.value.interval, Decoration.TRV), u.derivative)
        return (u, v)
    box = (O(0.5 - 1e-13, 0.5 + 1e-13), O(0.5))
    assert not solver._inflated_unique(F, box, (O(0, 1), O(0, 1)))


def test_a_split_box_is_unproved(monkeypatch):
    """a proof is for the box, not for each piece of a split (the piece without the zero would
    claim it). a box proved in an earlier step and split later is rare, so krawczyk is made to claim
    the first box, which the next step splits: with max_steps=1 both pieces are output unproved"""
    calls = []

    def once(*args):
        calls.append(args)
        return len(calls) == 1
    monkeypatch.setattr(solver, '_krawczyk', once)
    roots = solve(lambda x, y: (x ** 2 - 2, y - x), [M(-10, 10)] * 2, max_steps=1)
    assert len(roots) == 2 and not any(r.unique for r in roots), roots


def test_a_proved_box_that_is_bisected_is_a_natural_case(monkeypatch):
    """the bisection of a box already proved unique, with no monkeypatched `_krawczyk` (IV-15, found by a
    random search of 2-variable quadratics, 2026-12-10): krawczyk proves [-1,1]^2 at once, gauss-seidel
    returns one piece, and the magnitude split (y is wide) bisects the proved box. the zero is found
    again and proved on a piece. this pins that a proved box is bisected naturally and re-proved, not
    that the halves go back unproved (test_a_bisected_box_is_unproved pins that; the gauss-seidel
    split of a proved box is test_a_split_box_is_unproved)"""
    split_proved = []
    regions = solver._regions

    def spy(region, boxes):
        frame = inspect.currentframe().f_back
        if frame.f_locals.get('unique'):
            split_proved.append(frame.f_locals['box'])
        return regions(region, boxes)
    monkeypatch.setattr(solver, '_regions', spy)
    a = [Q(1, 4), -3, Q(-1, 3), -3]
    F = lambda x, y: (x * x - a[0] + a[1] * y, y * y - a[2] + a[3] * x)
    roots = solve(F, [M(-1, 1)] * 2)
    assert split_proved
    assert len(roots) == 1 and roots[0].unique
    x, y = roots[0].box
    assert 0.11319472781317849 in x and -0.07906231786510015 in y and max(x.wid(), y.wid()) < 1e-9, roots


def test_a_bisected_box_is_unproved(monkeypatch):
    """a proof is for the box, not for each half of a bisection (review S3). krawczyk is made to
    claim the first box and gauss-seidel to narrow it to [0.5, 20] x [-1, 1], wide in x, so the next
    pop bisects it; with max_steps=2 both halves are output, unproved"""
    krawczyk, gauss_seidel = solver._krawczyk, solver._gauss_seidel
    first = {'krawczyk': True, 'gauss_seidel': True}

    def claim_once(*args):
        if first['krawczyk']:
            first['krawczyk'] = False
            return True
        return krawczyk(*args)

    def widen_once(box, *args):
        if first['gauss_seidel']:
            first['gauss_seidel'] = False
            return ((O(0.5, 20), box[1]),)
        return gauss_seidel(box, *args)
    monkeypatch.setattr(solver, '_krawczyk', claim_once)
    monkeypatch.setattr(solver, '_gauss_seidel', widen_once)
    roots = solve(lambda x, y: (x - 1, y), [M(-2, 20), M(-1, 1)], max_steps=2)
    assert len(roots) == 2 and not any(r.unique for r in roots), roots
    assert roots[0].box[0] | roots[1].box[0] == O(0.5, 20) and not roots[0].box[0] & roots[1].box[0], roots


def test_the_simplest_points_rest_is_its_own_region():
    """the rest of a box around an exact zero p goes back with regions that exclude p (every zero
    of a region is in its box), each region holding its box, so no inflation can reach p"""
    def F(x, y):
        return (x - Q(1, 2), y - Q(1, 2))
    box = (O(0.25, 0.75), O(0.25, 0.75))
    region = (O(0, 1), O(0, 1))
    roots, work = [], []
    solver._finish_box(F, box, False, region, roots, work, 0)
    assert roots == [RootBox((O(Q(1, 2)), O(Q(1, 2))), True)]
    assert len(work) == 4
    # each rest box's closed hull holds p, the simplest of a larger set, so p is its simplest point,
    # which it does not hold: no second point is drawn from a rest box (review F3)
    assert all(solver._simplest_point(rest) is None for rest, *_ in work)
    for rest, unique, past, turn, r in work:
        assert not unique and all(c.issubset(h) for c, h in zip(rest, r)), (rest, r)
        assert not all(Q(1, 2) in h for h in r), r
    assert not any(solver._inflated_unique(F, rest, r) for rest, _, _, _, r in work)


def test_choose_falls_through_to_the_other_components():
    """x = (MAX, inf] cannot be split, y can: y is bisected to tol, not left whole (critique N1);
    the simplest point skips the unbounded x (N2)"""
    roots = solve(lambda x, y: (1 / x, y - 0.5), [M(MAX, math.inf, start_closed=False), M(-1, 1)], tol=1e-3)
    assert roots and all(r.box[1].wid() <= 1e-3 and 0.5 in r.box[1] for r in roots), roots
    assert not any(r.unique for r in roots), roots   # 1 / x has no zero: an unbounded box is never proved (review S2)


# N == 1, THE INPUT, THE OUTPUT

@pytest.mark.parametrize('f, x', [
    (lambda x: x ** 2 - 2, M(-10, 10)),
    (lambda x: x.sin(), M(-10, 10)),
    (lambda x: abs(x) + x / 2 - Q(1, 4), M(-1, 3)),
    (lambda x: 1 / x - x, M(-2, 2)),
])
def test_n_equals_one_is_newton(f, x):
    """box for box, and call for call (the n-dimensional loop at n == 1 gives the same boxes on
    these, at 1.4x to 2x the calls: 49 against 32, 145 against 93, 32 against 16 and 47 against 33,
    in this order, 2026-09-28)"""
    F, g = Counted(lambda t: [f(t)]), Counted(f)
    assert solve(F, [x]) == tuple(RootBox((r.interval,), r.unique) for r in newton(g, x))
    assert F.calls == g.calls


def test_multi_piece_input():
    """the work list is the product of the pieces"""
    x = M(-5, -1) | M(1, 5)
    roots = solve(lambda x, y: (x ** 2 - 2, y - x), [x, M(-5, 5) | M(10, 11)])
    assert len(roots) == 2 and all(r.unique and r.box[0].issubset(x) for r in roots), roots
    assert solve(lambda x, y: (x ** 2 - 2, y), [M(-1, 1) | M(2, 3), M(-1, 1)]) == ()


def test_unbounded_input():
    roots = solve(lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [REALS, REALS])
    assert [r.unique for r in roots] == [True, True]
    assert [round(float(r.box[0].mid()), 12) for r in roots] == [round(-S, 12), round(S, 12)]


def test_constant_and_continuum_systems():
    """F = (0, 0) and the line (x - y, 2x - 2y): a continuum of zeros, so only tol stops the
    bisection; every zero stays enclosed, and a unique box is a point. F = (1, x): none"""
    assert solve(lambda x, y: (1, x), [M(0, 1)] * 2) == ()
    grid = [Q(k, 7) for k in range(8)]
    for F, zeros in [(lambda x, y: (0, 0), list(product(grid, grid))),
                     (lambda x, y: (x - y, 2 * x - 2 * y), [(t, t) for t in grid])]:
        roots = solve(F, [M(0, 1)] * 2, tol=0.25)
        for z in zeros:
            assert any(all(v in c for v, c in zip(z, r.box)) for r in roots), z
        assert all(max(c.wid() for c in r.box) <= 0.25 for r in roots)
        assert all(all(c.is_degenerate for c in r.box) for r in roots if r.unique)


def test_overflow_box(monkeypatch):
    """exp over [700, 720] overflows to an open end at inf, dac: the step runs with an infinite end
    in J (a spy on `_precondition` sees one, review spec F5), and the zero (709.5, e ** 709.5)
    stays enclosed (critique B4)"""
    precondition, unbounded = solver._precondition, []

    def spy(J, fm):
        unbounded.append(any(not e.is_finite for row in J for e in row))
        return precondition(J, fm)
    monkeypatch.setattr(solver, '_precondition', spy)
    xs = [M(700, 720), M(1e307, 1.7e308)]
    roots = solve(lambda x, y: (x.exp() - y, x - 709.5), xs)
    assert any(unbounded), unbounded
    old = ctx.prec
    ctx.prec = 200
    try:
        assert any(709.5 in r.box[0] and _inside(r.box[1], arb(709.5).exp()) for r in roots), roots
    finally:
        ctx.prec = old


def test_degenerate_input_component():
    """y = [1/4] given as a number: the zeros (±sqrt 2, 1/4) enclosed, never unique (the region has
    no interior in y); an exact rational zero is still a unique point"""
    F = (lambda x, y: (x ** 2 - 2, y - Q(1, 4)))
    roots = solve(F, [M(-10, 10), Q(1, 4)])
    assert len(roots) == 2 and not any(r.unique for r in roots), roots
    assert all(abs(abs(float(r.box[0].mid())) - 2 ** 0.5) < 1e-12 for r in roots)
    roots = solve(lambda x, y: (x - Q(1, 2), y - Q(1, 4)), [M(-10, 10), Q(1, 4)])
    assert RootBox((O(Q(1, 2)), O(Q(1, 4))), True) in roots


def test_ends_beyond_the_doubles():
    """exact int ends past the doubles: the point of a component is its exact midpoint, since no
    float is inside (review F2: `_point_in`'s float(mid) raised OverflowError, in `newton` too).
    n == 2 on a budget: the float preconditioner overflows `b` there, so the step is idle and the
    unbudgeted solve bisects for 13669 calls (the record, M16a)"""
    big = M(10 ** 400, 10 ** 401)
    z = 3 * 10 ** 400
    roots = solve(lambda x, y: (x - z, y - x), [big, big], max_steps=10)
    assert any(z in r.box[0] and z in r.box[1] for r in roots), roots
    assert solve(lambda x: [x - z], [big]) == (RootBox((O(z),), True),)


def test_exact_boxes_with_no_double_inside():
    """IV-76: where the preconditioner is the identity, and in `_by_rows`, a step is exact, and the ends grew
    without a limit: at a multiple zero, and where doubles cannot tell the jacobian's entries apart"""
    b = 10 ** 20
    z = b + Q(7, 3)
    x = M(b + 1, b + 5)

    def short(F):
        def G(*args):
            for t in args:
                s = t.value.interval if isinstance(t, Dual) else t
                assert all(isinstance(cut.value, float) or cut.value.denominator.bit_length() <= 5000
                           for cut in s.cuts), 'the exact ends grow'
            return F(*args)
        return G
    for F in (lambda x, y: ((x - z) ** 3, y - x), lambda x, y: ((x - z) ** 3, (y - z) ** 3)):
        assert solve(short(F), [x, x]) == (RootBox((O(z), O(z)), True),)
    # with u = x - b and v = y - b: u + v = 5 = u v, so u and v are (5 -+ sqrt 5) / 2
    roots = solve(short(lambda x, y: (x + y - 2 * b - 5, x * y - (b * b + 5 * b + 5))), [x, x], max_steps=60)
    u, eps = Q((5 + 5 ** 0.5) / 2), Q(1, 10 ** 9)
    for p, q in ((u, 5 - u), (5 - u, u)):
        assert any(r.box[0] & M(b + p - eps, b + p + eps) and r.box[1] & M(b + q - eps, b + q + eps) for r in roots)


@pytest.mark.parametrize('sign', [1, -1])
def test_an_exact_end_below_the_doubles_is_split(sign):
    """IV-76: `(1e-400, 2]` was given up on as a component that cannot be split (5535 unproved boxes)"""
    z, tiny = sign * Q(3, 2), Q(1, 10 ** 400)
    xs = [M(tiny, 2), M(0, 2)] if sign > 0 else [M(-2, -tiny), M(-2, 0)]
    assert solve(lambda x, y: (x - z, y - x), xs, max_steps=100) == (RootBox((O(z), O(z)), True),)


def test_arguments_are_checked():
    F = lambda x, y: (x, y)  # noqa: E731
    # review S5: solve's own wording (MultiInterval's constructor refuses a bool too, in its own)
    with pytest.raises(TypeError, match='or a number, got bool'):
        solve(F, [True, M(0, 1)])
    with pytest.raises(TypeError, match='MultiInterval or a number'):
        solve(F, [DecoratedInterval(M(0, 1)), M(0, 1)])
    with pytest.raises(TypeError, match='MultiInterval or a number'):
        solve(F, [M(0, 1), 'nope'])
    with pytest.raises(TypeError, match='a list or a tuple'):
        solve(F, M(0, 1))
    with pytest.raises(ValueError, match='at least one variable'):
        solve(lambda: (), [])
    # one wording for a wrong-length F, at n == 1 (newton's path) and n == 2
    with pytest.raises(TypeError, match='not a list or a tuple of 2'):
        solve(lambda x, y: (x,), [M(0, 1), M(0, 1)])
    with pytest.raises(TypeError, match='not a list or a tuple of 1'):
        solve(lambda x: (x, x), [M(0, 1)])
    with pytest.raises(TypeError, match='not a list or a tuple of 1'):
        solve(lambda x: x, [M(0, 1)])
    with pytest.raises(TypeError, match='returned str'):
        solve(lambda x, y: (x, 'nope'), [M(0, 1), M(0, 1)])
    with pytest.raises(TypeError, match='returned str'):
        solve(lambda x: ['nope'], [M(0, 1)])


def test_warnings_stay_inside(recwarn):
    solve(lambda x, y: (1 / x - 1, y), [M(0, 2), M(-1, 1)])
    assert not recwarn.list


def test_results_are_outward():
    roots = solve(lambda x, y: (x ** 2 - 2, y - x), [M(0, 2), M(0, 2)])
    assert roots and all(type(c) is O for r in roots for c in r.box)


# EVALUATION BUDGETS

class Counted:
    """F, counting its calls: the plain, the decorated and the point calls all cost"""

    def __init__(self, F):
        self.F, self.calls = F, 0

    def __call__(self, *args):
        self.calls += 1
        return self.F(*args)


def _calls(F, xs, **kwargs):
    counted = Counted(F)
    solve(counted, xs, **kwargs)
    return counted.calls


def test_evaluation_budgets():
    """the costs the termination and splitting rules keep down, each bound about 1.5x the count
    measured on 2026-09-28 (the record, M16a, has the counts and what each bound catches)"""
    F7, _ = system(*SYSTEM_7)
    assert _calls(lambda x, y: (x + y, x - y), [REALS] * 2) <= 30
    assert _calls(lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [REALS] * 2) <= 110
    assert _calls(lambda x, y: (x ** 2 + y ** 2 - 1, x - y), [M(-1e300, 1e300)] * 2) <= 160
    assert _calls(lambda x, y: (x ** 2 - y, y - x ** 3), [M(-2, 2)] * 2) <= 560
    assert _calls(F7, [M(-6, 6)] * 2) <= 50


def test_root_box_is_a_frozen_dataclass_that_unpacks():
    """IV-30: a frozen dataclass (no tuple), `box, unique = root_box` still works, hashable, picklable"""
    import dataclasses
    import pickle
    root = RootBox((MultiInterval(1, 2), MultiInterval(3)), True)
    box, unique = root
    assert (box, unique) == (root.box, root.unique) == ((MultiInterval(1, 2), MultiInterval(3)), True)
    assert dataclasses.is_dataclass(root) and not isinstance(root, tuple)
    with pytest.raises(dataclasses.FrozenInstanceError):
        root.unique = False
    assert hash(root) == hash(RootBox((MultiInterval(1, 2), MultiInterval(3)), True))
    assert pickle.loads(pickle.dumps(root)) == root


def test_inflate_refuses_an_unbounded_box():
    """the inflated test needs a compact box: an unbounded component gives no inflation, so none is claimed
    (IV-17: a break that returned the unbounded hull there was green over the whole suite)"""
    half = OutwardMultiInterval(0, math.inf)
    unit = OutwardMultiInterval(0, 1)
    assert solver._inflate((unit, half), (unit, half)) is None
    assert solver._inflate((half, unit), (half, unit)) is None
    assert solver._inflate((unit, unit), (OutwardMultiInterval(-5, 5),) * 2) is not None


def test_a_point_box_calls_f_once():
    """IV-97: F was called again at the same point to tell whether it had taken a derivative"""
    assert _calls(lambda x, y: (x, y), [M(0), M(0)]) == 1
    assert solve(lambda x, y: (x, y), [M(0), M(0)]) == (RootBox((O(0), O(0)), True),)
