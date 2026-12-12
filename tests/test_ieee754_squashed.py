"""
IEEE 754 vectors squashed into multi-piece operands (IV-67, D-135)

the owner's idea (D-135): rows `x op y` and `x op z` (or `z op y`) of `tests/ieee754/*.tsv` are one
multiinterval test `x op {y, z}`. per file (add, sub, mul, div), per rounding mode and per side (rows
sharing x, then rows sharing y), the distinct other operands of a group of two or more become one operand
of several point pieces, the operation runs once, and the answer must equal the union of the single-row
answers exactly (every piece: ends, open/closed flags, float type) and hold every row's vector value `r`
inside a piece (the vector's end of the outward bracket, or the point for mode `n`). a set has no signed
zero, so operands are grouped, and compared, by value; a divisor of zero contributes nothing and warns
(`IndeterminateResultWarning`), asserted for the group, never skipped. pieces that touch or overlap after
rounding merge in both sides alike. the group and row counts per file, mode and side are asserted, so a
data change is noticed.
"""
import warnings
from collections import defaultdict

import pytest

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval.errors import IndeterminateResultWarning

from test_ieee754_vectors import _BINARY
from test_ieee754_vectors import load

M, O = MultiInterval, OutwardMultiInterval
OPS = ('addd', 'subd', 'muld', 'divd')
# (groups, rows squashed, groups with a zero divisor) per (op, mode, side); side 'x' = rows sharing the first
# operand, 'y' the second. a row counts once per side it is in a group; sabotaged data must change these
COUNTS = {
    ('addd', 'n', 'x'): (57, 253, 0),
    ('addd', 'n', 'y'): (52, 228, 0),
    ('addd', 'z', 'x'): (56, 249, 0),
    ('addd', 'z', 'y'): (51, 226, 0),
    ('addd', 'p', 'x'): (56, 249, 0),
    ('addd', 'p', 'y'): (51, 226, 0),
    ('addd', 'm', 'x'): (57, 250, 0),
    ('addd', 'm', 'y'): (50, 223, 0),
    ('subd', 'n', 'x'): (54, 223, 0),
    ('subd', 'n', 'y'): (50, 202, 0),
    ('subd', 'z', 'x'): (54, 221, 0),
    ('subd', 'z', 'y'): (50, 203, 0),
    ('subd', 'p', 'x'): (54, 221, 0),
    ('subd', 'p', 'y'): (50, 203, 0),
    ('subd', 'm', 'x'): (54, 220, 0),
    ('subd', 'm', 'y'): (50, 202, 0),
    ('muld', 'n', 'x'): (54, 239, 0),
    ('muld', 'n', 'y'): (55, 240, 0),
    ('muld', 'z', 'x'): (50, 229, 0),
    ('muld', 'z', 'y'): (52, 221, 0),
    ('muld', 'p', 'x'): (49, 230, 0),
    ('muld', 'p', 'y'): (53, 226, 0),
    ('muld', 'm', 'x'): (53, 234, 0),
    ('muld', 'm', 'y'): (54, 229, 0),
    ('divd', 'n', 'x'): (57, 281, 31),
    ('divd', 'n', 'y'): (58, 292, 1),
    ('divd', 'z', 'x'): (57, 282, 31),
    ('divd', 'z', 'y'): (58, 291, 1),
    ('divd', 'p', 'x'): (57, 281, 31),
    ('divd', 'p', 'y'): (58, 292, 1),
    ('divd', 'm', 'x'): (57, 281, 31),
    ('divd', 'm', 'y'): (58, 290, 1),
}


def _groups(rows, mode, side):
    """{shared operand: {other operand: [vector results]}} for the rows of one mode, groups of >= 2 others"""
    by = defaultdict(lambda: defaultdict(list))
    for rm, _flags, x, y, r in rows:
        if rm == mode:
            shared, other = (x, y) if side == 'x' else (y, x)
            by[shared][other].append(r)
    return {s: o for s, o in by.items() if len(o) >= 2}


def _single(op, cls, shared, other, side):
    a, b = (shared, other) if side == 'x' else (other, shared)
    return _BINARY[op](cls(a), cls(b))


def _pieces(mi):
    """exact structure: ends, flags and float types of every piece"""
    return [(p.inf, p.sup, p.inf_closed, p.sup_closed, type(p.inf), type(p.sup)) for p in mi.pieces]


def _squash(op, cls, mode, side, shared, others):
    """(squashed, union of single results) for one group; the divide-by-zero warnings are asserted"""
    zero_div = op == 'divd' and ((side == 'x' and any(o == 0 for o in others)) or (side == 'y' and shared == 0))
    union = cls()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        for o in others:
            union = union | _single(op, cls, shared, o, side)
    singles_warned = any(issubclass(i.category, IndeterminateResultWarning) for i in w)
    operand = cls()
    for o in others:
        operand = operand | cls(o)
    assert len(list(operand.pieces)) == len({float(o) for o in others})  # one point piece per distinct value
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        squashed = (_BINARY[op](cls(shared), operand) if side == 'x' else _BINARY[op](operand, cls(shared)))
    squashed_warned = any(issubclass(i.category, IndeterminateResultWarning) for i in w)
    assert singles_warned == squashed_warned == zero_div, (op, mode, side, shared, others)
    return squashed, union, zero_div


def _holds(mi, r):
    return any(p.inf <= r <= p.sup for p in mi.pieces)


@pytest.mark.parametrize('side', 'xy')
@pytest.mark.parametrize('mode', 'nzpm')
@pytest.mark.parametrize('op', OPS)
def test_squashed_vectors(op, mode, side):
    rows = load(op)
    groups = _groups(rows, mode, side)
    cls = M if mode == 'n' else O
    n_rows = zero_groups = 0
    for shared, by_other in groups.items():
        others = list(by_other)
        squashed, union, zero_div = _squash(op, cls, mode, side, shared, others)
        zero_groups += zero_div
        n_rows += sum(len(rs) for rs in by_other.values())
        assert squashed == union, (shared, others, squashed, union)
        assert _pieces(squashed) == _pieces(union), (shared, others)
        for o, rs in by_other.items():
            a, b = (shared, o) if side == 'x' else (o, shared)
            if op == 'divd' and b == 0:  # no value at a zero divisor: nothing of the vector's infinity to hold
                continue
            for r in rs:
                assert _holds(squashed, r), (a, b, r, squashed)
    assert (len(groups), n_rows, zero_groups) == COUNTS[op, mode, side]

