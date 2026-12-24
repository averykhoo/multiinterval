"""
multiinterval.autodiff's gradient and jacobian (M16, H3's second part) against arb, through python-flint

column j of the jacobian at a point p is `∂F/∂x_j`, and arb gives it as coefficient 1 of
`F(p_1, ..., p_j + t, ..., p_n)`: `arb_series([p_j, 1])` for x_j and `arb_series([p_k])` for the rest,
each a series whose coefficients are balls proven to hold the true ones.

the checks:
* random expression trees in two variables (a leaf is x, y or a constant; the unary and binary ops of
  `tests/test_autodiff.py`'s trees), `F = (e1, e2)` over a drawn box: every entry of the jacobian holds
  arb's partial at a drawn point of the box (soundness)
* on a degenerate box every entry is a few ulps wide (sharpness). a wrong seed (`[1]` in two
  coordinates) is still tight at a point, the sum of two partials: `::test_seeds` and the enclosure
  test catch that, not this one
* `gradient` is the jacobian's row, and at n == 1 it is `derivative`, set and decoration
* the decorations of each column, the arguments
* one pass (IV-65): the same sets and decorations as the n passes that define them, every function of a
  `Dual`; what goes back to the n passes, and whose errors are raised

the helpers `_check`, `_arb`, `_coefficient`, `_lift_arb` and `boxes` are `tests/test_autodiff.py`'s
"""
import copy
import math
import pickle
from fractions import Fraction

import numpy as np
import pytest
from flint import arb_series
from hypothesis import example
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

from multiinterval import DecoratedInterval
from multiinterval import Decoration
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval.autodiff import Dual
from multiinterval.autodiff import derivative
from multiinterval.autodiff import gradient
from multiinterval.autodiff import jacobian
from multiinterval.errors import NestedDerivativeError
from tests.test_autodiff import _arb
from tests.test_autodiff import _check
from tests.test_autodiff import _coefficient
from tests.test_autodiff import _lift_arb
from tests.test_autodiff import boxes

M = MultiInterval
O = OutwardMultiInterval
D = DecoratedInterval


# EXPRESSION TREES IN TWO VARIABLES: (ours of two Duals, arb's of two series, text)

def _lift(v, x: Dual) -> Dual:
    """a constant as a constant Dual of the variables' class, so the methods apply to it (decorated:
    the point of the interval's class, newDec'd)"""
    if isinstance(v, Dual):
        return v
    if isinstance(x.value, D):
        return Dual.constant(D(type(x.value.interval)(v)))
    return Dual.constant(type(x.value)(v))


LEAVES = st.one_of(
    st.just((lambda x, y: x, lambda s, t: s, 'x')),
    st.just((lambda x, y: y, lambda s, t: t, 'y')),
    st.integers(-3, 3).map(lambda c: (lambda x, y, c=c: c, lambda s, t, c=c: c, str(c))),
)

UNARY = {
    'neg': (lambda u: -u, lambda s: -s),
    'sin': (lambda u: u.sin(), lambda s: s.sin()),
    'cos': (lambda u: u.cos(), lambda s: s.cos()),
    'atan': (lambda u: u.atan(), lambda s: s.atan()),
    'hypot1': (lambda u: (u ** 2 + 1).sqrt(), lambda s: (s * s + 1).sqrt()),
    'logsq1': (lambda u: (u ** 2 + 1).log(), lambda s: (s * s + 1).log()),
    'square': (lambda u: u ** 2, lambda s: s * s),
}


def _unary(child):
    (f, g, text), which = child
    ours, theirs = UNARY[which]
    return (lambda x, y: ours(_lift(f(x, y), x)), lambda s, t: theirs(_lift_arb(g(s, t))), f'{which}({text})')


