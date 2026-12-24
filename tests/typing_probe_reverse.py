"""
type-only probe (IV-37, IV-97): `mypy` and `pyrefly` read this file, nothing runs it. each public reverse function's
`@overload` stubs say a DecoratedInterval in any operand position gives a DecoratedInterval, and anything else a
MultiInterval; `assert_type` fails the lint if a stub says otherwise. so too for the classes:
what is computed from an OutwardMultiInterval is one, and a DecoratedInterval has the functions attached to it
"""
from typing import Iterator
from typing import Tuple
from typing import assert_type

from multiinterval import DecoratedInterval
from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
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
from multiinterval.ieee1788 import Interval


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


def probe_outward(o: OutwardMultiInterval, m: MultiInterval) -> None:
    assert_type(OutwardMultiInterval.parse('[1/3, 1]').rounded(), OutwardMultiInterval)
    assert_type(OutwardMultiInterval.from_pieces([(1, 2)]), OutwardMultiInterval)
    assert_type(OutwardMultiInterval.from_cuts(o.cuts), OutwardMultiInterval)
    assert_type(o + 1, OutwardMultiInterval)
    assert_type(1 - o, OutwardMultiInterval)
    assert_type(o * m, OutwardMultiInterval)
    assert_type(m * o, OutwardMultiInterval)
    assert_type(m | o, OutwardMultiInterval)
    assert_type(o ** 2, OutwardMultiInterval)
    assert_type(-o, OutwardMultiInterval)
    assert_type(~o, OutwardMultiInterval)
    assert_type(abs(o), OutwardMultiInterval)
    assert_type(o[0:1], OutwardMultiInterval)
    assert_type(divmod(o, 2), Tuple[OutwardMultiInterval, OutwardMultiInterval])
    assert_type(o.sqrt(), OutwardMultiInterval)
    assert_type(o.hypot(m), OutwardMultiInterval)
    assert_type(o.union(m), OutwardMultiInterval)
    assert_type(o.expand(1), OutwardMultiInterval)
    assert_type(o.hull, OutwardMultiInterval)
    assert_type(o.pieces, Tuple[OutwardMultiInterval, ...])
    assert_type(iter(o), Iterator[OutwardMultiInterval])
    assert_type(m + 1, MultiInterval)
    assert_type(m.sqrt(), MultiInterval)


def probe_decorated(d: DecoratedInterval) -> None:
    assert_type(d.sqrt(), DecoratedInterval)
    assert_type(d.sin(), DecoratedInterval)
    assert_type(d.acoth(), DecoratedInterval)
    assert_type(d.tan(), DecoratedInterval)
    assert_type(d.csc(), DecoratedInterval)


def probe_1788() -> None:
    assert_type(Interval(1, 2, 'com'), Interval)
