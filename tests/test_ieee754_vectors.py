"""
IEEE 754 binary64 vectors as degenerate intervals (IV-67, D-133)

`tests/ieee754/*.tsv` are the `eq` rows of UCBTest's addd, subd, muld, divd and sqrtd (README.md there):
a correctly rounded claim `op(a, b) = r` in one of four rounding modes. each operand is a point, a
degenerate interval, and the outward class must bracket the exact result by the two neighbouring doubles
(or give it exactly), so:

* mode `m` (down): the result's lower end is `r`; mode `p` (up): its upper end is `r`
* mode `z` (toward zero): the end nearer zero is `r`
* mode `n` (nearest): `MultiInterval`, whose float results round to nearest, is the point `r`
* the ieee1788 layer (`Interval`, finite operands only) gives the closed hull `[m-result, p-result]`

what is not checked, counted and asserted below so that none is a silent skip: the sign of a zero (a
set has no signed zero: `inf` of the 1788 layer is the one place that reads `-0.0`), and a division of a
nonzero number by a zero, which an interval class leaves out of the result (no real quotient) where 754
answers an infinity. the NaN rows (754 `uo`) are not vendored: the README counts them.
"""
import math
import struct
from pathlib import Path

import pytest

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.ieee1788 import Interval
from multiinterval.ieee1788 import inf as inf1788
from multiinterval.ieee1788 import sup as sup1788

M, O = MultiInterval, OutwardMultiInterval
DATA = Path(__file__).parent / 'ieee754'
OPS = ('addd', 'subd', 'muld', 'divd', 'sqrtd')
ROWS_PER_FILE = {'addd': 1179, 'subd': 1061, 'muld': 1088, 'divd': 1282, 'sqrtd': 230}
# rows whose result is a zero, one per sign of zero, checked by value only (-0.0 == 0.0)
ZERO_RESULT_ROWS = {'addd': 80, 'subd': 84, 'muld': 221, 'divd': 308, 'sqrtd': 8}
# rows dividing by a zero: 754 gives an infinity, the interval class has no value there
DIVIDE_BY_ZERO_ROWS = {'divd': 157}  # a nonzero (finite 141, infinite 16) over a zero of either sign
_BINARY = {'addd': lambda a, b: a + b, 'subd': lambda a, b: a - b, 'muld': lambda a, b: a * b,
           'divd': lambda a, b: a / b}


def _f(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def load(op):
    rows = []
    for line in (DATA / f'{op}.tsv').read_text(encoding='utf-8').splitlines():
        if line.startswith('#') or not line:
            continue
        rm, flags, *words = line.split('\t')
        rows.append((rm, flags, *map(_f, words)))
    return rows


def _result(op, cls, xs):
    if op == 'sqrtd':
        return cls(xs[0]).sqrt()
    return _BINARY[op](cls(xs[0]), cls(xs[1]))


def _near_zero_end(lo, hi):
    if lo >= 0:
        return lo
    assert hi <= 0, (lo, hi)  # a result straddling zero is no rounding of one value
    return hi


def check(op, rm, xs, r):
    """what the library's answer says about the row; '' when it agrees"""
    if op == 'divd' and xs[1] == 0:
        with pytest.warns(IndeterminateResultWarning):  # no value at any point: warned, and empty
            out, near = _result(op, O, xs), _result(op, M, xs)
        return 'divide-by-zero' if not out and not near else 'divide-by-zero gave a value'
    out = _result(op, O, xs)
    if not out:
        return 'outward result empty'
    lo, hi = out.inf, out.sup
    if rm == 'n':
        near = _result(op, M, xs)
        if not near or near.inf != near.sup:
            return f'nearest is not a point: {near!r}'
        got = near.inf
    else:
        got = {'m': lo, 'p': hi, 'z': _near_zero_end(lo, hi)}[rm]
    if got != r or (isinstance(got, float) and math.isnan(got)):
        return f'{rm}: got {got!r}, vector {r!r} (outward [{lo!r}, {hi!r}])'
    if rm in 'mp' and all(math.isfinite(x) for x in xs):
        # the ieee1788 layer: a closed hull of the same two ends
        if op == 'sqrtd':
            from multiinterval.ieee1788 import sqrt
            h = sqrt(Interval(xs[0]))
        else:
            h = _BINARY[op](Interval(xs[0]), Interval(xs[1]))
        end = inf1788(h) if rm == 'm' else sup1788(h)
        if end != r:
            return f'1788 layer {rm}: got {end!r}, vector {r!r}'
    return ''


@pytest.mark.parametrize('op', OPS)
def test_ucbtest_vectors(op):
    rows = load(op)
    assert len(rows) == ROWS_PER_FILE[op]
    zero = sum(1 for row in rows if row[-1] == 0)
    assert zero == ZERO_RESULT_ROWS[op]
    skipped, failures = 0, []
    for rm, flags, *xs, r in rows:
        assert not any(math.isnan(v) for v in (*xs, r))  # `eq` rows have no NaN: the `uo` rows are not vendored
        msg = check(op, rm, xs, r)
        if msg == 'divide-by-zero':  # the library's answer is the empty set, asserted in `check`
            skipped += 1
        elif msg:
            failures.append((rm, flags, xs, r, msg))
    assert skipped == DIVIDE_BY_ZERO_ROWS.get(op, 0)
    assert not failures, f'{len(failures)} of {len(rows)} rows disagree, first: {failures[:5]}'
