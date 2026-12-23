"""
a derivative inside another one (IV-95), against an oracle that never runs `multiinterval.autodiff`: a small expression
language with a node for "the derivative of this body by y, at this expression". ours runs each node as a `derivative`
or a `gradient` whose function uses the outer Duals. the oracle works the same tree out by the textbook rules, as
expressions (differentiate the body, put the expression in for y), and evaluates the result in Fractions, or in arb's
balls (python-flint) where it is not rational

the checks:
* exact: at Fraction points of polynomials and rational functions, our derivative is the oracle's number
* soundness: over a set in the outward class, the derivative at each drawn point of it is inside; at a point the set is
  narrow, and the nearest class is inside it too
* decorations: where the value and the derivative are dac or better, the oracle finds both defined
* perturbation confusion: levels, reuse, threads, generators, exceptions, copies and Duals made by hand, each pinned
* `newton` and `solve` over functions with derivatives inside: no zero lost, none proved that is not one
"""
import copy
import math
import pickle
import threading
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction

import pytest
from flint import arb
from flint import ctx
from hypothesis import assume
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
from multiinterval.solver import Root
from multiinterval.solver import newton
from multiinterval.solver import solve
from tests.test_autodiff import _arb
from tests.test_autodiff import _inside

M = MultiInterval
O = OutwardMultiInterval
Q = Fraction

pytestmark = pytest.mark.filterwarnings('ignore::multiinterval.errors.IntervalWarning')


# THE EXPRESSIONS: tuples. ('x', name), ('c', number), (op, a, b), ('pow', a, r), (function, a), and
# ('d', name, body, at, how): the derivative of the body by `name`, at the expression `at`

X = ('x', 'x')
ONE, TWO = ('c', Q(1)), ('c', Q(2))


def _d(name, body, at, how=0):
    return ('d', name, body, at, how)