def _binary(children):
    (f, g, a), (h, k, b), which = children
    if which == '/':  # a denominator with no zero
        return (lambda x, y: _lift(f(x, y), x) / (_lift(h(x, y), x) ** 2 + 1),
                lambda s, t: _lift_arb(g(s, t)) / (_lift_arb(k(s, t)) * _lift_arb(k(s, t)) + 1),
                f'({a}) / (({b})**2 + 1)')
    ours = {'+': lambda u, v: u + v, '-': lambda u, v: u - v, '*': lambda u, v: u * v}[which]
    return (lambda x, y: ours(_lift(f(x, y), x), _lift(h(x, y), x)),
            lambda s, t: ours(_lift_arb(g(s, t)), _lift_arb(k(s, t))), f'({a}) {which} ({b})')


expressions = st.recursive(
    LEAVES,
    lambda children: st.one_of(
        st.tuples(children, st.sampled_from(sorted(UNARY))).map(_unary),
        st.tuples(children, children, st.sampled_from(['+', '-', '*', '/'])).map(_binary),
    ),
    max_leaves=6,
)


def _series(p, j):
    """the arguments of arb's F for column j at the point p: x_j seeded, the rest constant"""
    return [arb_series([_arb(q), 1] if k == j else [_arb(q)], prec=2) for k, q in enumerate(p)]


def _F(e1, e2):
    (f1, g1, t1), (f2, g2, t2) = e1, e2

    def ours(x, y):
        return (_lift(f1(x, y), x), _lift(f2(x, y), x))

    def theirs(s, t):
        return (_lift_arb(g1(s, t)), _lift_arb(g2(s, t)))
    return ours, theirs, f'({t1}, {t2})'


@settings(max_examples=60, deadline=None)
@given(expressions, expressions, boxes((-2, 2)), boxes((-2, 2)))
@example((lambda x, y: x * y, lambda s, t: s * t, 'x * y'),
         (lambda x, y: (x - y).sin(), lambda s, t: (s - t).sin(), 'sin(x - y)'),
         (-1.0, 1.0, Fraction(1, 3)), (0.5, 1.5, Fraction(1, 2)))
def test_jacobian_encloses_the_partials(e1, e2, bx, by):
    ours, theirs, text = _F(e1, e2)
    (xlo, xhi, xp), (ylo, yhi, yp) = bx, by
    J = jacobian(ours, [O(xlo, xhi), O(ylo, yhi)])
    p = (xp, yp)
    for i in range(2):
        for j in range(2):
            _check(J[i][j], lambda i=i, j=j: _coefficient(theirs(*_series(p, j))[i], 1),
                   f'd{text}[{i}]/dx{j} at {p}')


@settings(max_examples=40, deadline=None)
@given(expressions, expressions, st.floats(-2, 2), st.floats(-2, 2))
def test_jacobian_is_tight_at_a_point(e1, e2, x, y):
    """a degenerate box: every entry a few ulps wide, so a loose formula is caught"""
    ours, _, text = _F(e1, e2)
    for row in jacobian(ours, [O(x), O(y)]):
        for d in row:
            assert d.is_contiguous and d.is_finite, (text, x, y, d)
            assert d.wid() <= 1e-10 * max(1.0, abs(float(d.mid()))), (text, x, y, d)


FUNCTIONS = [
    (lambda x, y: x * y.sin() - y ** 2, [O(1, 2), O(-1, 3)]),
    (lambda x, y: (x ** 2 + y ** 2).sqrt(), [M(1, 2), 3]),
    (lambda x, y: x / y, [D(M(1, 2)), D(M(-1, 1))]),
    (lambda x, y: 7, [M(0, 1), M(2, 3)]),
]


@pytest.mark.parametrize('f, xs', FUNCTIONS)
def test_gradient_is_the_jacobian_row(f, xs):
    assert gradient(f, xs) == jacobian(lambda *a: [f(*a)], xs)[0]


KINDS = {
    'outward': lambda lo, hi: O(lo, hi),
    'exact': lambda lo, hi: M(Fraction(lo), Fraction(hi)),
    'decorated': lambda lo, hi: D(O(lo, hi)),
    'decorated exact': lambda lo, hi: D(M(Fraction(lo), Fraction(hi))),
}


