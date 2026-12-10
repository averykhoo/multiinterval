"""
the library's "quiet" spans silence the calling thread's warnings only (IV-19, M16b)

`warnings.catch_warnings` mutates the process-wide filters (before python 3.14), so one thread's quiet span
silenced a loud call on another thread. the spans now use `applicator.silenced`, a context variable. each
test holds a quiet span open in one thread (an event, no sleeping) while another thread makes a loud call,
under an `always` filter set before the threads start, and the loud warning must be seen.
"""
import threading
import warnings

import pytest

from multiinterval import ieee1788
from multiinterval import solver
from multiinterval.applicator import silenced
from multiinterval.decorated import _quietly
from multiinterval.errors import EmptySetPropagationWarning
from multiinterval.errors import HullWarning
from multiinterval.errors import IntervalWarning
from multiinterval.multi_interval import MultiInterval


def _loud():
    """a library call that warns: an empty operand"""
    return MultiInterval() + MultiInterval(1)


def _hold_ieee(inside, release):
    def op():
        inside.set()
        assert release.wait(30)
        return 0

    ieee1788._call(op)


def _hold_quietly(inside, release):
    def op():
        inside.set()
        assert release.wait(30)
        return 0

    _quietly(op)


def _hold_newton(inside, release):
    def f(x):
        if not inside.is_set():
            inside.set()
            assert release.wait(30)
        return x * x - 2

    solver.newton(f, MultiInterval(1, 2))


@pytest.mark.parametrize('hold', [_hold_ieee, _hold_quietly, _hold_newton], ids=lambda h: h.__name__)
def test_a_quiet_span_does_not_silence_another_thread(hold):
    inside, release = threading.Event(), threading.Event()
    errors = []

    def holder():
        try:
            hold(inside, release)
        except BaseException as e:  # noqa: B902 (reported on the main thread)
            errors.append(e)
            inside.set()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        t = threading.Thread(target=holder)
        t.start()
        try:
            assert inside.wait(30)
            loud = threading.Thread(target=_loud)
            loud.start()
            loud.join(30)
        finally:
            release.set()
            t.join(30)
    assert not errors
    assert [w.category for w in caught] == [EmptySetPropagationWarning]


def test_a_quiet_span_silences_its_own_thread_and_ends():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        with silenced(IntervalWarning):
            _loud()
        assert not caught
        _loud()
    assert [w.category for w in caught] == [EmptySetPropagationWarning]


def test_silenced_takes_categories_and_subclasses_and_nests():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        with silenced(HullWarning):
            _loud()
            with silenced(EmptySetPropagationWarning):
                _loud()
            _loud()
    assert [w.category for w in caught] == [EmptySetPropagationWarning, EmptySetPropagationWarning]


def test_a_quiet_span_is_released_by_an_exception():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        with pytest.raises(ZeroDivisionError):
            with silenced(IntervalWarning):
                1 / 0
        _loud()
    assert len(caught) == 1