def ours(e, env):
    """the expression on our Duals and sets"""
    op = e[0]
    if op == 'x':
        return env[e[1]]
    if op == 'c':
        return e[1]
    if op == 'd':
        _, name, body, at, how = e
        point = _lift(ours(at, env), env)  # a number would be a point of the nearest class, not of x's
        if how == 0:
            return derivative(lambda y: _answer(ours(body, {**env, name: y}), env), point)
        if how == 1:  # a partial, beside a variable the body does not have
            return gradient(lambda y, z: _answer(ours(body, {**env, name: y}), env) + z, [point, _lift(3, env)])[0]
        # one of a jacobian: the body in the second row, by the second variable
        return jacobian(lambda z, y: (z * y, _answer(ours(body, {**env, name: y}), env)), [_lift(3, env), point])[1][1]
    a = ours(e[1], env)
    if op == 'pow':
        return _lift(a, env) ** e[2]
    if len(e) == 3:
        b = ours(e[2], env)
        a = a if isinstance(b, Dual) else _lift(a, env)
        return {'+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b, '/': lambda: a / b, '**': lambda: a ** b}[op]()
    if op == 'neg':
        return -_lift(a, env)
    if op == 'root5':
        return _lift(a, env).rootn(5)
    if op == 'root-3':
        return _lift(a, env).rootn(-3)
    if op == 'log3':
        return _lift(a, env).log(3)
    return abs(_lift(a, env)) if op == 'abs' else getattr(_lift(a, env), op)()


def _lift(a, env):
    """a number as a point, for the methods"""
    if isinstance(a, (Dual, M, DecoratedInterval)):
        return a
    like = env['x']
    while isinstance(like, Dual):
        like = like.value
    return DecoratedInterval(type(like.interval)(a)) if isinstance(like, DecoratedInterval) else type(like)(a)


def _answer(y, env):
    """what a `derivative`'s function returns: a bare set, of a constant expression, as a constant Dual"""
    return y if isinstance(y, Dual) else Dual.constant(_lift(y, env))


class _NoValue(Exception):
    """the expression, or a derivative of an op in it, has no value there"""


def _over(a, b):
    return ('/', a, b)


def _times(*of):
    e = of[0]
    for f in of[1:]:
        e = ('*', e, f)
    return e


def _square(a):
    return ('*', a, a)


SLOPES = {
    'neg': lambda u: ('c', Q(-1)),
    'abs': lambda u: ('sign', u),
    'sign': lambda u: ('jump', u),
    'reciprocal': lambda u: ('neg', _over(ONE, _square(u))),
    'sqrt': lambda u: _over(ONE, _times(TWO, ('sqrt', u))),
    'cbrt': lambda u: _over(('cbrt', u), _times(('c', Q(3)), u)),
    'root5': lambda u: _over(('root5', u), _times(('c', Q(5)), u)),
    'root-3': lambda u: _over(('root-3', u), _times(('c', Q(-3)), u)),
    'exp': lambda u: ('exp', u),
    'expm1': lambda u: ('exp', u),
    'exp2': lambda u: _times(('exp2', u), ('log', TWO)),
    'exp10': lambda u: _times(('exp10', u), ('log', ('c', Q(10)))),
    'log': lambda u: _over(ONE, u),
    'log3': lambda u: _over(ONE, _times(u, ('log', ('c', Q(3))))),
    'log2': lambda u: _over(ONE, _times(u, ('log', TWO))),
    'log10': lambda u: _over(ONE, _times(u, ('log', ('c', Q(10))))),
    'log1p': lambda u: _over(ONE, ('+', ONE, u)),
    'sin': lambda u: ('cos', u),
    'cos': lambda u: ('neg', ('sin', u)),
    'tan': lambda u: _over(ONE, _square(('cos', u))),
    'cot': lambda u: ('neg', _over(ONE, _square(('sin', u)))),
    'sec': lambda u: _over(('sin', u), _square(('cos', u))),
    'csc': lambda u: ('neg', _over(('cos', u), _square(('sin', u)))),
    'asin': lambda u: _over(ONE, ('sqrt', ('-', ONE, _square(u)))),
    'acos': lambda u: ('neg', _over(ONE, ('sqrt', ('-', ONE, _square(u))))),
    'atan': lambda u: _over(ONE, ('+', ONE, _square(u))),
    'acot': lambda u: ('neg', _over(ONE, ('+', ONE, _square(u)))),
    'sinh': lambda u: ('cosh', u),
    'cosh': lambda u: ('sinh', u),
    'tanh': lambda u: _over(ONE, _square(('cosh', u))),
    'coth': lambda u: ('neg', _over(ONE, _square(('sinh', u)))),
    'sech': lambda u: ('neg', _over(('sinh', u), _square(('cosh', u)))),
    'csch': lambda u: ('neg', _over(('cosh', u), _square(('sinh', u)))),
    'asinh': lambda u: _over(ONE, ('sqrt', ('+', _square(u), ONE))),
    'acosh': lambda u: _over(ONE, ('sqrt', ('-', _square(u), ONE))),
    'atanh': lambda u: _over(ONE, ('-', ONE, _square(u))),
    'acoth': lambda u: _over(ONE, ('-', ONE, _square(u))),
}
DOMAINS = {  # where a function has no value, or its derivative none, by an expression that must be above 0
    'sqrt': lambda u: u, 'log': lambda u: u, 'log2': lambda u: u, 'log10': lambda u: u, 'log3': lambda u: u,
    'log1p': lambda u: 1 + u, 'asin': lambda u: 1 - u * u, 'acos': lambda u: 1 - u * u, 'atanh': lambda u: 1 - u * u,
    'acosh': lambda u: u - 1, 'acoth': lambda u: u * u - 1, 'cbrt': abs, 'root5': abs, 'root-3': abs, 'reciprocal': abs,
}


def by(e, name):
    """the derivative of an expression without 'd' nodes, by the textbook"""
    op = e[0]
    if op == 'x':
        return ONE if e[1] == name else ('c', Q(0))
    if op in ('c', 'jump'):
        return ('c', Q(0))
    u, du = e[1], by(e[1], name)
    if op == 'pow':
        return _times(('c', e[2]), ('pow', u, e[2] - 1), du) if e[2] else ('c', Q(0))
    if len(e) == 2:
        return _times(SLOPES[op](u), du)
    v, dv = e[2], by(e[2], name)
    if op in '+-':
        return (op, du, dv)
    if op == '*':
        return ('+', _times(du, v), _times(u, dv))
    if op == '/':
        return _over(('-', _times(du, v), _times(u, dv)), _square(v))
    return _times(e, ('+', _times(dv, ('log', u)), _over(_times(v, du), u)))  # u ** v


def put(e, name, at):
    """the expression, without 'd' nodes, with `at` for the variable"""
    if e[0] == 'x':
        return at if e[1] == name else e
    return e if e[0] == 'c' else (e[0], *(put(a, name, at) if isinstance(a, tuple) else a for a in e[1:]))


def worked_out(e):
    """the expression with each 'd' node differentiated"""
    if e[0] in 'xc':
        return e
    if e[0] == 'd':
        return put(by(worked_out(e[2]), e[1]), e[1], worked_out(e[3]))
    return (e[0], *(worked_out(a) if isinstance(a, tuple) else a for a in e[1:]))


def exact(e, env):
    """the value of a rational expression, in Fractions"""
    op = e[0]
    if op in 'xc':
        return env[e[1]] if op == 'x' else e[1]
    a = exact(e[1], env)
    if op == 'neg':
        return -a
    if op == 'pow':
        if a == 0 and e[2] < 0:
            raise _NoValue
        return a ** int(e[2])
    b = exact(e[2], env)
    if op == '/':
        if b == 0:
            raise _NoValue
        return a / b
    return a + b if op == '+' else a - b if op == '-' else a * b


def _has(a):
    if not a.is_finite():
        raise _NoValue
    return a


def _above(a):
    if not a > 0:
        raise _NoValue
    return a


def ball(e, env, seen=None):
    """a ball that holds the value of an expression without 'd' nodes; `_NoValue` where arb cannot tell it has one"""
    seen = {} if seen is None else seen
    if id(e) in seen:
        return seen[id(e)]
    op = e[0]
    if op in 'xc':
        r = env[e[1]] if op == 'x' else e[1]
        r = r if isinstance(r, arb) else _arb(r)
    else:
        a = ball(e[1], env, seen)
        if op in DOMAINS:
            _above(DOMAINS[op](a))
        if op == 'pow':
            n = int(e[2])
            r = a ** n if n == e[2] else (_above(a).log() * _arb(e[2])).exp()
        elif len(e) == 3:
            b = ball(e[2], env, seen)
            r = {'+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b, '/': lambda: a / b,
                 '**': lambda: (_above(a).log() * b).exp()}[op]()
        elif op in ('sign', 'jump'):
            r = arb(0 if op == 'jump' else 1 if a > 0 else -1) if a > 0 or a < 0 else _above(a)
        elif op in ('cbrt', 'root5', 'root-3'):
            n = {'cbrt': 3, 'root5': 5, 'root-3': -3}[op]
            r = (abs(a).log() / n).exp() * (1 if a > 0 else -1)
        else:
            r = _FUNCTIONS[op](a) if op in _FUNCTIONS else abs(a) if op == 'abs' else getattr(a, op)()
    seen[id(e)] = _has(r)
    return r


_FUNCTIONS = {
    'neg': lambda a: -a, 'reciprocal': lambda a: 1 / a, 'exp2': lambda a: (a * arb(2).log()).exp(),
    'exp10': lambda a: (a * arb(10).log()).exp(), 'log2': lambda a: a.log() / arb(2).log(),
    'log10': lambda a: a.log() / arb(10).log(), 'log3': lambda a: a.log() / arb(3).log(),
    'acot': lambda a: arb.pi() / 2 - a.atan(), 'acoth': lambda a: (1 / a).atanh(),
    'cot': lambda a: a.cos() / a.sin(), 'sec': lambda a: 1 / a.cos(), 'csc': lambda a: 1 / a.sin(),
    'coth': lambda a: a.cosh() / a.sinh(), 'sech': lambda a: 1 / a.cosh(), 'csch': lambda a: 1 / a.sinh(),
}


def _true(e, env, prec=300):
    """a ball around the value of an expression without 'd' nodes, or None where it has none (or cannot tell)"""
    with ctx.workprec(prec):
        try:
            return ball(e, env)
        except _NoValue:
            return None


# STRATEGIES: `name`s in scope; a 'd' node brings a new one, or the same one again, and hides the outer

FUNCTIONS = sorted(SLOPES.keys() - {'neg', 'sign'})


def _expressions(names, depth, size, rational):
    leaves = [st.sampled_from([('x', n) for n in names])] * 3 + [
        st.sampled_from([Q(1), Q(2), Q(-1), Q(3), Q(1, 2), Q(0)]).map(lambda c: ('c', c))]
    if not size:
        return st.one_of(leaves)
    sub = st.deferred(lambda: _expressions(names, depth, size - 1, rational))
    options = [*leaves, st.tuples(st.sampled_from('+-**/'), sub, sub), st.tuples(st.sampled_from('+*'), sub, sub),
               st.tuples(st.just('pow'), sub, st.sampled_from([Q(2), Q(3), Q(-1), Q(1), Q(0), Q(-2)]))]
    if not rational:
        options += [st.tuples(st.sampled_from(FUNCTIONS), sub)] * 3
        options += [st.tuples(st.just('pow'), sub, st.sampled_from([Q(1, 2), Q(5, 2), Q(4, 3)])),
                    st.tuples(st.just('**'), sub, sub)]
    if depth:
        inner = st.sampled_from(['y', 'z', 'x']).flatmap(lambda n: st.tuples(
            st.just('d'), st.just(n), _expressions(tuple({*names, n}), depth - 1, size, rational), sub,
            st.sampled_from([0, 0, 1, 2])))
        options += [inner] * 3
    return st.one_of(options)


def nested(rational, depth=2, size=3):
    """expressions of x with a derivative inside, by themselves or in a sum or a product with x"""
    inner = st.sampled_from(['y', 'x']).flatmap(lambda n: st.tuples(
        st.just('d'), st.just(n), _expressions(tuple({'x', n}), depth - 1, size, rational),
        _expressions(('x',), 0, 1, rational), st.sampled_from([0, 0, 1, 2])))
    return st.one_of(inner, st.tuples(st.sampled_from('*+/'), _expressions(('x',), 0, 1, rational), inner),
                     st.tuples(st.sampled_from('*-/'), inner, _expressions(('x',), 0, 1, rational)))


def _function(e):
    """our function of x"""
    return lambda x: _answer(ours(e, {'x': x}), {'x': x}) if isinstance(x, Dual) else ours(e, {'x': x})


CONFUSED = _times(X, _d('y', ('+', X, ('x', 'y')), ONE))  # x * d/dy (x + y) at 1
PRODUCT = _times(X, _d('y', _times(X, ('x', 'y')), ONE))
points = st.fractions(-3, 3, max_denominator=4)


@settings(max_examples=300, deadline=None)
@given(nested(rational=True), points)
@example(CONFUSED, Q(1))
@example(PRODUCT, Q(3))
@example(_d('y', ('pow', ('x', 'y'), Q(3)), X), Q(2))
@example(_d('x', ('pow', X, Q(3)), X), Q(2))  # the same name again
@example(_d('y', _d('z', _times(X, ('pow', ('x', 'z'), Q(3)), ('x', 'y')), ('x', 'y')), X), Q(2))
@example(_over(X, _d('y', ('/', X, ('x', 'y')), _times(X, X))), Q(-1, 2))
def test_a_nested_derivative_is_exact(e, p):
    """at an exact point, in every class, the derivative of a rational function with derivatives inside is the number"""
    try:
        true = exact(worked_out(('d', 'x', e, X, 0)), {'x': p})
        exact(worked_out(e), {'x': p})
    except _NoValue:
        assume(False)
    assume(_defined(e, {'x': p}))
    f = _function(e)
    for x in (M(p), O(p), DecoratedInterval(O(p))):
        d = derivative(f, x)
        got = d.interval if isinstance(d, DecoratedInterval) else d
        assert type(got) is type(getattr(x, 'interval', x))
        assert got == M(true) and not any(isinstance(c.value, float) for c in got.cuts), (e, p, got, true)


def _defined(e, env):
    """whether every sub-expression, in every scope, has a value, and every op a derivative there: our derivative is
    promised only then (`0 * (1 / y)` at 0 has none, though what the oracle makes of it may)"""
    try:
        if e[0] in 'xc':
            return True
        if e[0] == 'd':
            _, name, body, at, _ = e
            return _defined(at, env) and _defined(body, {**env, name: _value(at, env)})
        return all(_defined(a, env) for a in e[1:] if isinstance(a, tuple)) and _value(e, env) is not None
    except _NoValue:
        return False


def _is_rational(e):
    return not isinstance(e, tuple) or (e[0] in ('x', 'c', 'd', '+', '-', '*', '/', 'neg', 'pow')
                                        and (e[0] != 'pow' or e[2].denominator == 1) and all(map(_is_rational, e[1:])))


def _value(e, env):
    """the value for the scope of an inner body: exact where it can be"""
    if _is_rational(e) and not any(isinstance(v, arb) for v in env.values()):
        return exact(worked_out(e), env)
    return ball(worked_out(e), env)


@st.composite
def sets(draw):
    """(lo, hi, p): an exact point p of [lo, hi], of drawn width, 0 often among the ends"""
    lo = draw(st.one_of(st.floats(-3, 3), st.sampled_from([0.0, 0.5, 1.0, 1.5, -1.0])))
    hi = lo + draw(st.sampled_from([0.0, 0.0, 1e-9, 1e-3, 0.1, 1.0, 4.0]))
    return lo, hi, Q(lo) + draw(st.sampled_from([Q(0), Q(1), Q(1, 2), Q(1, 3)])) * (Q(hi) - Q(lo))


@settings(max_examples=300, deadline=None)
@given(nested(rational=False), sets())
@example(_d('y', ('sin', _times(X, ('x', 'y'))), X), (1.0, 2.0, Q(4, 3)))
@example(_d('y', ('**', ('x', 'y'), X), ('exp', X)), (0.5, 0.6, Q(1, 2)))
@example(_d('y', ('/', ('x', 'y'), X), TWO), (1.0, 2.0, Q(3, 2)))
@example(_d('y', _d('x', ('exp', ('*', X, ('x', 'y'))), ('x', 'y')), X), (0.25, 0.25, Q(1, 4)))
def test_a_nested_derivative_encloses(e, box):
    """
    in the outward class the derivative over a set holds the true one at each point where every op is differentiable. at
    a point the nearest class's is within it. where the value and the derivative are dac or better, over a set that is no
    point, no point of it lacks one
    """
    lo, hi, p = box
    f = _function(e)
    outputs = []

    def kept(x):
        outputs.append(f(x))
        return outputs[-1]
    d = derivative(kept, DecoratedInterval(O(lo, hi)))
    assert derivative(f, O(lo, hi)) == d.interval
    with ctx.workprec(300):
        true = _true(worked_out(('d', 'x', e, X, 0)), {'x': p}) if _defined(e, {'x': p}) else None
    if true is None:
        # not differentiable there, or arb cannot tell
        assume(lo < hi and _is_kink(e, p))
        assert min(d.decoration, outputs[0].value.decoration) < Decoration.DAC, (e, box, d)
        return
    verdict = _inside(d.interval, true)
    assume(verdict is not None)
    assert verdict, (e, box, d, true)
    if lo == hi:
        near, out = derivative(f, M(lo)), d.interval
        if out.is_finite and near.is_finite and near:
            slack = out.wid()
            assert out.inf - slack <= near.inf and near.sup <= out.sup + slack, (e, box, near, out)


def _is_kink(e, p):
    """whether an op of the outer function by itself has no derivative at p for certain: a rational argument that is 0
    there, and not all over, for a divisor or an op with a kink, a pole or a vertical tangent at 0"""
    if e[0] in 'xcd':
        return False
    if e[0] in ('abs', '/', 'cbrt', 'sqrt', 'log') and _is_rational(e[-1]):
        of = worked_out(e[-1])
        try:
            if exact(of, {'x': p}) == 0:
                return any(exact(of, {'x': q}) != 0 for q in (Q(2, 7), Q(5, 11), Q(-3, 13)))
        except _NoValue:
            pass
    return any(_is_kink(a, p) for a in e[1:] if isinstance(a, tuple))


OPS = [(name, (name, ('x', 'y'))) for name in FUNCTIONS] + [
    (f'pow {r}', ('pow', ('x', 'y'), r)) for r in (Q(2), Q(5), Q(-3), Q(1, 2), Q(7, 3), Q(-1, 2))] + [
    ('x ** y', ('**', X, ('x', 'y'))), ('y ** x', ('**', ('x', 'y'), X)), ('y ** y', ('**', ('x', 'y'), ('x', 'y'))),
    ('x / y', ('/', X, ('x', 'y'))), ('y / x', ('/', ('x', 'y'), X)), ('2 ** y', ('**', TWO, ('x', 'y')))]


@pytest.mark.parametrize('order', [2, 3])
@pytest.mark.parametrize('name, body', OPS, ids=[name for name, _ in OPS])
def test_higher_derivatives_of_each_op(name, body, order):
    """the second and the third derivative of each op, at points (few ulps wide) and over a set, by the oracle"""
    e = _d('y', body, X)
    for _ in range(order - 2):
        e = _d('x', e, X)
    true = worked_out(('d', 'x', e, X, 0))
    f, found = _function(e), 0
    for p in (0.3, 0.75, 1.25, 2.5, -0.4, -2.5, 20.0, -20.0, 0.01, 1 + 2.0 ** -30, 1e200, 1e-200, -1e200):
        ball = _true(true, {'x': p}, 3000)
        if ball is None or not _defined(body, {'x': Q(p), 'y': Q(p)}) or not (ball == 0 or 1e-300 < abs(ball) < 1e300):
            continue
        found += 1
        out, near = derivative(f, O(p)), derivative(f, M(p))
        assert _inside(out, ball), (name, p, out, ball)
        t = float(ball)
        if abs(p) < 1e100 and 1e-100 < abs(p):
            assert near and abs(near.inf - t) <= 1e-7 * abs(t) and near.sup - near.inf <= 1e-7 * abs(t), (name, p, near, t)
            assert out.wid() <= 1e-7 * abs(t) + 1e-300, (name, p, out, t)
            wide = derivative(f, O(p, p + abs(p) / 64))
            assert _inside(wide, ball), (name, p, wide, ball)
    assert found >= 3


# THE PINS

PINS = {
    'x + y': (lambda x: x * derivative(lambda y: x + y, 1), 1, 1),
    'x * y': (lambda x: x * derivative(lambda y: x * y, 1), 3, 6),
    'at the outer Dual': (lambda x: derivative(lambda y: y ** 3, x), 2, 12),
    'three levels': (  # d/dz (x y z²) at y = 2 x y², d/dy of that = 4 x y, at x²: 4 x³, times x
        lambda x: x * derivative(lambda y: derivative(lambda z: x * y * z ** 2, y), x ** 2), 2, 16 * 8),
    'an outer beside the point': (lambda x: derivative(lambda y: x * y ** 2, x), 3, 12),
    'a constant inside': (lambda x: x * derivative(lambda y: 7, x), 3, 0),
    'only the outer returned': (lambda x: x * derivative(lambda y: x, 1), 3, 0),
    'and nothing else': (lambda x: derivative(lambda y: x, 1), 3, 0),
    'times zero': (lambda x: x + derivative(lambda y: x * 0 + y, 1), 3, 1),
    'a zero at a point': (lambda x: derivative(lambda y: (x ** 3) * y, 1), 0, 0),
    'and its second': (lambda x: derivative(lambda u: derivative(lambda y: u ** 2 * y, 1), x), 0, 2),
    'no outer inside': (lambda x: x * derivative(lambda y: y ** 3, 1), 5, 3),
}


@pytest.mark.parametrize('f, x, true', PINS.values(), ids=PINS)
@pytest.mark.parametrize('kind', [M, O])
def test_pins(f, x, true, kind):
    d = derivative(f, kind(x))
    assert d == M(true) and type(d) is kind
    assert derivative(f, x) == M(true)
    assert gradient(lambda x, w: f(x) + w, [kind(x), 1]) == (M(true), M(1))


def test_the_parts_of_what_an_inner_derivative_gives():
    """an inner derivative that used the outer Dual is a `Dual`: its value the derivative, its derivative the mixed one"""
    seen = []
    derivative(lambda x: seen.append(derivative(lambda y: x ** 2 * y ** 3, x)) or x, 2)
    assert isinstance(seen[0], Dual)
    assert (seen[0].value, seen[0].derivative) == (M(48), M(96))  # 3 x**2 y**2 at y = x, and 12 x**3
    derivative(lambda x: seen.append(derivative(lambda y: y ** 3, 2)) or x, 2)
    assert type(seen[1]) is M and seen[1] == M(12)  # one that did not is a set, as before


def test_an_inner_derivative_at_a_number():
    """its point is of the outer Dual's kind, at any depth, where the two meet; a bare `MultiInterval` where they do not"""
    calls = []

    def f(x):
        return x * derivative(lambda y: calls.append(y) or y.exp() * x, 1)  # e x**2
    for x in (O(1), DecoratedInterval(O(1)), DecoratedInterval(M(1))):
        d = derivative(f, x)
        assert type(d) is type(x) and len(calls) == 2
        calls.clear()
        d = d.interval if isinstance(d, DecoratedInterval) else d
        assert type(d) is type(getattr(x, 'interval', x)) and abs(float(d.mid()) - 2 * math.e) < 1e-12
        g = derivative(lambda x: x * derivative(lambda y: derivative(lambda z: x * y * z.exp(), 1), 1), x)
        g = g.interval if isinstance(g, DecoratedInterval) else g
        assert g == d or abs(float(g.mid()) - 2 * math.e) < 1e-12
    calls.clear()
    with ctx.workprec(200):
        assert _inside(derivative(f, O(1)), 2 * arb(1).exp())
    assert abs(float(derivative(f, M(1)).mid()) - 2 * math.e) < 1e-12 and len(calls) == 3  # twice in O above, once here
    assert [r.unique for r in newton(lambda x: f(x) - 1, O(0, 4))] == [True]
    assert gradient(lambda x: gradient(lambda y, z: x * y * z, [2, 3])[0], [DecoratedInterval(O(5))]) == (
        DecoratedInterval(O(3)),)


def _high(f, n):
    return f if not n else (lambda x: derivative(_high(f, n - 1), x))


@pytest.mark.parametrize('n', range(1, 7))
def test_an_nth_derivative(n):
    """the same function at n levels"""
    assert _high(lambda x: x ** 6, n)(M(2)) == M(math.perm(6, n) * 2 ** (6 - n))
    out = _high(lambda x: x.exp(), n)(O(1))
    with ctx.workprec(100):
        assert _inside(out, arb(1).exp()) and out.wid() < 1e-12


def test_a_hessian():
    """a gradient of each entry of a gradient; and a jacobian of a gradient, in one call"""
    def f(x, y):
        return x ** 3 * y ** 2 + x * y
    a, b = M(2), M(3)
    true = ((M(6 * 2 * 9), M(6 * 4 * 3 + 1)), (M(6 * 4 * 3 + 1), M(2 * 8)))
    assert jacobian(lambda x, y: gradient(f, [x, y]), [a, b]) == true
    assert tuple(gradient(lambda x, y: gradient(f, [x, y])[i], [a, b]) for i in range(2)) == true
    assert derivative(lambda y: derivative(lambda x: f(x, y), 2), 3) == M(73)


@st.composite
def _systems(draw):
    """two polynomials of x and y, each with a derivative inside that may use both"""
    def one():
        inner = draw(_expressions(('x', 'y', 'z'), 0, 2, True))
        at = draw(st.sampled_from([X, ('x', 'y'), _times(X, ('x', 'y')), TWO]))
        by_ = draw(st.sampled_from('xyz'))
        return (draw(st.sampled_from('+-*')), draw(_expressions(('x', 'y'), 0, 1, True)),
                ('d', by_, inner if by_ == 'z' else put(inner, 'z', ONE), at, draw(st.sampled_from([0, 1, 2]))))
    return one(), one()


@settings(max_examples=100, deadline=None)
@given(_systems(), points, points)
def test_a_nested_jacobian_is_exact(system, p, q):
    env = {'x': p, 'y': q}
    try:
        true = tuple(tuple(M(exact(by(worked_out(e), name), env)) for name in 'xy') for e in system)
    except _NoValue:
        assume(False)
    assume(all(_defined(e, env) for e in system))

    def F(x, y):
        return tuple(_answer(ours(e, {'x': x, 'y': y}), {'x': x}) for e in system)
    for K in (M, O):
        assert jacobian(F, [K(p), K(q)]) == true, (system, env)
        assert gradient(lambda x, y: F(x, y)[0], [K(p), K(q)]) == true[0]


def test_a_look_inside_a_nested_gradient():
    """a gradient whose function reads a derivative goes through the plain passes, at each level, and is right"""
    def look(x, y):
        return x * y ** 2 if x.derivative == M(1) else y ** 2 * x

    def outer_look(x, y):
        x.derivative
        return x * gradient(look, [x, y])[1]
    for f in (lambda x, y: x * gradient(look, [x, y])[1], outer_look):  # 2 x**2 y
        assert gradient(f, [M(3), M(5)]) == (M(60), M(18))


# WHERE AN OP HAS NO DERIVATIVE, the outer one says what the module says of one

def test_kinks_and_edges():
    def second(f, x):
        return derivative(lambda t: derivative(f, t), x)
    at = DecoratedInterval(O(0))
    assert second(abs, O(-1, 1)) == O(0) and second(abs, O(2, 3)) == O(0) and second(abs, O(0)).is_empty
    assert second(abs, at).decoration is Decoration.TRV
    assert second(abs, DecoratedInterval(O(-1, 1))).decoration is Decoration.TRV
    assert second(abs, DecoratedInterval(O(2, 3))).decoration is Decoration.COM
    for f in (lambda t: t.sqrt(), lambda t: t.cbrt(), lambda t: t ** Q(1, 2), lambda t: t.log(), lambda t: 1 / t):
        assert second(f, at).interval.is_empty and second(f, at).decoration is Decoration.TRV
        assert second(f, DecoratedInterval(O(0, 1))).decoration is Decoration.TRV
    d = second(lambda t: t ** Q(5, 2), at)  # 15/4 sqrt t, once more differentiable from the right
    assert d.interval == O(0)
    assert second(lambda t: t.sqrt(), O(0, 1)) == O(-math.inf, Q(-1, 4))
    # x |x| has the second derivative 2 sign x: over a set around 0, both and no more is promised
    two = second(lambda t: t * abs(t), DecoratedInterval(O(-1, 1)))
    assert O(-2).issubset(two.interval) and O(2).issubset(two.interval) and two.decoration < Decoration.DAC


# PERTURBATION CONFUSION: no derivative of one level is taken for another's

def test_the_same_function_at_two_levels():
    def g(t):
        return t ** 3
    assert derivative(lambda x: g(x) * derivative(g, x), 2) == M(5 * 3 * 16)  # (3 x**5)'

    def h(x):  # recursive: h_0 = x**2, h_n(x) = d/dy h_(n-1)(x y) at 1
        def level(n, x):
            return x ** 2 if not n else derivative(lambda y: level(n - 1, x * y), 1)
        return level(3, x)
    assert h(M(5)) == M(200) and derivative(h, 5) == M(80)  # 8 x**2


def test_a_result_kept_from_an_inner_derivative():
    """what an inner derivative gave, or an inner variable itself, used in the next one, or after both"""
    kept = []

    def f(x):
        kept.append(derivative(lambda y: kept.append(y) or x * y ** 2, x))  # 2 x**2
        return derivative(lambda z: z * kept[-1] * x, 1)  # 2 x**3
    assert derivative(f, 2) == M(24)
    inner, given = kept
    # both passes are over: the kept ones are constants to a new one
    assert derivative(lambda x: x * given, 2) == M(8)
    assert _value_of(derivative(lambda x: x * inner, 2)) == M(2)


def _value_of(d):
    while isinstance(d, Dual):
        d = d.value
    return d


def test_an_inner_variable_kept_past_its_derivative_is_a_constant():
    def f(x):
        kept = []
        derivative(lambda y: kept.append(y) or y, 5)
        return x * kept[0]
    assert _value_of(derivative(f, 2)) == M(5)


def test_generators_suspended_in_a_derivative():
    """a derivative's function advances a generator that runs a derivative of its own between two yields"""
    def steps(x):
        yield derivative(lambda y: x * y ** 2, 3)
        yield derivative(lambda y: (yield_of(y)) * x, 3)

    def yield_of(y):
        return y ** 3

    def f(x):
        g = steps(x)
        first = next(g)  # 6 x
        return derivative(lambda z: z * first * next(g), x)  # first * 27 x = 162 x**2
    assert derivative(f, 2) == M(162 * 4)


def test_threads():
    """derivatives of two threads at once, and an outer one whose function hands the inner ones to a pool"""
    barrier = threading.Barrier(4)

    def f(x):
        barrier.wait()
        return x * derivative(lambda y: x * y ** 3, x)  # 3 x**4

    def run(k):
        return [derivative(f, k) for _ in range(20)]
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(run, range(1, 5))) == [[M(12 * k ** 3)] * 20 for k in range(1, 5)]
        for k in range(1, 5):
            def g(x):
                parts = pool.map(lambda c: derivative(lambda y: c * x * y ** 2, x), range(1, 4))  # 2 c x**2
                return sum(parts)
            assert derivative(g, k) == M(24 * k)