@settings(max_examples=60, deadline=None)
@given(expressions, st.sampled_from(sorted(KINDS)), boxes((-2, 2)), boxes((-2, 2)), st.sampled_from([None, 0, 1]))
def test_gradient_is_the_jacobian_row_on_trees(e, kind, bx, by, point):
    """the random trees of ::test_jacobian_encloses_the_partials over a drawn box of each kind, one
    coordinate sometimes a number: the gradient is the one-row jacobian's row, as sets and, decorated,
    in the decoration, of the same class"""
    f = e[0]
    xs = [KINDS[kind](lo, hi) for lo, hi, _ in (bx, by)]
    if point is not None:
        xs[point] = (bx, by)[point][2]  # a Fraction, a point of the box
    g, row = gradient(f, xs), jacobian(lambda *a: [f(*a)], xs)[0]
    assert len(g) == 2 and g == row, (e[2], xs, g, row)
    assert [type(d) for d in g] == [type(d) for d in row]


@pytest.mark.parametrize('f, x', [
    (lambda t: t ** 3 - 2 * t, M(-1, 2)),
    (lambda t: t.sqrt(), D(M(0, 1))),
    (lambda t: abs(t), D(O(-1, 1))),
    (lambda t: 1 / t, O(-1, 1)),
    (lambda t: 5, M(0, 1)),
    (lambda t: t.exp(), 2),
])
def test_one_variable_is_derivative(f, x):
    """the same single pass: equal as sets and, decorated, in the decoration"""
    assert gradient(f, [x]) == (derivative(f, x),)


def test_seeds():
    """each pass seeds only its own coordinate, and reads its own column"""
    assert jacobian(lambda x, y: (x, y), [M(1, 2), M(3, 4)]) == ((M(1), M(0)), (M(0), M(1)))
    assert jacobian(lambda x, y: (x * y,), [2, 3]) == ((M(3), M(2)),)
    assert jacobian(lambda x, y, z: (x * y * z, z - x), [2, 3, 5]) == ((M(15), M(10), M(6)), (M(-1), M(0), M(1)))
    assert jacobian(lambda x, y: (5, x), [M(0, 1), M(2, 3)]) == ((M(0), M(0)), (M(1), M(0)))  # a constant output
    assert gradient(lambda x, y: x * y, [M(1, 2), M(3, 4)]) == (M(3, 4), M(1, 2))


def test_decorated_columns():
    """dac or better in every column exactly where F is C¹ on the box: the solver's gate"""
    def F(x, y):
        return (x.sqrt() + y, abs(x - y))

    def decorations(xs):
        return [[d.decoration for d in row] for row in jacobian(F, xs)]
    # sqrt at 0: its factor 1 / (2 sqrt 0) is trv, and the min law carries it into the y column too
    assert decorations([D(M(0, 1)), D(M(2, 3))]) == [[Decoration.TRV] * 2, [Decoration.COM] * 2]
    # abs across 0: its derivative sign is def in both columns
    assert decorations([D(M(1, 2)), D(M(1, 2))])[1] == [Decoration.DEF] * 2
    assert decorations([D(M(1, 2)), D(M(-1, 0))]) == [[Decoration.COM] * 2] * 2


