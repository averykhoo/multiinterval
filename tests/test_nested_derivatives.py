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
import asyncio
import copy
import math
import pickle
import threading
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from decimal import localcontext
from fractions import Fraction
from functools import lru_cache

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


# a third derivative of a power of a tiny base whose inner derivative, 2, is a number and no Dual (the fuzz at e53e2fe)
FAR_POWER = ('*', _d('x', _d('y', ('**', ('+', X, X), ('pow', ('x', 'y'), Q(-2))),
                                  ('+', ('pow', ('c', Q(-1)), Q(3)), ('pow', TWO, Q(1, 2))), 1), ('+', X, X)), ('+', X, X))


@settings(max_examples=300, deadline=None)
@given(nested(rational=False), sets())
@example(_d('y', ('sin', _times(X, ('x', 'y'))), X), (1.0, 2.0, Q(4, 3)))
@example(_d('y', ('**', ('x', 'y'), X), ('exp', X)), (0.5, 0.6, Q(1, 2)))
@example(_d('y', ('/', ('x', 'y'), X), TWO), (1.0, 2.0, Q(3, 2)))
@example(_d('y', _d('x', ('exp', ('*', X, ('x', 'y'))), ('x', 'y')), X), (0.25, 0.25, Q(1, 4)))
@example(FAR_POWER, (1.631607007362617e-111, 1.631607007362617e-111, Q(1.631607007362617e-111)))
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


@pytest.mark.parametrize('x', [1e-111, 1e-60, 0.3, 1e80, 1e200])
@pytest.mark.parametrize('p', [5.83, 2.5, 0.5, -1.5])
@pytest.mark.parametrize('kind', [M, O, lambda v: DecoratedInterval(O(v))], ids=['nearest', 'outward', 'decorated'])
def test_a_third_derivative_of_a_far_power(kind, p, x):
    """`(2 w) ** p` three deep, `w' = 2` a number: it raised AttributeError where the power left the doubles"""
    d = derivative(lambda x: derivative(lambda t: derivative(lambda w: (w + w) ** kind(p), t + t), x + x), kind(x))
    with ctx.workprec(300):
        true = 64 * _arb(Q(p)) * (_arb(Q(p)) - 1) * (_arb(Q(p)) - 2) * (8 * _arb(Q(x))) ** (_arb(Q(p)) - 3)
        d = d.interval if isinstance(d, DecoratedInterval) else d
        if kind is not M:
            assert _inside(d, true), (d, true)


def test_the_parts_of_what_an_inner_derivative_gives():
    """an inner derivative that used the outer Dual is a `Dual`: its value the derivative, its derivative the mixed one"""
    seen = []
    derivative(lambda x: seen.append(derivative(lambda y: x ** 2 * y ** 3, x)) or x, 2)
    assert isinstance(seen[0], Dual)
    assert (seen[0].value, seen[0].derivative) == (M(48), M(96))  # 3 x**2 y**2 at y = x, and 12 x**3
    derivative(lambda x: seen.append(derivative(lambda y: y ** 3, 2)) or x, 2)
    assert type(seen[1]) is M and seen[1] == M(12)  # one that did not is a set, as before


def test_an_inner_derivative_at_a_number():
    """its point is of the outer Dual's kind, at any depth, where the two meet; a `MultiInterval` by itself. it is called again only
    in a thread that does not know the outer one"""
    calls = []

    def f(x):
        return x * derivative(lambda y: calls.append(y) or y.exp() * x, 1)  # e x**2
    for x in (O(1), DecoratedInterval(O(1)), DecoratedInterval(M(1))):
        d = derivative(f, x)
        assert type(d) is type(x) and len(calls) == 1
        calls.clear()
        d = d.interval if isinstance(d, DecoratedInterval) else d
        assert type(d) is type(getattr(x, 'interval', x)) and abs(float(d.mid()) - 2 * math.e) < 1e-12
        g = derivative(lambda x: x * derivative(lambda y: derivative(lambda z: x * y * z.exp(), 1), 1), x)
        g = g.interval if isinstance(g, DecoratedInterval) else g
        assert g == d or abs(float(g.mid()) - 2 * math.e) < 1e-12
    calls.clear()
    with ctx.workprec(200):
        assert _inside(derivative(f, O(1)), 2 * arb(1).exp())
    assert abs(float(derivative(f, M(1)).mid()) - 2 * math.e) < 1e-12 and len(calls) == 2
    calls.clear()
    with ThreadPoolExecutor(1) as pool:
        for x in (O(1), DecoratedInterval(O(1)), DecoratedInterval(M(1))):
            assert derivative(lambda x: pool.submit(f, x).result(), x) == derivative(f, x)  # noqa: B023 called in the loop
    assert len(calls) == 3 * (2 + 1)
    calls.clear()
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
    for old in (inner, given):  # both passes are over
        with pytest.raises(NestedDerivativeError, match=LEFT_OVER):
            derivative(lambda x: x * old, 2)