def test_an_exception_in_an_inner_derivative_leaves_nothing():
    class Stop(Exception):
        pass

    def bad(y):
        y ** 2
        raise Stop

    def f(x):
        try:
            derivative(bad, x)
        except Stop:
            pass
        with pytest.raises(Stop):
            gradient(lambda a, b: bad(a), [x, 2])
        return x * derivative(lambda y: x * y, 1)
    assert derivative(f, 3) == M(6)
    with pytest.raises(Stop):
        derivative(lambda x: derivative(bad, x), 3)
    # nothing is left running: a Dual made by hand here is one by itself
    assert (Dual.variable(M(2)) * Dual.variable(M(2))).derivative == M(4)


def test_copies():
    """a copy is of the same derivative; a pickled one is made anew where it is read, by hand"""
    for copied in (copy.copy, copy.deepcopy):
        assert derivative(lambda x: x * derivative(lambda y: copied(x) + y, 1), 1) == M(1)
        assert derivative(lambda x: x * derivative(lambda y: x * copied(y), 1), 3) == M(6)
    assert derivative(lambda y: pickle.loads(pickle.dumps(y)) ** 2, 3) == M(6)
    # read inside, the outer one's could be either's, so it is refused
    with pytest.raises(NestedDerivativeError):
        derivative(lambda x: x * derivative(lambda y: pickle.loads(pickle.dumps(x)) + y, 1), 1)