def test_arguments():
    # numbers are points; beside a decorated set, decorated points (of the first set's class)
    assert jacobian(lambda x, y: (x * y,), [2, M(3)]) == ((M(3), M(2)),)
    g = gradient(lambda x, y: x * y, [D(O(1, 2)), 3])
    assert g == (D(O(3)), D(O(1, 2))) and type(g[1].interval) is O
    assert type(gradient(lambda x, y: x * y, [O(1, 2), 3])[0]) is O
    # a bare set beside a decorated one is refused up front, even by an f that ignores it
    with pytest.raises(TypeError, match='not one of each'):
        gradient(lambda x, y: x, [D(M(1, 2)), M(3, 4)])
    with pytest.raises(TypeError, match='not one of each'):
        jacobian(lambda x, y: (x,), [M(1, 2), D(M(3, 4))])
    with pytest.raises(TypeError, match='not a Dual or a number'):
        gradient(lambda x, y: 'nope', [M(1, 2), M(3, 4)])
    with pytest.raises(TypeError, match='not a Dual or a number'):
        jacobian(lambda x, y: (x, 'nope'), [M(1, 2), M(3, 4)])
    with pytest.raises(TypeError, match='not a list or a tuple'):
        jacobian(lambda x, y: x, [M(1, 2), M(3, 4)])
    with pytest.raises(TypeError, match='a list or a tuple'):
        gradient(lambda x: x, M(1, 2))
    with pytest.raises(TypeError, match='a number'):
        gradient(lambda x, y: x, [M(1, 2), 'nope'])
    with pytest.raises(ValueError, match='at least one variable'):
        jacobian(lambda: (), [])
    with pytest.raises(ValueError, match='at least one variable'):
        gradient(lambda: 1, ())
    # a bool is not a number here, refused with gradient's own wording (review S5: MultiInterval's
    # constructor refuses it too, as 'expected a real number, got bool')
    with pytest.raises(TypeError, match='or a number, got bool'):
        gradient(lambda x, y: x, [True, M(1, 2)])
    # an F whose outputs change length from pass to pass (review S4, spec F2)
    with pytest.raises(ValueError, match='different lengths'):
        jacobian(lambda x, y: (x, y) if x.derivative == M(1) else (x,), [M(1, 2), M(3, 4)])


# ONE PASS (IV-65): the partials side by side are the partials of n passes, one variable seeded in each

def _n_passes(F, xs):
    """the jacobian's definition: column j from a pass with x_j the variable and the rest constants"""
    columns = [[y.derivative for y in F(*(Dual.variable(x) if k == j else Dual.constant(x) for k, x in enumerate(xs)))]
               for j in range(len(xs))]
    return tuple(zip(*columns))


FUNCTION_NAMES = ['sqrt', 'cbrt', 'exp', 'expm1', 'exp2', 'exp10', 'log', 'log2', 'log10', 'log1p', 'sin', 'cos', 'tan',
                  'cot', 'sec', 'csc', 'asin', 'acos', 'atan', 'acot', 'sinh', 'cosh', 'tanh', 'coth', 'sech', 'csch',
                  'asinh', 'acosh', 'atanh', 'acoth', 'reciprocal', '__abs__', '__neg__', '__pos__']
OUTER = {name: (lambda u, v, name=name: getattr(u, name)()) for name in FUNCTION_NAMES}
OUTER.update({
    'rootn': lambda u, v: u.rootn(3),
    'log base': lambda u, v: u.log(3),
    'pown': lambda u, v: u ** 3,
    'pown negative': lambda u, v: u ** -2,
    'pown 0': lambda u, v: u ** 0,
    'pow': lambda u, v: u ** Fraction(3, 2),
    'pow Dual': lambda u, v: u ** v,
    'number ** Dual': lambda u, v: 2 ** u,
    '+': lambda u, v: u + v,
    '-': lambda u, v: u - v,
    '*': lambda u, v: u * v,
    '/': lambda u, v: u / v,
    'number on the left': lambda u, v: 3 - 2 / (1 + u),
    'numpy on the left': lambda u, v: np.float64(0.1) * u - np.float32(3) / v,
    'by hand': lambda u, v: Dual(u.value.sin(), u.value.cos() * u.derivative),
    'by hand, on the right': lambda u, v: Dual(u.value * v.value, u.derivative * v.value + u.value * v.derivative),
})
INNER = {
    'x': lambda x, y, z: x,
    'x*y - z': lambda x, y, z: x * y - z,
    'sin(x) / 2 + y': lambda x, y, z: x.sin() / 2 + y,
    'z**2 / 9': lambda x, y, z: z ** 2 / 9,
    'constant': lambda x, y, z: Dual.constant(x.value),
}


