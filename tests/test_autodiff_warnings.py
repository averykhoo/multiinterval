"""
the two warnings of a derivative to nearest that may be wrong because a step left the doubles (IV-92, IV-98; D-154): a
0.0 kept beside an overflowed factor, and a nested derivative that came out infinite. they change no result
"""
import contextvars
import math
import warnings

import pytest

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval as M
from multiinterval import OutwardMultiInterval as O
from multiinterval import newton
from multiinterval.autodiff import derivative
from multiinterval.autodiff import Dual
from multiinterval.autodiff import gradient
from multiinterval.autodiff import jacobian
from multiinterval.errors import IndeterminateResultWarning

ZERO = 'a derivative that is 0.0 met a factor'
BLOWN = 'a nested derivative came out infinite'


def nth(f, n):
    for _ in range(n):
        f = (lambda g: lambda t: derivative(g, t))(f)
    return f


def ours(go):
    """what `go()` gives, and which of the two warnings it issued"""
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always')
        result = go()
    return result, [w for w in seen if str(w.message).startswith((ZERO, BLOWN))]


def underflowed(t):
    return (1000 + t * 1e-200 * 1e-200).exp()


def steep(t):
    return (t * 1e200).atan()


@pytest.mark.parametrize('go, message, result', [
    (lambda: derivative(underflowed, M(1.0)), ZERO, '[0.0]'),
    (lambda: derivative(underflowed, 1.0), ZERO, '[0.0]'),
    (lambda: derivative(underflowed, DecoratedInterval(M(1.0))), ZERO, '[0.0]_dac'),
    (lambda: derivative(lambda t: (1000 + t * 1e-200 * 1e-200 * 5).exp(), M(1.0)), ZERO, '[0.0]'),
    (lambda: nth(underflowed, 2)(M(1.0)), ZERO, '[0.0]'),
    (lambda: derivative(lambda x: x * derivative(lambda y: (1000 + x + y * 1e-200 * 1e-200).exp(), x), M(1.0)),
     ZERO, None),
    (lambda: nth(steep, 2)(M(1e-60)), BLOWN, '[-inf]'),
    (lambda: nth(lambda t: t.log(), 2)(M(1e-300)), BLOWN, '[-inf]'),
    (lambda: nth(lambda t: t.exp(), 3)(M(1000.0)), BLOWN, '[inf]'),
    (lambda: nth(lambda t: 2 ** t, 2)(M(2000.0)), BLOWN, '[inf]'),
])
def test_warns_once_at_the_caller(go, message, result):
    got, seen = ours(go)
    assert result is None or str(got) == result
    assert [str(w.message)[:len(message)] for w in seen] == [message]
    assert seen[0].category is IndeterminateResultWarning
    assert seen[0].filename == __file__
    assert 'OutwardMultiInterval' in str(seen[0].message)


def test_a_zero_beside_a_singularity_does_not_warn():
    """the factor is infinite because the box touches the singular point, with no overflow"""
    result, seen = ours(lambda: gradient(lambda x, y: (x * x + y * y).sqrt(), [M(0.0, 1.0), M(0.0)]))
    assert math.isinf(result[0].sup) and seen == []


def test_a_first_derivative_infinite_beside_a_kept_zero_warns_of_the_zero_only():
    _, seen = ours(lambda: derivative(lambda x: underflowed(x) + (x * 1000.0).exp(), M(1.0)))
    assert [str(w.message).startswith(ZERO) for w in seen] == [True]


@pytest.mark.parametrize('f', [
    lambda x, y: (x * 1000.0).exp() + y,
    lambda x, y: (x * 1000.0).exp() * 2.0 + y,
    lambda x, y: (x * 1000.0).atan().exp() * (x * 1000.0).exp() + y,
    lambda x, y: x ** 1000.0 + y,
    lambda x, y: (x * 1e-320).rootn(-1) + y,
    lambda x, y: x * y + 2.0 ** x,
])
def test_a_partial_by_a_variable_that_a_term_lacks_does_not_warn(f):
    for x in (1.0, 1000.0):
        assert ours(lambda: gradient(f, [x, 2.0]))[1] == []
        assert ours(lambda: jacobian(lambda a, b: (f(a, b), f(a, b) * 2), [x, 2.0]))[1] == []
        assert ours(lambda: derivative(lambda x: gradient(f, [x, 2.0])[1], x))[1] == []