# DUALS MADE BY HAND

def _own_exp(u):
    """an own chain rule, as a user has it"""
    value = u.value.exp()
    return Dual(value, value * u.derivative)


def _own_square(u):
    return Dual(u.value ** 2, 2 * u.value * u.derivative)


def test_an_own_chain_rule():
    assert derivative(_own_square, 3) == M(6)
    # of the inner variable, beside the outer one
    assert derivative(lambda x: x * derivative(lambda y: x * _own_square(y), 1), 3) == M(12)
    # of the outer one, before or after the inner derivative
    assert derivative(lambda x: _own_square(x) * derivative(lambda y: x * y, 1), 3) == M(27)
    # of the outer one within the inner: which it is of cannot be told
    for f in (lambda x: derivative(lambda y: _own_square(x) * y, 1),
              lambda x: derivative(lambda y: y * _own_square(x), x),
              lambda x: derivative(lambda y: _own_square(y) * _own_square(x), 1),
              lambda x: derivative(lambda y: Dual(x.value, x.derivative), 1)):
        with pytest.raises(NestedDerivativeError):
            derivative(f, 3)


def test_an_own_chain_rule_at_an_outer_dual():
    """`u.value` of an inner variable at an outer Dual is that Dual, so an own rule of arithmetic and methods is right"""
    assert derivative(lambda x: derivative(_own_square, x), 3) == M(2)
    d = derivative(lambda x: derivative(_own_exp, x), O(1))
    assert d == derivative(lambda x: x.exp(), O(1))