def test_the_one_pass_property_covers_every_function():
    public = {name for name in vars(Dual) if not name.startswith('_')} - {'variable', 'constant', 'value', 'derivative'}
    assert public == ({name for name in FUNCTION_NAMES if not name.startswith('_')} | {'rootn'})


@pytest.mark.filterwarnings('ignore::multiinterval.IntervalWarning')
@pytest.mark.parametrize('outer', sorted(OUTER))
@settings(max_examples=12, deadline=None)
@given(st.sampled_from(sorted(INNER)), st.sampled_from(sorted(INNER)), st.sampled_from([*sorted(KINDS), 'nearest']),
       st.lists(boxes((-2, 2)), min_size=3, max_size=3))
def test_the_one_pass_is_the_n_passes(outer, inner, other, kind, bs):
    """every function of a Dual, the same sets with the same end types, classes and decorations (compared by repr)"""
    def F(x, y, z):
        u, v = INNER[inner](x, y, z), INNER[other](x, y, z)
        return (OUTER[outer](u, v), v)
    xs = [(M if kind == 'nearest' else KINDS[kind])(lo, hi) for lo, hi, _ in bs]
    calls = []

    def counted(*args):
        calls.append(args)
        return F(*args)
    J = jacobian(counted, xs)
    # one pass; 3 more where F reads a derivative that has the 3 partials (a constant's has not)
    assert len(calls) == 1 or outer.startswith('by hand') and len(calls) == 4
    assert repr(J) == repr(_n_passes(F, xs)), (outer, inner, other, xs)


@pytest.mark.filterwarnings('ignore::multiinterval.IntervalWarning')
def test_a_zero_derivative_stays_zero_where_a_factor_overflows_but_not_at_an_infinite_operand():
    """IV-82: at `inf` exp has no derivative, so no partial through it exists either"""
    def f(x, y):
        return x.exp() + y

    assert gradient(f, [MultiInterval(1000.0), MultiInterval(2)])[1] == MultiInterval(1)
    assert gradient(f, [MultiInterval(math.inf), MultiInterval(2)])[1] == MultiInterval()


POWERS = {
    'x ** y': lambda x, y: x ** y,
    'x ** (y + 1)': lambda x, y: x ** (y + 1),
    '(x * y) ** (x + y)': lambda x, y: (x * y) ** (x + y),
    'x ** x * y': lambda x, y: x ** x * y,
    'x ** x + y': lambda x, y: x ** x + y,
    'x.exp() * x + y': lambda x, y: x.exp() * x + y,
    '(x ** y).tanh()': lambda x, y: (x ** y).tanh(),
    'x.rootn(5) * y.acosh()': lambda x, y: x.rootn(5) * y.acosh(),
}


@pytest.mark.filterwarnings('ignore::multiinterval.IntervalWarning')
@pytest.mark.parametrize('name', sorted(POWERS))
@pytest.mark.parametrize('kind', [*sorted(KINDS), 'nearest'])
@pytest.mark.parametrize('bs', [((1e-170, 1e-170), (2.0, 2.0)), ((1e170, 1e170), (2.0, 2.0)),
                                ((1e-320, 1e-300), (0.5, 3.0)), ((0.0, 2.0), (-1.0, 300.0)),
                                ((2.0, 1e200), (1.5, 1e180)), ((1000.0, 1000.0), (2.0, 2.0)),
                                ((0.0, 0.0), (1.0, 2.0))])
