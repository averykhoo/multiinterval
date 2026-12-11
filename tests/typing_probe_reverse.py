"""
type-only probe (IV-37): `mypy` and `pyrefly` read this file, nothing runs it. each public reverse function's
`@overload` stubs say a DecoratedInterval in any operand position gives a DecoratedInterval, and anything else a
MultiInterval; `assert_type` fails the lint if a stub says otherwise
"""
from typing import assert_type

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval
from multiinterval import abs_rev
from multiinterval import cos_rev
from multiinterval import cosh_rev
from multiinterval import mul_rev
from multiinterval import pow_rev1
from multiinterval import pow_rev2
from multiinterval import pown_rev
from multiinterval import sin_rev
from multiinterval import sqr_rev
from multiinterval import tan_rev


def probe(m: MultiInterval, d: DecoratedInterval) -> None:
    assert_type(sqr_rev(d), DecoratedInterval)
    assert_type(sqr_rev(m, d), DecoratedInterval)
    assert_type(sqr_rev(m), MultiInterval)
    assert_type(sqr_rev(1.0, m), MultiInterval)
    assert_type(abs_rev(d), DecoratedInterval)
    assert_type(abs_rev(m, d), DecoratedInterval)
    assert_type(abs_rev(m), MultiInterval)
    assert_type(abs_rev(1.0, m), MultiInterval)
    assert_type(cosh_rev(d), DecoratedInterval)
    assert_type(cosh_rev(m, d), DecoratedInterval)
    assert_type(cosh_rev(m), MultiInterval)
    assert_type(cosh_rev(1.0, m), MultiInterval)
    assert_type(sin_rev(d), DecoratedInterval)
    assert_type(sin_rev(m, d), DecoratedInterval)
    assert_type(sin_rev(m), MultiInterval)
    assert_type(sin_rev(1.0, m), MultiInterval)
    assert_type(cos_rev(d), DecoratedInterval)
    assert_type(cos_rev(m, d), DecoratedInterval)
    assert_type(cos_rev(m), MultiInterval)
    assert_type(cos_rev(1.0, m), MultiInterval)
    assert_type(tan_rev(d), DecoratedInterval)
    assert_type(tan_rev(m, d), DecoratedInterval)
    assert_type(tan_rev(m), MultiInterval)
    assert_type(tan_rev(1.0, m), MultiInterval)
    assert_type(pown_rev(d, 2), DecoratedInterval)
    assert_type(pown_rev(m, 2, d), DecoratedInterval)
    assert_type(pown_rev(m, 2), MultiInterval)
    assert_type(pown_rev(m, 2, m), MultiInterval)
    assert_type(mul_rev(d, m), DecoratedInterval)
    assert_type(mul_rev(m, d), DecoratedInterval)
    assert_type(mul_rev(m, m, d), DecoratedInterval)
    assert_type(mul_rev(m, m), MultiInterval)
    assert_type(mul_rev(1.0, 2.0, m), MultiInterval)
    assert_type(pow_rev1(d, m), DecoratedInterval)
    assert_type(pow_rev1(m, d), DecoratedInterval)
    assert_type(pow_rev1(m, m, d), DecoratedInterval)
    assert_type(pow_rev1(m, m), MultiInterval)
    assert_type(pow_rev1(1.0, 2.0, m), MultiInterval)
    assert_type(pow_rev2(d, m), DecoratedInterval)
    assert_type(pow_rev2(m, d), DecoratedInterval)
    assert_type(pow_rev2(m, m, d), DecoratedInterval)
    assert_type(pow_rev2(m, m), MultiInterval)
    assert_type(pow_rev2(1.0, 2.0, m), MultiInterval)