def test_an_outer_dual_made_by_hand():
    x = Dual.variable(M(1))
    y = x * derivative(lambda y: x + y, 1)
    assert (y.value, y.derivative) == (M(1), M(1))
    x = Dual.variable(M(3))
    assert (x * derivative(lambda y: x * y, 1)).derivative == M(6)
    assert derivative(lambda y: y ** 3, Dual.variable(M(2))).derivative == M(12)


def test_a_dual_made_by_hand_that_could_be_of_either():
    """a derivative of the outer Dual that was read before the inner derivative, and used in it"""
    def f(x):
        slope = x.derivative
        return x * derivative(lambda y: y * Dual(x.value, slope), 1)
    with pytest.raises(NestedDerivativeError):
        derivative(f, 3)


def test_duals_made_by_hand_in_helper_threads():
    """in a thread that runs no derivative one is of the derivative it has read, or the only one running since"""
    with ThreadPoolExecutor(1) as pool:
        def there(f, *args):
            return pool.submit(f, *args).result()
        for made in (_own_square, lambda u: Dual(M(9), M(6))):
            assert derivative(lambda x: x * there(made, x), 3) == M(27)
            assert derivative(lambda x: there(made, x) * x, 3) == M(27)
            assert derivative(lambda x: there(made, x), 3) == M(6)
        assert derivative(lambda x: x * derivative(lambda y: x * there(_own_square, y), 1), 3) == M(12)
        for f in (lambda y: y * there(lambda: Dual(M(9), M(6))), lambda y: there(lambda: Dual(M(9), M(6))) * y,
                  lambda y: there(lambda: Dual(M(9), M(6)))):
            with pytest.raises(NestedDerivativeError):  # of x, or of y
                derivative(lambda x: x * derivative(f, 1), 3)