def test_the_one_pass_is_the_n_passes_where_a_factor_leaves_the_doubles(name, kind, bs):
    """the powers' formula is picked per part of the tangent, as each of the n passes picks it (IV-82)"""
    make = KINDS.get(kind, M)
    xs = [make(*b) for b in bs]
    f = POWERS[name]
    one = gradient(f, xs)
    for j, d in enumerate(one):
        y = f(*(Dual.variable(x) if j == k else Dual.constant(x) for k, x in enumerate(xs)))
        assert d == y.derivative
        assert getattr(d, 'decoration', None) is getattr(y.derivative, 'decoration', None)


def _swallowed(d):
    try:
        return d().sup
    except Exception:
        return 0


LOOKS = {
    'read': lambda x: x.derivative == M(1),
    'isinstance': lambda x: isinstance(x.derivative, M),
    'hasattr': lambda x: hasattr(x.derivative, 'inf'),
    'getattr default': lambda x: getattr(x.derivative, 'inf', None) == 1,
    'getattr default on the Dual': lambda x: _swallowed(lambda: getattr(x, 'derivative', M(7))) == 1,
    'swallowed': lambda x: _swallowed(lambda: x.derivative) == 1,
    'repr': lambda x: 'Tangent' in repr(x) or repr(x).endswith("'[1]'))"),
    'swallowed repr': lambda x: _swallowed(lambda: M.parse(repr(x)[-6:-3])) == 1,
    'str': lambda x: str(x).endswith('d [1]'),
    '==': lambda x: x == Dual(x.value, M(1)),
    '== reflected': lambda x: Dual(x.value, M(1)) == x,
    'hash': lambda x: hash(x) == hash(Dual(x.value, M(1))),
    'pickle': lambda x: pickle.loads(pickle.dumps(x)).derivative == M(1),
    'copy': lambda x: copy.copy(x).derivative == M(1),
    'deepcopy': lambda x: copy.deepcopy(x).derivative == M(1),
}


@pytest.mark.parametrize('look', sorted(LOOKS))
def test_an_f_that_looks_at_a_derivative_gets_the_n_passes(look):
    """a look at a derivative, whatever F does with it or with an exception it raises, is answered as by n plain
    passes: here F's value depends on the answer (for most, true in the first pass only)"""
    xs = [M(1, 2), M(3, 4)]
    calls = []

    def F(x, y):
        calls.append(x)
        return (x * y * (2 if LOOKS[look](x) else 1),)
    expected = _n_passes(F, xs)
    assert expected[0][0] == M(6, 8)
    calls.clear()
    assert jacobian(F, xs) == expected
    assert len(calls) == 3


def test_errors_are_f_s_own_from_one_call():
    """the n passes hide no error: F's own is raised from the first call, even one that would not come again"""
    for error in (ZeroDivisionError('mine'), TypeError('mine'), AttributeError('mine')):
        calls = []

        def fails_once(x, y, error=error, calls=calls):
            calls.append(x)
            if len(calls) == 1:
                raise error
            return x * y
        with pytest.raises(type(error), match='mine'):
            gradient(fails_once, [M(1, 2), M(3, 4)])
        assert len(calls) == 1
    calls = []

    def looks_then_fails(x, y):
        calls.append(repr(x))
        raise ZeroDivisionError('mine')
    with pytest.raises(ZeroDivisionError, match='mine') as e:  # raised by a plain pass, not while handling the refusal
        gradient(looks_then_fails, [M(1, 2), M(3, 4)])
    assert e.value.__context__ is None and len(calls) == 1


def test_a_dual_kept_past_its_gradient():
    """it reads as the first of the n passes' Dual, x_1 the variable, and copies"""
    kept = []
    gradient(lambda x, y: kept.append((x, y, x * y)) or x * y, [M(1, 2), M(3, 4)])
    assert len(kept) == 1
    x, y, product = kept[0]
    assert (x.derivative, y.derivative, product.derivative) == (M(1), M(0), M(3, 4))
    assert pickle.loads(pickle.dumps(x)) == copy.deepcopy(x) == x == Dual.variable(M(1, 2))
    # in a later gradient, whose variables it is none of, it is refused (IV-96; it counted as each of them)
    with pytest.raises(NestedDerivativeError):
        gradient(lambda u, v: u * x, [M(5), M(6)])