def test_an_underflowed_partial_beside_a_term_that_lacks_the_variable_warns():
    _, seen = ours(lambda: gradient(lambda x, y: (1000 + x + y * 1e-200 * 1e-200).exp(), [1.0, 1.0]))
    assert [str(w.message).startswith(ZERO) for w in seen] == [True]


BINARY = [lambda x, e: x + e, lambda x, e: e + x, lambda x, e: x - e, lambda x, e: e - x, lambda x, e: x * e,
          lambda x, e: e * x, lambda x, e: x / e, lambda x, e: e / x, lambda x, e: x ** e, lambda x, e: e ** x]


@pytest.mark.parametrize('op', BINARY)
def test_an_underflow_in_either_operand_is_kept_track_of(op):
    result, seen = ours(lambda: gradient(lambda x, y: (1000 + op(x, 2 + y * 1e-200 * 1e-200)).exp(), [2.0, 1.0]))
    assert str(result[1]) == '[0.0]'
    assert [str(w.message).startswith(ZERO) for w in seen] == [True]


def test_a_context_kept_from_a_call_that_is_over_still_warns():
    kept = []
    derivative(lambda t: (kept.append(contextvars.copy_context()), t)[1], 1.0)
    _, seen = ours(lambda: kept[0].run(derivative, underflowed, 1.0))
    assert [str(w.message).startswith(ZERO) for w in seen] == [True]


def test_once_for_several_derivatives_of_one_call():
    for go in (lambda: gradient(lambda x, y: underflowed(x) + underflowed(y), [1.0, 1.0]),
               lambda: jacobian(lambda x, y: (underflowed(x), underflowed(y)), [1.0, 1.0])):
        _, seen = ours(go)
        assert [str(w.message).startswith(ZERO) for w in seen] == [True]


def test_is_a_tripwire():
    with pytest.raises(IndeterminateResultWarning, match=ZERO):
        derivative(underflowed, M(1.0))


@pytest.mark.parametrize('go', [
    lambda: derivative(underflowed, O(1.0)),
    lambda: nth(steep, 2)(O(1e-60)),
    lambda: nth(steep, 3)(O(1e-60)),
    lambda: nth(lambda t: t.exp(), 2)(O(1000.0)),
    lambda: derivative(underflowed, DecoratedInterval(O(1.0))),
    lambda: derivative(lambda t: (1000 + t * t).exp(), O(0.0)),
])
def test_the_outward_class_does_not_warn(go):
    assert ours(go)[1] == []


@pytest.mark.parametrize('f', [
    lambda t: (1000 + t * 0).exp(),
    lambda t: (1000 + t * 0.0).exp(),
    lambda t: (t * 0 + 1000).exp() + t,
    lambda t: Dual.constant(M(1000.0)).exp() + t,
    lambda t: (1000 + t - t).exp(),  # an exact 0, which no underflow gives
])
def test_a_constant_beside_an_overflow_does_not_warn(f):
    for n in (1, 2, 3):
        assert ours(lambda: nth(f, n)(M(1.0)))[1] == []


def test_a_first_derivative_past_the_doubles_does_not_warn():
    result, seen = ours(lambda: derivative(lambda t: t.exp(), M(1000.0)))
    assert str(result) == '[inf]' and seen == []


INFINITE = {
    'sqrt': (lambda t: t.sqrt(), [0.0, (0.0, 1.0)]),
    'cbrt': (lambda t: t.cbrt(), [0.0, (-1.0, 1.0)]),
    'rootn4': (lambda t: t.rootn(4), [0.0, (0.0, 2.0)]),
    'rootn-3': (lambda t: t.rootn(-3), [0.0, (-1.0, 1.0)]),
    'log': (lambda t: t.log(), [0.0, (0.0, 1.0)]),
    'reciprocal': (lambda t: 1 / t, [(-1.0, 1.0)]),
    'asin': (lambda t: t.asin(), [1.0, (-1.0, 1.0)]),
    'acos': (lambda t: t.acos(), [-1.0, (0.0, 1.0)]),
    'atanh': (lambda t: t.atanh(), [1.0, (-1.0, 1.0)]),
    'acoth': (lambda t: t.acoth(), [1.0, (1.0, 2.0)]),
    'acosh': (lambda t: t.acosh(), [1.0, (1.0, 2.0)]),
    'pow0.5': (lambda t: t ** 0.5, [0.0, (0.0, 1.0)]),
    'csc': (lambda t: t.csc(), [(-1.0, 1.0)]),
    'norm': (lambda t: (t * t).sqrt(), [0.0, (-1.0, 1.0)]),
}