def test_the_dual_of_a_derivative_running_in_another_thread():
    there, over = [], threading.Event()
    begun = threading.Event()

    def other(y):
        there.append(y)
        begun.set()
        over.wait(60)
        return y

    def f(x):
        helper.start()
        begun.wait(60)
        return there[0]
    helper = threading.Thread(target=derivative, args=(other, 2))
    try:
        with pytest.raises(NestedDerivativeError):
            derivative(f, 3)
    finally:
        over.set()
        helper.join()


def test_duals_kept_and_made_before():
    """neither varies with x"""
    before, kept = Dual.variable(M(5)), []

    def f(x):
        derivative(lambda y: kept.append(y) or y, 2)
        return x * (before * kept[-1])
    assert _value_of(derivative(f, 3)) == M(10)
    assert derivative(lambda x: derivative(lambda y: kept.append(y) or y, 2) * x * 0 + kept[-1], 3) == M(0)
    assert derivative(lambda x: (derivative(lambda y: kept.append(y) or y, 2), kept[-1])[1], 3) == M(0)


def test_the_decoration_of_an_outer_dual_that_is_returned():
    """its worst part is what a constant's derivative is worth"""
    seen = []
    x = DecoratedInterval(O(0, 1))
    derivative(lambda x: derivative(lambda y: seen.append(derivative(lambda z: y * x.sqrt(), y)) or y, x), x)
    assert seen[0] == Dual.constant(DecoratedInterval(O(0), Decoration.TRV)), seen