def test_duals_kept_from_two_finished_gradients_combine():
    """each reads as its first plain pass's Dual, in every op, and is refused inside a later gradient (IV-96)"""
    kept = []
    for box in ([M(1, 2), M(3, 4)], [M(3), M(5)]):
        gradient(lambda x, y: kept.append(x) or x * y, box)
    (a, b), (p, q) = kept, (Dual.variable(M(1, 2)), Dual.variable(M(3)))
    for f in (lambda u, v: u + v, lambda u, v: u - v, lambda u, v: u * v, lambda u, v: u / v, lambda u, v: u ** v,
              lambda u, v: -u * v.exp()):
        assert f(a, b) == f(p, q)
    xs = [M(1, 2), M(3, 4)]
    with pytest.raises(NestedDerivativeError):
        gradient(lambda x, y: x * a * b + y, xs)
    with pytest.raises(NestedDerivativeError):
        derivative(lambda x: a * b, M(1, 2))


# NESTED: an inner gradient whose function uses an outer variable meets the outer's derivatives (IV-95; the two were
# added before IV-90, as n plain passes on Duals without a tag still do)

def _plain_gradient(f, xs):
    """`gradient` by its definition, every level: n plain passes"""
    return _n_passes(lambda *a: (f(*a),), [x if isinstance(x, M) else M(x) for x in xs])[0]


Y = M(5, 6)
# each with the true gradient at x = 3, y = Y
MIXED = {
    'same n': (lambda x, y: y * gradient(lambda a, b: a + b + x, [1, 2])[0], (M(0), M(1))),
    'inner n = 3': (lambda x, y: y * gradient(lambda a, b, c: a * c + b + x, [1, 2, 3])[2], (M(0), M(1))),
    'inner n = 1': (lambda x, y: y * gradient(lambda a: a * x, [2])[0], (Y, M(3))),
    'the outer on the left': (lambda x, y: y * gradient(lambda a, b: x * a - b, [1, 2])[0], (Y, M(3))),
    'the outer an exponent': (lambda x, y: y * gradient(lambda a, b: a ** x * b, [2, 3])[0],
                              (Y * 12 * (1 + 3 * M(2).log()), M(36))),
    'derivative inside': (lambda x, y: y * derivative(lambda a: a * a * x, 3), (6 * Y, M(18))),
    'jacobian inside': (lambda x, y: y * jacobian(lambda a, b: (a, a * b * x), [1, 2])[1][0], (2 * Y, M(6))),
    '3 levels': (lambda x, y: y * gradient(lambda a, b: a * gradient(lambda u, v: u * v + x * a, [1, 2])[0] + b, [3, 4])[0],
                 (M(0), M(2))),
    '3 levels, the innermost alone': (lambda x, y: y * gradient(
        lambda a, b: a * gradient(lambda u, v: u * v, [1, 2])[0] * x, [3, 4])[0], (2 * Y, M(6))),
    '3 levels, n = 2, 3, 2': (lambda x, y: y * gradient(
        lambda a, b, c: a * gradient(lambda u, v: u * x + v * c, [1, 2])[1] * b, [3, 4, 5])[2], (M(0), M(12))),
}


@pytest.mark.parametrize('name', sorted(MIXED))
@pytest.mark.parametrize('extra', [0, 1])
def test_an_inner_gradient_on_an_outer_dual_is_right(name, extra):
    """outer n = 2, and 3 with a variable F ignores; whichever way the outer runs, in one pass or, once F has looked at
    a derivative, in n. the true gradient is the one of the same function with its inner derivative worked out"""
    xs = [M(3), Y, M(7)][:2 + extra]
    f, true = MIXED[name]
    for g in (lambda x, y, *_: f(x, y), lambda x, y, *_: (repr(x), f(x, y))[1]):
        got = gradient(g, xs)
        if name == 'the outer an exponent':  # to nearest, so its float ends are not the formula's
            assert all(abs(float(a.inf - b.inf)) < 1e-11 and abs(float(a.sup - b.sup)) < 1e-11 for a, b in zip(got, true))
            assert len(got) == 2 + extra
        else:
            assert got == true + (M(0),) * extra