@pytest.mark.parametrize('name', INFINITE)
def test_a_derivative_infinite_at_a_singularity_does_not_warn(name):
    f, points = INFINITE[name]
    for p in points:
        x = M(*p) if isinstance(p, tuple) else M(p)
        for n in (1, 2, 3):
            assert ours(lambda: nth(f, n)(x))[1] == [], (p, n)


ORDINARY = [f for f, _ in INFINITE.values()] + [
    lambda t: getattr(t, name)() for name in
    'exp expm1 exp2 exp10 log2 log10 log1p sin cos tan cot sec csc atan acot sinh cosh tanh coth sech csch asinh'.split()
] + [
    abs, lambda t: t ** 2, lambda t: t ** -3, lambda t: t ** 1.5, lambda t: 2 ** t, lambda t: t ** t,
    lambda t: t * t * t - 2 * t + 1, lambda t: (t + 1) / (t * t + 1), lambda t: (-t * t / 2).exp(),
    lambda t: 1 / (1 + (-t).exp()), lambda t: (t - t).exp(), lambda t: t * 0 + t.sin() * 0.0,
]


@pytest.mark.parametrize('x', [M(0.0), M(1.0), M(-1.0), M(0.5), M(3), M(-20.0), M(1e-8), M(-2.0, 3.0), M(0.5, 0.75)],
                         ids=str)
def test_ordinary_functions_do_not_warn(x):
    for f in ORDINARY:
        for n in (1, 2, 3):
            assert ours(lambda: nth(f, n)(x))[1] == []
        assert ours(lambda: gradient(lambda a, b: f(a) * b + a, [x, 0.5]))[1] == []


# intervals with the pole of a trig function, of 1/t or of log inside, at an end, a double from it, or not at all
ENDS = [(1.5, 1.6), (1.0, math.pi / 2), (math.pi / 2, 2.0), (1.5707963267948963, 1.5707963267948966), (3.0, 3.5),
        (3.0, math.pi), (2.0, 4.0), (4.0, 5.0), (10.0, 12.0), (-1.0, 1.0), (0.0, 1.0), (-1.0, 0.0), (1e-9, 1.0),
        (0.5, 1.0), (1.0, 2.0), (-7.0, 7.0), (0.9, 1.1)]
POLAR = [lambda t: getattr(t, name)() for name in 'tan cot sec csc log atanh acoth asin acos acosh coth csch sqrt'.split()] \
    + [lambda t: 1 / t, lambda t: t ** -2, lambda t: t.tan().atan(), lambda t: (1 / t).sin(),
       lambda t: (t.sec() + 0.5).log(), lambda t: (t.csc() * 2.5).tanh(), lambda t: 1 / (t * t - 2),
       lambda t: (1 / (t - 1)).cosh(), lambda t: 2.0 ** t.tan(), lambda t: t ** t.cot()]


@pytest.mark.parametrize('ends', ENDS, ids=str)
def test_a_pole_is_no_overflow(ends):
    """no step of these overflows"""
    x = M(*ends)
    for f in POLAR:
        for n in (1, 2, 3):
            assert ours(lambda: nth(f, n)(x))[1] == [], n
        assert ours(lambda: gradient(lambda a, b: f(a) * (b - b * 1.0) + a, [x, 1.0]))[1] == []


@pytest.mark.parametrize('go', [
    lambda: (Dual.variable(M(0.0)) ** 2 + M(0.0, 1.0)).sqrt(),
    lambda: (Dual.variable(M(1.0)) * 1.0 - Dual.variable(M(1.0)) + M(0.0, 1.0)).log(),
    lambda: (1000 + Dual.variable(M(1.0)) * 1e-200 * 1e-200).exp(),
])
def test_an_op_on_a_dual_by_hand_does_not_warn(go):
    assert ours(go)[1] == []


def test_newton_stays_quiet():
    """the suite turns every `IntervalWarning` into an error"""
    for f in (lambda t: underflowed(t) - t, steep, lambda t: derivative(steep, t),
              lambda t: (t * 1000.0).exp() - 2):
        for cls in (M, O):
            newton(f, cls(-10, 10), max_steps=50)