def test_a_look_at_the_outer_dual_in_an_inner_gradient():
    """the outer pass is void, and its n plain ones answer; a function that swallows the refusal too"""
    def swallows(x, y):
        try:
            return gradient(lambda a, b: (repr(x), a * b * x * y)[1], [1, y])[0]  # x y**2
        except TypeError:
            return x
    for f in (lambda x, y: gradient(lambda a, b: (repr(x), a * b * x * y)[1], [1, y])[0], swallows):
        assert gradient(f, [M(3), M(5)]) == (M(25), M(30))


# WHAT STILL RAISES, OR IS NOT SEEN

def test_a_solver_over_an_outer_dual_is_an_error():
    for f in (lambda x: newton(lambda t: t * t - x, M(0, 5))[0].interval,
              lambda x: newton(lambda t: x, M(0, 5))[0].interval,
              lambda x: solve(lambda t: (t * t - x,), [M(0, 5)])[0].box[0],
              lambda x: solve(lambda s, t: (s * t - x, s - t), [M(1, 5), M(1, 5)])[0].box[0]):
        with pytest.raises(NestedDerivativeError):
            derivative(lambda x: x * f(x), 4)


def test_the_value_of_an_outer_dual_is_a_constant_inside():
    """`x.value` is a set, which does not say it came from x: the documented limit"""
    assert derivative(lambda x: x * derivative(lambda y: x.value * y, 1), 1) == M(1)