# those the plain passes on Duals without a tag get wrong; the others they get right only since what they add to the
# inner derivative is times y', which is 0 in x's pass
@pytest.mark.parametrize('name', sorted(MIXED.keys() - {'same n', 'inner n = 3'}))
def test_the_plain_passes_without_a_tag_are_wrong(name, monkeypatch):
    f, true = MIXED[name]
    monkeypatch.setitem(f.__globals__, 'gradient', _plain_gradient)
    monkeypatch.setitem(f.__globals__, 'jacobian', lambda F, xs: _n_passes(F, [M(x) for x in xs]))
    monkeypatch.setitem(f.__globals__, 'derivative', lambda g, x: g(Dual.variable(x)).derivative)
    assert _plain_gradient(f, [M(3), Y]) != true


RIGHT = {
    'no outer variable': (lambda x, y: y * x * gradient(lambda a, b: a * a * b, [1, 2])[0], (4 * Y, M(12))),
    'the outer variable returned': (lambda x, y: y * (1 + gradient(lambda a, b: x, [1, 2])[0]), (M(0), M(1))),
    'returned among others': (lambda x, y: y * sum(jacobian(lambda a, b: (a * b, y), [2, 3])[1], start=1), (M(0), M(1))),
    'the outer does not vary': (lambda x, y: y * gradient(lambda a, b: a * b + x * 0, [1, 2])[0], (M(0), M(2))),
    'swallowed': (lambda x, y: y * (1 + _swallowed(lambda: gradient(lambda a, b: a + b + x, [1, 2])[0])), (M(0), M(1))),
    '3 levels': (lambda x, y: x * y * gradient(lambda a, b: a * b * gradient(lambda u, v: u * v, [1, 2])[0], [3, 4])[0],
                 (8 * Y, M(24))),
}


@pytest.mark.parametrize('name', sorted(RIGHT))
@pytest.mark.parametrize('extra', [0, 1])
def test_an_inner_gradient_apart_from_the_outer_duals_is_right(name, extra):
    f, true = RIGHT[name]
    assert gradient(lambda x, y, *_: f(x, y), [M(3), Y, M(7)][:2 + extra]) == true + (M(0),) * extra


def test_an_inner_gradient_on_values_loses_their_dependence():
    """the documented limit: `y * y * x`, whose gradient is `(y * y, 2 * x * y)`. a bare set has no tag to see it by"""
    xs = [M(3), Y]

    def f(g):
        return lambda x, y: y * g(lambda a, b: a * b * x.value, [x.value, y.value])[0]
    assert gradient(f(gradient), xs) == _plain_gradient(f(_plain_gradient), xs) == (M(0), 3 * Y)


def test_nested_gradients_cost():
    """apart from the outer Duals 3 levels of n = 2 are one call of the innermost function, for the plain passes' 8, and
    an outer pass that has to run again does not run the inner ones n times; the same where they meet (IV-95)"""
    def count(g, mixed=False, looks=False):
        calls = []

        def innermost(u, v, x, a):
            calls.append(u)
            return u * v + (x * a if mixed else 0)

        def f(x, y):
            if looks:
                repr(x)
            return y * g(lambda a, b: a * g(lambda u, v: innermost(u, v, x, a), [1, 2])[0] + b, [3, 4])[0]
        g(f, [M(3), M(5)])
        return len(calls)
    assert count(_plain_gradient) == 8
    assert count(gradient) == 1
    assert count(gradient, looks=True) == 2
    assert count(gradient, mixed=True) == 1