def test_an_inner_variable_kept_past_its_derivative():
    """while the outer one runs: it varies with nothing that does. what an inner function made of the outer Dual alone is
    the outer's, and the parts of an inner Dual are too"""
    def f(use):
        def g(x):
            kept = []
            derivative(lambda y: kept.append((y, x ** 2, x * y)) or x * y, 5)
            return use(x, *kept[-1])
        return g
    for use in (lambda x, y, x2, xy: x * y, lambda x, y, x2, xy: x * xy, lambda x, y, x2, xy: y, lambda x, y, x2, xy: xy + 1,
                lambda x, y, x2, xy: derivative(lambda z: z * xy, 1), lambda x, y, x2, xy: derivative(lambda z: z, xy)):
        with pytest.raises(NestedDerivativeError, match=LEFT_OVER):
            derivative(f(use), 2)
    assert derivative(f(lambda x, y, x2, xy: x * x2), 2) == M(12)
    assert derivative(f(lambda x, y, x2, xy: x * xy.value), 2) == M(20)
    assert derivative(f(lambda x, y, x2, xy: x * xy.derivative), 2) == M(4)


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
    """neither varies with x: one made by hand is a constant, one of a derivative that is over is refused"""
    before, kept = Dual.variable(M(5)), []

    def f(x):
        derivative(lambda y: kept.append(y) or y, 2)
        return x * (before * kept[-1])
    for g in (f, lambda x: derivative(lambda y: kept.append(y) or y, 2) * x * 0 + kept[-1],
              lambda x: (derivative(lambda y: kept.append(y) or y, 2), kept[-1])[1]):
        with pytest.raises(NestedDerivativeError, match=LEFT_OVER):
            derivative(g, 3)
    d = derivative(lambda x: x * before, 3)
    assert (d.value if isinstance(d, Dual) else d) == M(5)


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


# AT A NUMBER in the function of a derivative or a solver

SLOPED = {  # g, and g' in arb
    'exp': (lambda u: u.exp(), lambda c: c.exp()),
    'sin': (lambda u: u.sin(), lambda c: c.cos()),
    'u**3': (lambda u: u ** 3, lambda c: 3 * c * c),
    'atan(sinh)': (lambda u: u.sinh().atan(), lambda c: 1 / c.cosh()),
    '1/(1 + u*u)': (lambda u: 1 / (1 + u * u), lambda c: -2 * c / (1 + c * c) ** 2),
}


def _in_a_thread(f):
    """f() in a thread that has no context of the caller"""
    out = []
    thread = threading.Thread(target=lambda: out.append(f()))
    thread.start()
    thread.join()
    return out[0]


INNER = {  # d/dy (x y - g(y)) at c, so x - g'(c)
    'derivative': lambda g, x, c: derivative(lambda y: x * y - g(y), c),
    'apart': lambda g, x, c: x - derivative(g, c),
    'gradient': lambda g, x, c: gradient(lambda y, z: x * y - g(y) * z, [c, 1])[0],
    'jacobian': lambda g, x, c: jacobian(lambda z, y: (z, x * y - g(y)), [1, c])[1][1],
    'two deep': lambda g, x, c: derivative(lambda y: derivative(lambda z: (x * z - g(z)) * y, c), 1),
    'looked at': lambda g, x, c: gradient(lambda y, z: (x * y - g(y)) * z if y.derivative is not None else y, [c, 1])[0],
    'thread': lambda g, x, c: _in_a_thread(lambda: derivative(lambda y: x * y - g(y), c)),
}


@settings(max_examples=150, deadline=None)
@given(st.sampled_from(sorted(SLOPED)), st.sampled_from(sorted(INNER)), st.floats(-3, 3, allow_subnormal=False),
       st.sampled_from([1, 3, Q(1, 7), -2]))
@example('u**3', 'derivative', 0.1, 1)
@example('u**3', 'thread', 0.1, 1)
def test_a_solver_loses_no_zero_to_a_derivative_at_a_number(name, how, c, scale):
    """the zero of scale x - g'(c): in the root there is, which is unique, by newton and by solve; and an outer
    derivative of it times x encloses"""
    g, slope = SLOPED[name]

    def f(x):
        return INNER[how](g, scale * x, c)

    def holds(s, ball):
        return _inside(s, ball) is not False
    with ctx.workprec(300):
        zero = slope(_arb(c)) / _arb(scale)
        found = newton(f, M(-300, 300))
        assert len(found) == 1 and found[0].unique and holds(found[0].interval, zero), (found, zero)
        for F, second in ((lambda x, w: (f(x), w - x), zero), (lambda x, w: (f(x) + w, w), _arb(0)),
                          (lambda x, w: (w - 2, f(x)), _arb(2))):
            boxes = solve(F, [M(-300, 300)] * 2)
            assert len(boxes) == 1 and boxes[0].unique, boxes
            assert holds(boxes[0].box[0], zero) and holds(boxes[0].box[1], second), (boxes, zero)
        for x in (O(2), DecoratedInterval(O(2))):  # d/dx x (scale x - g'(c))
            d = derivative(lambda x: x * f(x), x)
            assert holds(getattr(d, 'interval', d), 4 * _arb(scale) - slope(_arb(c))), d