# `newton` AND `solve` OVER A FUNCTION WITH A DERIVATIVE INSIDE

def _cubic(roots):
    """(x - a)(x - b)(x - c), as the derivative by y of y times it"""
    a, b, c = roots

    def f(x):
        return derivative(lambda y: y * (x - a) * (x - b) * (x - c), x)
    return f


@settings(max_examples=60, deadline=None)
@given(st.lists(st.fractions(-4, 4, max_denominator=4), min_size=3, max_size=3), st.booleans())
def test_no_zero_is_lost(roots, outward):
    K = O if outward else M
    f = _cubic(roots)
    for found in (newton(f, K(-5, 5), max_steps=2000),
                  [Root(r.box[0], r.unique) for r in solve(lambda t: (f(t),), [K(-5, 5)], max_steps=2000)]):
        for root in roots:
            assert any(root in r.interval for r in found), (roots, found)
        for r in found:
            inside = [root for root in set(roots) if root in r.interval]
            assert not r.unique or len(inside) == 1, (roots, found)


def test_critical_points():
    """the zeros of f', with f'' from a derivative of the derivative; and of the gradient of a function of two"""
    found = newton(lambda x: derivative(lambda t: t ** 3 - 3 * t, x), O(-3, 3))
    assert [r.unique for r in found] == [True, True]
    assert -1 in found[0].interval and 1 in found[1].interval
    # f = x**3 - 3 x + y**2 - x y: 3 x**2 - 3 - y = 0, 2 y = x -> 6 x**2 - x - 6 = 0
    found = solve(lambda x, y: tuple(gradient(lambda a, b: a ** 3 - 3 * a + b ** 2 - a * b, [x, y])), [O(-3, 3), O(-3, 3)])
    xs = sorted((1 + s * math.sqrt(145)) / 12 for s in (-1, 1))
    assert len(found) == 2 and all(r.unique for r in found)
    for x, box in zip(xs, sorted((r.box for r in found), key=lambda b: b[0].inf)):
        assert abs(float(box[0].mid()) - x) < 1e-9 and abs(float(box[1].mid()) - x / 2) < 1e-9


def test_a_double_zero_is_kept():
    """f = x d/dy (x y) - 2 x + 1 = (x - 1)**2"""
    def f(x):
        return x * derivative(lambda y: x * y, 1) - 2 * x + 1
    for found in (newton(f, O(0, 3)), solve(lambda x: (f(x),), [O(0, 3)])):
        sets = [r.interval if isinstance(r, Root) else r.box[0] for r in found]
        assert any(1 in s for s in sets) and all(1 in s for s, r in zip(sets, found) if r.unique)


EDGES = {**DOMAINS, **dict.fromkeys(('abs', 'cot', 'csc', 'coth', 'csch', 'pow -3', 'pow 1/2', 'pow -1/2', 'y / x'), abs)}
WIDE = [(-1.0, 1.0), (0.25, 30.0), (-30.0, -0.125), (0.0, 0.5), (1.0, 1e200), (-1e200, 5.0), (0.5, 1.0), (1e-200, 2.0),
        (-0.5, 1e-170), (1.0, 3.0)]


@pytest.mark.parametrize('name, body', OPS, ids=[name for name, _ in OPS])
def test_higher_derivatives_over_wide_sets(name, body):
    """over sets that span the ranges in which a chain rule's formula is computed one way or another, and two pieces at
    once: the derivatives at points of them are inside, and the decorated set is the bare one"""
    points = [0.0, 1.0, -1.0, 0.25, 0.5, 0.75, -0.125, -0.5, 1.25, 2.0, 3.0, 19.5, 25.0, -19.5, -30.0, 1e-170, 1e-200, 1e160,
              1e200, -1e170, 1e-9, -1e-9, 1 - 2.0 ** -40, 1 + 2.0 ** -40, 5.0]
    e = _d('y', body, X)
    for of in (e, _d('x', e, X)):
        f, true = _function(of), worked_out(('d', 'x', of, X, 0))
        balls = [(p, _true(true, {'x': p}, 3000)) for p in points if _defined(body, {'x': Q(p), 'y': Q(p)})]
        balls = [(p, ball) for p, ball in balls if ball is not None]
        edge = EDGES.get(name)
        for x in [O(*w) for w in WIDE] + [O(-3, -1.5) | O(0.5, 0.75) | O(1.5, 1e180)]:
            d = derivative(f, DecoratedInterval(x))
            assert derivative(f, x) == d.interval, (name, x)
            for p, ball in balls:
                assert p not in x or _inside(d.interval, ball) is not False, (name, x, p, d, ball)
            if edge and any(p in x and edge(Q(p)) == 0 for p in points):  # no derivative there, and it says so
                assert d.decoration < Decoration.DAC, (name, x, d)
