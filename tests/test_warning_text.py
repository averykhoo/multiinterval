"""
the library's warnings as a user meets them: one text per kind and operation, so python's default filter shows one
line's warning once (IV-101), the values on the instance, and the operation as the caller wrote it (IV-102)
"""
import copy
import pickle
import traceback
import warnings

import pytest

from multiinterval import DomainClippedWarning
from multiinterval import IndeterminateResultWarning
from multiinterval import IntervalWarning
from multiinterval import MultiInterval as M
from multiinterval import OutwardMultiInterval as O
from multiinterval import PowerLimitWarning
from multiinterval import PrecisionLimitWarning
from multiinterval import backend
from multiinterval import derivative
from multiinterval import elementary
from multiinterval import functions
from multiinterval import text_to_interval


def _seen(call, action='always'):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter(action)
        call()
    return caught


@pytest.mark.parametrize('call', [
    lambda k: M(k) / M(0),
    lambda k: M(k) // M(0),
    lambda k: M(0) ** -k,
    lambda k: M(0).atan2(M(0)) if k % 2 else M(0).atan2(M(0.0)),
    lambda k: M(k) ** (2 ** 40 + k),
    lambda k: text_to_interval(f'[1e{10 ** 9 + k}, inf]'),
])
def test_one_line_warns_once_whatever_the_operands(call):
    def loop():
        for k in range(1, 50):
            call(k)
    assert len(_seen(loop, 'default')) == 1


def test_the_operands_are_on_the_warning_and_in_a_note():
    message = _seen(lambda: M(3) / M(0))[0].message
    assert (message.op, message.operands) == ('/', ('[3]', '[0]'))
    assert message.__notes__ == ['operands: [3], [0]']
    assert '[3]' not in str(message)
    for again in (pickle.loads(pickle.dumps(message)), copy.copy(message), copy.deepcopy(message)):
        assert (str(again), again.op, again.operands, again.__notes__) == (
            str(message), message.op, message.operands, message.__notes__)


def test_as_an_error_the_traceback_shows_the_operands():
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        with pytest.raises(IndeterminateResultWarning) as raised:
            M(3) / M(0)
    assert 'operands: [3], [0]' in ''.join(traceback.format_exception(raised.value))


def test_a_long_exponent_is_an_operand():
    message = _seen(lambda: M(2) ** 2 ** 60)[0].message
    assert isinstance(message, PowerLimitWarning)
    assert message.operands == ('<a 61-bit int>',)


@pytest.mark.parametrize('call, ops', [
    (lambda: M(3) + M(), ['+']),
    (lambda: M(3) - M(), ['-']),
    (lambda: M(3) * M(), ['*']),
    (lambda: -M(), ['-']),
    (lambda: M().maximum(1), ['maximum']),
    (lambda: M(3) // M(0, 2), ['//']),  # floor's HullWarning
    (lambda: M(3) % M(0, 2), ['%']),
    (lambda: divmod(M(3), M(0, 2)), ['divmod', 'divmod']),
    (lambda: M(0) ** -1, ['**']),
    (lambda: M(-4, 4) ** M(0.5), ['**']),
    (lambda: M().hypot(1), ['hypot']),
    (lambda: M(float('inf')).fma(0, 1), ['fma']),
    (lambda: derivative(lambda x: x.sqrt(), 0), ["sqrt's derivative"]),
    (lambda: derivative(lambda x: x.log(), 0), ["log's derivative"]),
    (lambda: derivative(lambda x: 1 / x, 0), ['/', "/'s derivative", "/'s derivative"]),
    (lambda: derivative(lambda x: derivative(lambda y: y.sqrt(), x), 0), ["sqrt's derivative"]),
    (lambda: derivative(lambda x: x.asin(), 1), ["asin's derivative"]),
])
def test_a_warning_names_what_the_caller_wrote(call, ops):
    caught = [w for w in _seen(call) if isinstance(w.message, IntervalWarning)]
    assert sorted({w.message.op for w in caught}) == sorted(set(ops))
    assert all(str(w.message).startswith(f'{w.message.op}: ') for w in caught)
    assert {w.filename for w in caught} == {__file__}  # the caller's line, past every frame of the library's


def test_a_clip_names_the_function():
    caught = _seen(lambda: M(-4, 4).sqrt())
    assert [(w.category, w.message.op) for w in caught] == [(DomainClippedWarning, 'sqrt')]


def test_a_hypot_that_gives_up_names_hypot(monkeypatch):
    """IV-101: the square root inside it gives up; the warning is the caller's op's"""
    monkeypatch.setattr(elementary, '_WORK_BUDGET', 1)
    monkeypatch.setattr(backend, 'fast', None)
    caught = _seen(lambda: functions.hypot(O(1.0).cuts, O(2.0 ** -300).cuts, outward=True))
    assert [(w.category, w.message.op) for w in caught] == [(PrecisionLimitWarning, 'hypot')]


def test_a_literal_that_was_not_built_is_the_operand():
    text = '[1e1000000001, inf]'
    message = _seen(lambda: text_to_interval(text))[0].message
    assert (message.op, message.operands) == ('literal', (repr(text),))