def test_the_kind_of_a_number():
    """that of what runs: put back after an exception, not another thread's, and a class that is named is kept"""
    def at_one(kinds):
        derivative(lambda y: kinds.append(type(y.value)) or y, 1)
        gradient(lambda y, z: kinds.append(type(z.value)) or y, [1, 2])
        return kinds
    assert at_one([]) == [M, M]
    for x, kind in ((O(1), O), (M(1), M), (DecoratedInterval(O(1)), DecoratedInterval)):
        kinds = []
        derivative(lambda x: at_one(kinds) and x, x)
        assert kinds == [kind] * 2
        with pytest.raises(ZeroDivisionError):
            derivative(lambda x: 1 // 0, x)
        assert at_one([]) == [M, M]
    kinds = []
    newton(lambda x: at_one(kinds) and x, M(-1, 2))
    solve(lambda x, y: at_one(kinds) and (x, y), [M(-1, 2)] * 2)
    assert set(kinds) == {O, DecoratedInterval} and at_one([]) == [M, M]
    with pytest.raises(ZeroDivisionError):
        newton(lambda x: 1 // 0 if isinstance(x, M) else x, M(-1, 2))
    assert at_one([]) == [M, M]
    kinds = []
    derivative(lambda x: x * derivative(lambda y: kinds.append(type(y.value)) or y, M(1)), O(1))
    derivative(lambda x: _in_a_thread(lambda: at_one(kinds)) and x, O(1))
    assert kinds == [M] * 3

    def values():  # a generator's steps are run by whoever asks for them
        while True:
            yield at_one([])[0]
    each = values()
    assert next(each) is M
    derivative(lambda x: kinds.append(next(each)) or x, O(1))
    assert kinds[-1] is O and next(each) is M


def test_numbers_beside_what_a_function_does_not_vary_with():
    """a partial by one variable, and `0 * x`: a TypeError of a decorated and a bare set before"""
    D = DecoratedInterval
    assert derivative(lambda x: x * derivative(lambda y: y ** 2 + 0 * x, 1), D(O(3))) == D(O(2))
    assert derivative(lambda x: x * derivative(lambda y: y ** 2 * x ** 0, 1), D(O(3))) == D(O(2))
    looked = gradient(lambda x, w: x * derivative(lambda y: y * w, 1) if x.derivative is not None else x, [D(O(2)), D(O(3))])
    assert looked == (D(O(3)), D(O(2)))
    assert [r.unique for r in newton(lambda x: x - derivative(lambda y: y ** 2, 1), O(0, 5))] == [True]


def test_zero_times_the_outer_variable():
    """`0 * w` does not vary, so an inner derivative of it is a set, which its function may return"""
    def two_deep(x):
        return derivative(lambda w: derivative(lambda z: x * w * z, 1), 1)
    assert two_deep(O(0)) == O(0) and two_deep(O(3)) == O(3)
    assert [(r.interval, r.unique) for r in newton(two_deep, O(-1, 1))] == [(O(0), True)]
    assert jacobian(lambda a, b: (derivative(lambda z: 0 * a * z, 1), a * b), [2, 3]) == ((M(0), M(0)), (M(3), M(2)))
    with pytest.raises(TypeError, match='not a Dual or a number'):
        derivative(lambda x: derivative(lambda y: x.value * y, 1), 3)


# MEMOISED functions

CACHED = {
    'cube': lambda u: u ** 3, 'exp': lambda u: u.exp() * u, 'over': lambda u: 1 / (u * u + 1),
    'nested': lambda u: derivative(lambda t: t ** 3 * u, 2), 'second': lambda u: derivative(lambda t: t ** 4, u),
}
USES = {
    'derivative': lambda g, x: derivative(g, x),
    'twice in one': lambda g, x: derivative(lambda t: g(t) * g(t) + g(x), x),
    'gradient': lambda g, x: gradient(lambda a, b: g(a) * g(b), [x, x]),
    'gradient, apart': lambda g, x: gradient(lambda a, b: g(a) - 2 * g(b), [x, x + 1]),
    'jacobian': lambda g, x: jacobian(lambda a, b: (g(b), g(a) * b), [x, x]),
    'second derivative': lambda g, x: derivative(lambda t: derivative(g, t), x),
    'both variables': lambda g, x: derivative(lambda s: g(s) * derivative(lambda t: g(t) * g(s), x), x),
    'inner apart': lambda g, x: derivative(lambda s: g(s) * derivative(g, x), x),
    'by hand': lambda g, x: (g(Dual.variable(x)) * Dual.variable(x)).derivative,
    'constant by hand': lambda g, x: derivative(lambda t: g(t) * g(Dual.constant(x)) * g(Dual.variable(x)).value, x),
    'newton': lambda g, x: newton(lambda t: g(t) - Q(1, 3), O(0, 3)),
    'newton, nested': lambda g, x: newton(lambda t: t * derivative(lambda y: g(y) * t, O(1)) - 1
                                          if isinstance(t, M) else t * derivative(lambda y: g(y) * t, 1) - 1, O(0.25, 3)),
    'solve': lambda g, x: solve(lambda a, b: (g(a) - Q(1, 3), g(b) - g(a)), [O(0, 2)] * 2, max_steps=40),
}


@settings(max_examples=100, deadline=None)
@given(st.sampled_from(sorted(CACHED)),
       st.lists(st.tuples(st.sampled_from(sorted(USES)), st.sampled_from([1, 2, Q(1, 2), 3])), min_size=2, max_size=5),
       st.sampled_from([M, O, lambda x: DecoratedInterval(O(x))]))
@example('cube', [('derivative', 3)] * 2, M)
@example('cube', [('gradient', 2)], M)
@example('cube', [('newton', 1)] * 2, M)
def test_a_memoised_function_is_the_function(name, uses, kind):
    """within a pass, from one to the next, nested, and in the solvers"""
    f = CACHED[name]
    g = lru_cache(None)(f)
    # a `MultiInterval` equals an `OutwardMultiInterval`, so to a cache a Dual by hand of the one is that of the other
    assume(kind is not M or not any('hand' in use for use, _ in uses) or not any(use[:3] in ('new', 'sol') for use, _ in uses))
    for use, x in uses:
        assert USES[use](g, kind(x)) == USES[use](f, kind(x)), use


def test_duals_of_a_running_derivative_equal_no_others():
    kept = []

    def f(x):
        kept.append(x)
        assert x == x and x == Dual(x.value, x.derivative) and hash(x) == hash(Dual(x.value, x.derivative))
        assert x != Dual.constant(M(3)) and Dual.constant(M(3)) == Dual.constant(M(3))
        assert all(x != before for before in kept[:-1])
        assert derivative(lambda y: M(int(y == x or x == y)) * y, 3) == M(0)
        return x
    derivative(f, 3)
    derivative(f, 3)
    assert kept[0] == kept[1] == Dual.variable(M(3)) and hash(kept[0]) == hash(kept[1])


# A DUAL KEPT FROM A DERIVATIVE THAT IS OVER (IV-96)

LEFT_OVER = 'kept from a derivative that is over'


def _left_over(x, f=lambda x: x, d=derivative):
    """f's Dual of a derivative at x that is over"""
    kept = []
    d(lambda x: kept.append(f(x)) or x, x)
    return kept[-1]


ALONE = [lambda s: s, lambda s: +s, lambda s: -s, lambda s: s ** 3, lambda s: 2 ** s, lambda s: s * 2, lambda s: 2 + s,
         lambda s: s - 1, lambda s: 1 / s, lambda s: s / 3, lambda s: s * s, lambda s: s - s, lambda s: s * 0, lambda s: abs(s),
         lambda s: s.exp(), lambda s: s.sqrt(), lambda s: s.reciprocal()]
WITH = [lambda x, s: x * s, lambda x, s: s * x, lambda x, s: x + s, lambda x, s: s - x, lambda x, s: x / s, lambda x, s: x ** s,
        lambda x, s: s ** x, lambda x, s: x * s ** 2, lambda x, s: x * (s * 0)]


def _refused(f, *args):
    with pytest.raises(NestedDerivativeError, match=LEFT_OVER):
        f(*args)


@pytest.mark.parametrize('kind', [M, O, lambda x: DecoratedInterval(O(x))])
def test_a_kept_dual_in_a_derivative(kind):
    """in an op, alone or beside the Dual that is given, or returned as it is"""
    s = _left_over(kind(2))
    for f in [lambda x, f=f: f(s) for f in ALONE] + [lambda x, f=f: f(x, s) for f in WITH]:
        _refused(derivative, f, kind(3))
        _refused(gradient, lambda x, y: x * y + f(x), [kind(3), kind(4)])
        _refused(jacobian, lambda x, y: (x * y, f(y)), [kind(3), kind(4)])
        _refused(derivative, lambda x: x * derivative(f, 1), kind(3))
        _refused(derivative, lambda x: x * derivative(lambda y: x * y * f(y), 1), kind(3))
    for each in range(2):
        _refused(jacobian, lambda x, y: (x, s)[::1 - 2 * each], [kind(3), kind(4)])
    _refused(derivative, lambda x: x * (s ** 3).value, kind(3))  # at the op, not where its result is used


def test_a_kept_dual_in_a_solver():
    s = _left_over(O(2))
    for f in [lambda x, f=f: f(s) for f in ALONE] + [lambda x, f=f: f(x, s) for f in WITH]:
        _refused(newton, f, O(1, 5))
        _refused(solve, lambda x, y: (x - y, f(y)), [O(1, 5), O(1, 5)])
        # where the solver calls the function at points, with sets
        _refused(newton, lambda x: x - 2 if isinstance(x, Dual) else f(Dual.constant(x)), O(1, 5))


def test_a_kept_dual_as_the_point_of_a_derivative():
    s = _left_over(2)
    _refused(derivative, lambda x: x ** 2, s)
    _refused(gradient, lambda x, y: x * y, [1, s])
    _refused(jacobian, lambda x, y: (x, y), [s, 1])
    _refused(derivative, lambda x: derivative(lambda y: y ** 2, s), 3)


def test_a_kept_dual_as_a_part_of_one_made_by_hand():
    s = _left_over(2)
    _refused(derivative, lambda x: Dual(s, M(1)), 3)
    _refused(derivative, lambda x: Dual(x.value, s), 3)
    assert derivative(lambda x: Dual(x.value ** 2, 2 * x.value * x.derivative), 3) == M(6)


def test_a_kept_dual_whose_derivative_is_zero():
    """zero at the point does not say that it does not vary (`x ** 3` at 0). what never varied is a constant"""
    s = _left_over(0, lambda x: x ** 3)
    assert s.derivative == M(0)
    _refused(derivative, lambda x: x * s, 3)
    _refused(derivative, lambda x: x + s, 3)
    for f in (lambda x: Dual.constant(M(2)), lambda x: 0 * x + 2):
        c = _left_over(0, f)
        assert derivative(lambda x, c=c: x * c, 3) == M(2)


def test_a_cache_keyed_by_the_value():
    """a hit is a Dual of the derivative that stored it: 2.1.1 gave `[27]` twice"""
    def cached():
        cache = {}

        def g(x):
            if not isinstance(x, Dual):  # a solver's call at a point
                return x ** 3
            key = str(x.value)
            if key not in cache:
                cache[key] = x ** 3
            return cache[key]
        return g
    g = cached()
    assert derivative(g, 3) == M(27)
    _refused(derivative, g, 3)
    _refused(derivative, lambda x: x * g(x), 3)
    _refused(lambda: [newton(lambda x: g(x) - 27, O(1, 5)) for _ in range(2)])
    g = cached()
    # not seen: y's hit is the Dual that x stored in the same gradient, so all of the true (96, 96) is x's
    assert gradient(lambda x, y: g(x) * g(y), [2, 2]) == (M(192), M(0))
    _refused(gradient, lambda x, y: g(x) * g(y), [2, 2])
    g = cached()
    assert derivative(lambda x: g(x) * g(x), 2) == M(192)  # within one it is right

    # not seen either: the zero near (2.657, 2.942) of x**2 + y - 10, y**2 - x - 6 is lost
    def system(x, y):
        cache = {}

        def g(t):
            return cache.setdefault(str(t.value), t * t) if isinstance(t, Dual) else t * t
        return g(x) + y - 10, g(y) - x - 6
    assert solve(system, [M(0, 3), M(0, 3)]) == ()
    assert len(solve(lambda x, y: (x * x + y - 10, y * y - x - 6), [M(0, 3), M(0, 3)])) == 1
    g = lru_cache(None)(lambda x: x ** 3)
    assert derivative(g, 3) == derivative(g, 3) == M(27) and gradient(lambda x, y: g(x) * g(y), [2, 2]) == (M(96), M(96))


def test_a_memoised_function_of_constants_after_kept_duals():
    """to a cache, while a derivative runs, a kept Dual is not the constant with the same parts"""
    g = lru_cache(None)(lambda x: x + 1)
    s = _left_over(0, lambda x: x ** 3)
    g(s)
    assert s == Dual.constant(M(0))
    assert derivative(lambda x: x * g(Dual.constant(M(0))), 3) == M(1)


OWN_AT_CONSTANTS = {  # with sq(3) = 9 by an own rule, and what it is with 9
    'constant': (lambda sq: derivative(lambda x: x * sq(Dual.constant(M(3))), 2), M(9)),
    '0 x + 3': (lambda sq: derivative(lambda x: x * sq(0 * x + 3), 2), M(9)),
    'x ** 0': (lambda sq: derivative(lambda x: x * sq(x ** 0), 2), M(1)),
    'first': (lambda sq: derivative(lambda x: sq(Dual.constant(M(3))) * sq(x), 2), M(36)),
    'inside': (lambda sq: derivative(lambda x: x * derivative(lambda y: x * y * sq(Dual.constant(M(3))), 1), 2), M(36)),
    'inside, of x': (lambda sq: derivative(lambda x: x * derivative(lambda y: x * y * sq(0 * x + 3), 1), 2), M(36)),
    'both': (lambda sq: derivative(lambda x: sq(0 * x + 3) * derivative(lambda y: x * y * sq(0 * y + 3), 1), 2), M(81)),
    'after an inner one': (lambda sq: derivative(lambda x: x * derivative(sq, 3) * sq(Dual.constant(M(3))), 2), M(54)),
    'gradient': (lambda sq: gradient(lambda x, y: x * y * sq(Dual.constant(M(3))), [2, 5]), (M(45), M(18))),
    'jacobian': (lambda sq: jacobian(lambda x, y: (x * sq(0 * y + 3), y), [2, 5]), ((M(9), M(0)), (M(0), M(1)))),
    'newton': (lambda sq: newton(lambda x: x * (sq(0 * x + 3) if isinstance(x, Dual) else 9) - 27, O(0, 5)),
               (Root(O(3), True),)),
    'solve': (lambda sq: [tuple(r) for r in solve(lambda x, y: (
        x * (sq(0 * y + 3) if isinstance(x, Dual) else 9) - 27, x - y), [O(0, 5), O(0, 5)])], [((O(3), O(3)), True)]),
}


@pytest.mark.parametrize('name', OWN_AT_CONSTANTS)
def test_a_memoised_own_rule_at_a_constant(name):
    """made by hand of constants, before a Dual that varies was read: a constant, right in a later derivative too"""
    use, expected = OWN_AT_CONSTANTS[name]
    sq = lru_cache(None)(_own_square)
    assert [use(sq) for _ in range(3)] == [expected] * 3


READS = [lambda x: x.value, lambda x: x.derivative, repr, str, lambda x: x == x + 0]


@pytest.mark.parametrize('kind', [M, O, lambda x: DecoratedInterval(O(x))])
def test_a_dual_by_hand_that_may_vary_is_refused(kind):
    """with the derivative 0 as a constant has, but made after a Dual that varies was read"""
    zero = kind(0)
    for f in (lambda x: Dual(x.value ** 3, 3 * x.value ** 2 * x.derivative), lambda x: Dual(x.value ** 3, 3 * x.value ** 2)):
        s = _left_over(zero, f)
        assert s.derivative == zero
        _refused(derivative, lambda x: x * s, kind(3))
        kept = []
        derivative(lambda x: derivative(lambda y: kept.append(f(y)) or y, zero) * x, kind(3))
        # made inside of the outer one
        derivative(lambda x: derivative(lambda y: kept.append(Dual(x.value ** 3, 3 * x.value ** 2)) or y, kind(1)) * x, zero)
        for s in kept:
            _refused(derivative, lambda x: x * s, kind(3))
    for read in READS:
        s = _left_over(kind(2), lambda x: (read(x), Dual(kind(4), zero))[1])
        _refused(derivative, lambda x: x * s, kind(3))
        with ThreadPoolExecutor(1) as pool:
            s = _left_over(kind(2), lambda x: (pool.submit(read, x).result(), Dual(kind(4), zero))[1])
        _refused(derivative, lambda x: x * s, kind(3))
    # made of one of a derivative that runs in another thread, which uses it
    with ThreadPoolExecutor(1) as pool:
        kept = []
        _refused(derivative, lambda x: x * pool.submit(
            lambda: (derivative(lambda y: (x.value, kept.append(Dual(kind(4), zero)))[1] or y, kind(1)), kept[0])[1]).result(), kind(3))
    s = _left_over(kind(2), lambda x: Dual(kind(4), kind(1)))  # it says that it varies
    _refused(derivative, lambda x: x * s, kind(3))


def test_a_memoised_own_rule_at_a_constant_after_the_variable():
    """not told from an own `x ** 3` at 0: refused the second time, not wrong. its value is a constant"""
    sq = lru_cache(None)(_own_square)
    assert derivative(lambda x: sq(x) * sq(Dual.constant(M(3))), 2) == M(36)
    _refused(derivative, lambda x: sq(x) * sq(Dual.constant(M(3))), 2)
    assert derivative(lambda x: sq(x) * sq(Dual.constant(M(3))).value, 2) == M(36)


def test_a_task_that_outlives_its_derivative():
    """no derivative runs in it then, or only the outer one"""
    async def main():
        kept, tasks = [], []

        async def later():
            await asyncio.sleep(0)
            assert kept[0] ** 3 == Dual(M(8), M(12)) and Dual.variable(M(5)) ** 2 == Dual(M(25), M(10))
            assert pickle.loads(pickle.dumps(kept[0])) == kept[0]
            _refused(derivative, lambda x: x * kept[0], 3)
            by_hand = Dual.variable(M(5))  # a constant to a later one, as anywhere
            d = derivative(lambda x: x * by_hand, 3)
            assert (d.value if isinstance(d, Dual) else d) == M(5)
            return derivative(lambda x: x ** 2, 3)

        def f(x):
            kept.append(x)
            tasks.append(asyncio.get_running_loop().create_task(later()))
            return x
        derivative(f, 2)
        return await tasks[0]
    assert asyncio.run(main()) == M(6)


def test_a_pickle_loaded_in_another_derivative():
    """it is a Dual made by hand there: of its variable, which is not seen"""
    kept = []
    derivative(lambda x: kept.append(pickle.dumps(x ** 3)) or x, 2)
    assert derivative(lambda x: pickle.loads(kept[0]), 5) == M(12)


def test_a_kept_dual_where_no_derivative_runs():
    s, t = _left_over(2), _left_over(5)
    x, y = Dual.variable(M(2)), Dual.variable(M(5))
    for f in ALONE:
        assert f(s) == f(x) and repr(f(s)) == repr(f(x))
    for f in WITH:
        assert f(s, t) == f(x, y) == f(s, y) == f(x, t)
    assert hash(s) == hash(x) and str(s) == str(x)
    assert Dual(s.value, s.derivative) == s


def test_a_kept_dual_is_read_and_copied_anywhere():
    s = _left_over(2, lambda x: x ** 2)

    def f(x):
        assert (s.value, s.derivative, str(s)) == (M(4), M(4), '[4] d [4]') and repr(s) and hash(s) is not None
        assert s == s and s != x and copy.copy(s) is copy.deepcopy(s) is s
        _refused(pickle.dumps, s)  # what is loaded would be a Dual of this derivative, by hand
        return x * s.value * s.derivative
    assert derivative(f, 3) == M(16)
    assert pickle.loads(pickle.dumps(s)) == s


def test_a_kept_dual_in_threads():
    s = _left_over(2)
    with ThreadPoolExecutor(1) as pool:
        for f in (lambda x: x * s, lambda x: s ** 3, lambda x: s):
            _refused(derivative, lambda x: pool.submit(f, x).result(), 3)
            _refused(derivative, lambda x: x + pool.submit(f, x).result(), 3)
            _refused(lambda: pool.submit(derivative, f, 3).result())
        # of a derivative that ran in the other thread
        kept = pool.submit(_left_over, 2).result()
        _refused(derivative, lambda x: x * kept, 3)
        # one running elsewhere does not matter to a thread that runs none
        assert derivative(lambda x: x * pool.submit(lambda: (s ** 3).value).result(), 3) == M(8)


def test_a_kept_dual_and_exceptions():
    """what is kept of a derivative that raised is left over too; one that was refused leaves nothing behind"""
    kept = []

    def raises(x):
        kept.append(x)
        raise ValueError
    with pytest.raises(ValueError):
        derivative(raises, 2)
    s = kept[0]
    _refused(derivative, lambda x: x * s, 3)
    assert s ** 3 == Dual.variable(M(2)) ** 3
    assert derivative(lambda x: x ** 3, 3) == M(27)

    def swallows(x):
        try:
            return x * s
        except NestedDerivativeError:
            return x ** 2
    assert derivative(swallows, 3) == M(6) and gradient(lambda x, y: swallows(x) * y, [3, 2]) == (M(12), M(9))
    assert derivative(lambda x: x * derivative(swallows, x), 3) == M(12)


# WHERE THE INNER FUNCTION IS UNDEFINED

PARTIAL = {  # a function of x, where it is defined
    'sqrt': (lambda x: x.sqrt(), lambda r: r >= 0),
    'log': (lambda x: x.log(), lambda r: r > 0),
    'log1p': (lambda x: x.log1p(), lambda r: r > -1),
    'asin': (lambda x: x.asin(), lambda r: abs(r) <= 1),
    'acosh': (lambda x: x.acosh(), lambda r: r >= 1),
    'atanh': (lambda x: x.atanh(), lambda r: abs(r) < 1),
    'acoth': (lambda x: x.acoth(), lambda r: abs(r) > 1),
    '1 / (x + 2)': (lambda x: 1 / (x + 2), lambda r: r != -2),
    '(x + 2) ** -3': (lambda x: (x + 2) ** -3, lambda r: r != -2),
    'x ** 1/2': (lambda x: x ** 0.5, lambda r: r >= 0),
    'x ** x': (lambda x: x ** x, lambda r: r > 0),
    '0 * log': (lambda x: 0 * x.log(), lambda r: r > 0),
    'sqrt(1 - x) of 3': (lambda x: (1 - x).rootn(4), lambda r: r <= 1),
}
AROUND = {  # x, of a derivative that does not name h(x) in what it gives
    'added': lambda h, x: derivative(lambda y: x * y + h(x), 1),
    'gradient': lambda h, x: gradient(lambda y, z: x * y + h(x) + z, [1, 2])[0],
    'jacobian': lambda h, x: jacobian(lambda y, z: (z, x * y + h(x)), [1, 2])[1][0],
    'at it': lambda h, x: x - 5 + derivative(lambda y: 5 * y, h(x)),
    'a number at it': lambda h, x: x - 5 + gradient(lambda y, z: 5 * z, [h(x), 1 + 0 * x])[1],
    'two deep': lambda h, x: derivative(lambda y: derivative(lambda z: x * y * z + h(x), 1), 1),
    'in the middle': lambda h, x: derivative(lambda y: x * y + derivative(lambda z: h(x) + z, 1), 1),
    'constant': lambda h, x: x + derivative(lambda y: h(x) + 0 * y, 1),
    'thread': lambda h, x: _in_a_thread(lambda: derivative(lambda y: x * y + h(x), 1)),
}


@settings(max_examples=120, deadline=None)
@given(st.sampled_from(sorted(PARTIAL)), st.sampled_from(sorted(AROUND)),
       st.sampled_from([-3, -2, Q(-3, 2), -1, Q(-1, 2), 0, Q(1, 2), 1, 2, 4]), st.sampled_from([(-9, 9), (0, 0), (0, 3), (-3, 1)]))
@example('sqrt', 'added', -2, (-9, 9))
def test_no_zero_is_proved_where_the_inner_function_is_undefined(name, how, r, around):
    h, defined = PARTIAL[name]
    wide = O(r + around[0], r + around[1])

    def f(x):
        return AROUND[how](h, x) - r
    for found in ([(q.interval, q.unique) for q in newton(f, wide, max_steps=40)],
                  [(q.box[0], q.unique) for q in solve(lambda x, w: (f(x), w - 1), [wide, O(0, 3)], max_steps=40)],
                  [(q.box[1], q.unique) for q in solve(lambda w, x: (w - x, f(x)), [wide, wide], max_steps=40)]):
        assert not any(unique and r in s for s, unique in found) or defined(r), found
        assert any(r in s for s, _ in found) or not defined(r), found
    if not defined(r):
        d = derivative(lambda x: x * AROUND[how](h, x), DecoratedInterval(wide))
        assert d.decoration is Decoration.TRV, d


def test_no_box_is_proved_where_the_inner_function_is_undefined():
    """the simplest point of a box that solve gives up on is the undefined zero: x + 2 is the derivative's value at -2"""
    roots = solve(lambda x, w: (derivative(lambda y: x * y + x.sqrt(), 1) + 2, w), [O(-9, 9), O(-1, 1)])
    assert not any(unique for _, unique in roots), roots


def test_an_output_that_is_defined_keeps_its_decoration():
    """a jacobian's rows are each decorated by their own output"""
    seen = []

    def f(x):
        rows = jacobian(lambda y, z: (x * y + x.sqrt(), x * z), [1, 2])
        seen.extend(e.value.decoration if isinstance(e, Dual) else e.decoration for row in rows for e in row)
        return rows[1][1]
    assert derivative(f, DecoratedInterval(O(-1, 1))) == DecoratedInterval(O(1))
    assert seen == [Decoration.TRV] * 2 + [Decoration.COM] * 2
    # by itself a derivative goes with the value, which says it
    root = DecoratedInterval(O(-1, 1)).sqrt()
    assert derivative(lambda y: y + root, DecoratedInterval(O(1))) == DecoratedInterval(O(1))
    # inside another one it does not, whether it uses that one's Dual or not, and nor do the outer derivatives in it
    assert derivative(lambda x: x * derivative(lambda y: y + root, 1), DecoratedInterval(O(1))).decoration is Decoration.TRV
    kept = []
    derivative(lambda x: kept.append(derivative(lambda y: x * y + root, 1).derivative) or x, DecoratedInterval(O(1)))
    assert kept == [DecoratedInterval(O(1), Decoration.TRV)]


def test_a_slope_joined_of_three_derivatives():
    """d/da d/db of a b ** (a - 1), the slope of b ** a, at b = 0 and a = 1: it jumps there. the 1 that joins it at b = 0
    is a Dual of a's derivative beside those of b's"""
    for lift in (O, lambda x: DecoratedInterval(O(x))):
        d = derivative(lambda a: derivative(lambda b: b * derivative(lambda c: c ** a, b), lift(0)), lift(1))
        assert d == (DecoratedInterval(O(), Decoration.TRV) if isinstance(d, DecoratedInterval) else O())


def test_a_solver_says_what_dual_it_was_given():
    kept = []
    derivative(lambda y: kept.append(y) or y, 3)
    with pytest.raises(NestedDerivativeError, match=LEFT_OVER):
        newton(lambda x: x - kept[0], O(0, 5))
    by_hand = Dual.variable(O(2))
    with pytest.raises(NestedDerivativeError, match='not one of its arguments'):
        newton(lambda x: x - by_hand, O(0, 5))
    with pytest.raises(NestedDerivativeError, match='not one of its arguments'):
        derivative(lambda x: x * len(newton(lambda y: y - x, O(0, 5))), O(1))


# SLOPES THAT LEAVE THE DOUBLES WHERE THE DERIVATIVE DOES NOT (IV-97)

def _second(f, x):
    return derivative(lambda t: derivative(f, t), x)


def _root_second(a, x, e, digits=60):
    """`e (e - 1) (a x) ** (e - 2) a ** 2`, the second derivative of `(a x) ** e`"""
    with localcontext() as ctx:
        ctx.prec, ctx.Emin, ctx.Emax = digits, -10 ** 6, 10 ** 6
        a, x, e = (Decimal(q.numerator) / q.denominator for q in map(Q, (a, x, e)))
        return Q(e * (e - 1) * ((e - 2) * (a * x).ln()).exp() * a * a)


def _near(got, want):
    """a set at a point against the reference: to nearest within some ulps, outward around it and as tight"""
    lo, hi = Q(got.inf), Q(got.sup)
    slack = abs(want) * Q(1, 10 ** 13)
    if isinstance(got, OutwardMultiInterval):
        assert lo <= want <= hi, (got, float(want))
    assert want - slack <= lo <= hi <= want + slack, (got, float(want))


@pytest.mark.parametrize('cls', [M, O])
@pytest.mark.parametrize('a, b, x', [(1e200, 0, 0.3), (1e200, 0, -0.3), (-1e300, 0, 7.0), (1e160, 0, 0.5), (1e155, 0, 2.0),
                                     (1e200, 1e160, 1e-30)])
def test_atan_acot_and_acoth_of_a_huge_multiple(cls, a, b, x):
    """`1 / (1 + u ** 2)` was 0 before the inner derivative multiplied it: the derivative of `atan(x * 1e200)` was `[0.0]`"""
    x, u = cls(x), Q(a) * Q(x) + Q(b)
    of = {'atan': (1, 1), 'acot': (-1, 1), 'acoth': (1, -1)}  # the derivative is `sign / (1 + s u ** 2)`
    for name, (sign, s) in of.items():
        def f(t, name=name):
            return getattr(t * a + b, name)()
        d = sign / (1 + s * u ** 2)
        _near(derivative(f, x), d * Q(a))
        second = -2 * s * sign * u / (1 + s * u ** 2) ** 2 * Q(a) ** 2
        if abs(second) > 2.0 ** -1000 and abs(Q(a) ** 2 * u) < 2 ** 5000:
            _near(_second(f, x), second)
        _near(gradient(lambda t, y, f=f: f(t) * y, [x, cls(2)])[0], 2 * d * Q(a))


@pytest.mark.parametrize('cls', [M, O])
def test_atan_and_acoth_of_a_huge_multiple_over_a_piece(cls):
    """across 0, and up to infinity, the far part alone is taken apart: no end is worse than it was"""
    d = derivative(lambda t: (t * 1e200).atan(), cls(-1, 1))
    slack = Q(1, 10 ** 13)
    assert (1 - slack) / 10 ** 200 <= Q(d.inf) <= (1 + slack) / 10 ** 200 and Q(d.sup) >= Q(1e200)
    d = derivative(lambda t: (t * 1e200).acoth(), cls(-1, 1))  # a pole at +-1e-200
    assert d.inf == -math.inf and -1.1e-200 < d.sup < -0.9e-200
    assert derivative(lambda t: (t * 1e200).atan(), cls(1, math.inf)).inf == 0


def _third(f, x):
    return derivative(lambda t: _second(f, t), x)


def _third_of(name, a, x):
    """the third derivative of `atan`, `acot` or `acoth` of `a t` at x"""
    a, u = Q(a), Q(a) * Q(x)
    if name == 'acoth':
        return a ** 3 * (2 + 6 * u ** 2) / (1 - u ** 2) ** 3
    return (1 if name == 'atan' else -1) * a ** 3 * (6 * u ** 2 - 2) / (1 + u ** 2) ** 3


@pytest.mark.parametrize('cls', [M, O])
@pytest.mark.parametrize('name', ['atan', 'acot', 'acoth'])
@pytest.mark.parametrize('a, x', [(1e300, 1e-110), (1e300, -1e-110), (-1e300, 1e-110), (1e304, 1e-117)])
def test_the_third_derivative_of_atan_acot_and_acoth_of_a_huge_multiple(cls, name, a, x):
    """IV-97: taken apart, `1 / u` had a second derivative that overflowed times `u'`: `[-inf]`, or all of the reals"""
    def f(t):
        return getattr(t * a, name)()
    want = _third_of(name, a, x)
    # in a gradient, part by part
    in_gradient = derivative(lambda s: gradient(lambda t, y: derivative(f, t) * y, [s, cls(1)])[0], cls(x))
    for got in (_third(f, cls(x)), in_gradient):
        if cls is M or name == 'acoth':
            _near(got, want)
        else:  # outward, `1 / (1 + u ** 2)` gives all of the reals here in either form
            assert want in got


@pytest.mark.parametrize('name', ['atan', 'acot', 'acoth'])
def test_the_third_derivative_of_a_huge_multiple_over_a_piece_stays_bounded(name):
    """IV-97: an outward one had an infinite end, taken apart, and none in the plain product"""
    a, x, y = 1e203, 1e-51, 1e-25
    d = _third(lambda t: getattr(t * a, name)(), O(x, y))
    assert -math.inf < d.inf and d.sup < math.inf
    assert _third_of(name, a, x) in d and _third_of(name, a, y) in d


def test_the_third_derivative_of_acoth_of_a_huge_multiple_over_a_piece():
    """IV-97: the same over a piece, where it had `[-inf]` beside a part that ended short of the values next to 0"""
    want = _third_of('acoth', 1e202, 1e-49)
    for cls in (M, O):
        d = _third(lambda t: (t * 1e202).acoth(), cls(1e-49, 1e-3))
        assert abs(Q(d.inf) - want) <= abs(want) * Q(1, 10 ** 13) and d.sup == 0
    assert 0 in _third(lambda t: (t * 1e202).acoth(), M(-0.0033, math.inf))


@pytest.mark.parametrize('cls', [M, O])
@pytest.mark.parametrize('a, x', [(1e-300, 0.3), (1e-250, 5.0), (1e-200, 1e-60), (1e300, 0.3), (1e250, 5.0)])
def test_the_second_derivative_of_a_root_of_a_tiny_or_a_huge_multiple(cls, a, x):
    """`u ** (e - 2)` overflowed, or was 0, before `u'` multiplied it: rootn(5) of `x * 1e-300` gave `[-inf]`"""
    for n in (4, 5, 8, 9):
        _near(_second(lambda t: (t * a).rootn(n), cls(x)), _root_second(a, x, Q(1, n)))
    for e in (0.2, 0.5, Q(1, 3), Q(3, 10), 0.75):
        _near(_second(lambda t: (t * a) ** e, cls(x)), _root_second(a, x, e))
    # an odd root of a negative, and the sets of a gradient
    _near(_second(lambda t: (t * -a).rootn(5), cls(x)), -_root_second(a, x, Q(1, 5)))
    _near(derivative(lambda t: gradient(lambda y, z: (y * a).rootn(5) * z, [t, cls(1)])[0], cls(x)),
          _root_second(a, x, Q(1, 5)))
