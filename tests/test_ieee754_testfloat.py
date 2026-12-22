"""
Berkeley TestFloat 3e binary64 vectors as degenerate intervals (IV-67, D-133)

`tests/ieee754/testfloat_*.tsv` are a sample of `testfloat_gen` output (README.md there): for f64 add, sub,
mul, div, sqrt and mulAdd, the operands and SoftFloat's result rounded down (`rd`), up (`ru`) and to nearest
even (`rne`). each operand is a point, so:

* `OutwardMultiInterval`: one piece, whose ends are `rd` and `ru`, holding the exact result (computed with
  `Fraction`). `rd == ru` is an exact result, a closed point; else both ends are open
* `MultiInterval`, whose float results round to nearest, is the point `rne`
* mulAdd is `a.fma(b, c)`, one rounding: the `double_rounding` rows are those where `a * b + c` in float
  arithmetic differs from `rne`
* the ieee1788 layer (finite operands; it has no fma) gives the closed hull `[rd, ru]`

a set has no signed zero, so zeros are compared by value. a nonzero number over a zero is left out of the
result (no real quotient) where 754 answers an infinity: asserted empty and warned, as in
`test_ieee754_vectors.py`. NaN rows are not vendored; `check` asserts the empty set on them, for the full
run: `python tests/test_ieee754_testfloat.py <gendir>` puts every generated case through `check`.
"""
import math
import struct
import sys
import warnings
from collections import Counter
from fractions import Fraction
from itertools import islice
from pathlib import Path

import pytest

from multiinterval import MultiInterval
from multiinterval import OutwardMultiInterval
from multiinterval.errors import DomainClippedWarning
from multiinterval.errors import IndeterminateResultWarning
from multiinterval.ieee1788 import Interval
from multiinterval.ieee1788 import inf as inf1788
from multiinterval.ieee1788 import sqrt as sqrt1788
from multiinterval.ieee1788 import sup as sup1788

M, O = MultiInterval, OutwardMultiInterval
DATA = Path(__file__).parent / 'ieee754'
ARITY = {'add': 2, 'sub': 2, 'mul': 2, 'div': 2, 'sqrt': 1, 'mulAdd': 3}
_OPERATION = {'add': lambda a, b: a + b, 'sub': lambda a, b: a - b, 'mul': lambda a, b: a * b,
              'div': lambda a, b: a / b, 'sqrt': lambda a: a.sqrt(), 'mulAdd': lambda a, b, c: a.fma(b, c)}
# rows per category (the quotas of ieee754/testfloat_convert.py, or all a file has, plus `random`)
_COMMON = {'tie': 30, 'overflow': 30, 'underflow': 30, 'subnormal_operand': 20, 'infinite': 25,
           'zero_operand': 25, 'exact': 25}
_SUM = {**_COMMON, 'cancellation': 30, 'exact_zero': 20, 'random': 65}
CATEGORIES = {
    'add': _SUM,
    'sub': _SUM,
    'mul': {**_COMMON, 'random': 115},
    'div': {**_COMMON, 'divide_by_zero': 15, 'random': 100},
    'sqrt': {'underflow': 30, 'subnormal_operand': 20, 'infinite': 1, 'zero_operand': 2, 'exact': 25,
             'random': 122},
    'mulAdd': {**_SUM, 'double_rounding': 120, 'random': 145},
}


def _f(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def load(op):
    rows = []
    for line in (DATA / f'testfloat_{op}.tsv').read_text(encoding='utf-8').splitlines():
        if line.startswith('#') or not line:
            continue
        category, *words = line.split('\t')
        rows.append((category, *map(_f, words)))
    return rows


def _exact_is_inside(op, xs, lo, hi):
    """the exact result of finite operands lies in [lo, hi] (the ends may be infinite)"""
    if op == 'sqrt':
        a = Fraction(xs[0])
        return 0 <= lo and Fraction(lo) ** 2 <= a and (hi == math.inf or a <= Fraction(hi) ** 2)
    a, b = Fraction(xs[0]), Fraction(xs[1])
    if op == 'add':
        exact = a + b
    elif op == 'sub':
        exact = a - b
    elif op == 'mul':
        exact = a * b
    elif op == 'div':
        exact = a / b
    else:
        exact = a * b + Fraction(xs[2])
    return lo <= exact <= hi


def _apply(op, cls, xs):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = _OPERATION[op](*map(cls, xs))
    return result, [w.category for w in caught]


def check(op, xs, rd, ru, rne):
    """(kind, message): kind 'value', 'divide-by-zero' or 'invalid'; the message is '' when the library agrees"""
    invalid = any(map(math.isnan, (rd, ru, rne)))
    divide_by_zero = op == 'div' and xs[1] == 0 and not invalid
    out, out_warned = _apply(op, O, xs)
    near, near_warned = _apply(op, M, xs)
    if invalid or divide_by_zero:
        kind = 'invalid' if invalid else 'divide-by-zero'
        wanted = [DomainClippedWarning if op == 'sqrt' else IndeterminateResultWarning]
        if out or near or out_warned != wanted or near_warned != wanted:
            return kind, f'not the warned empty set: {out!r} {out_warned}, {near!r} {near_warned}'
        return kind, ''
    if out_warned or near_warned:
        return 'value', f'warned: {out_warned} {near_warned}'
    pieces = list(out.pieces)
    if len(pieces) != 1:
        return 'value', f'outward result is not one piece: {out!r}'
    lo, hi = pieces[0].inf, pieces[0].sup
    if lo != rd or hi != ru:
        return 'value', f'outward [{lo!r}, {hi!r}], vector [{rd!r}, {ru!r}]'
    closed = rd == ru
    if (pieces[0].inf_closed, pieces[0].sup_closed) != (closed, closed):
        return 'value', f'ends of {out!r} for rd {rd!r}, ru {ru!r}'
    if all(map(math.isfinite, xs)) and not _exact_is_inside(op, xs, lo, hi):
        return 'value', f'the exact result is outside {out!r}'
    if not near or near.inf != near.sup or near.inf != rne:
        return 'value', f'nearest {near!r}, vector {rne!r}'
    if op != 'mulAdd' and all(map(math.isfinite, xs)):
        h = sqrt1788(Interval(xs[0])) if op == 'sqrt' else _OPERATION[op](*map(Interval, xs))
        if inf1788(h) != rd or sup1788(h) != ru:
            return 'value', f'1788 layer [{inf1788(h)!r}, {sup1788(h)!r}], vector [{rd!r}, {ru!r}]'
    return 'value', ''


@pytest.mark.parametrize('op', ARITY)
def test_testfloat_vectors(op):
    rows = load(op)
    assert Counter(row[0] for row in rows) == CATEGORIES[op]
    n = ARITY[op]
    failures = []
    for category, *values in rows:
        xs, (rd, ru, rne) = values[:n], values[n:]
        assert not any(map(math.isnan, values))  # NaN rows are not vendored
        if category == 'double_rounding':
            assert xs[0] * xs[1] + xs[2] != rne, (xs, rne)  # the row can tell an fma from a multiply and add
        kind, message = check(op, xs, rd, ru, rne)
        assert (kind == 'divide-by-zero') == (op == 'div' and xs[1] == 0), (xs, kind)
        if message:
            failures.append((category, [x.hex() for x in xs], message))
    assert not failures, f'{len(failures)} of {len(rows)} rows disagree, first: {failures[:5]}'


PARTS = 4  # jobs per op in the full run, so that mulAdd's rows are shared by both processes


def _full_run(job):
    """every `PARTS`th generated case of one op (the three modes paired), from `part`, through `check`"""
    gendir, op, part = job
    n = ARITY[op]
    counts, failures = Counter(), []
    files = [open(f'{gendir}/{op}.{m}.txt', encoding='ascii') for m in ('rmin', 'rmax', 'rnear_even')]
    for lines in islice(zip(*files, strict=True), part, None, PARTS):
        parts = [line.split() for line in lines]
        assert parts[0][:n] == parts[1][:n] == parts[2][:n], lines
        xs = [_f(w) for w in parts[0][:n]]
        counts['rows'] += 1
        if any(map(math.isnan, xs)):
            counts['nan-operand'] += 1
            continue
        rd, ru, rne = (_f(p[n]) for p in parts)
        kind, message = check(op, xs, rd, ru, rne)
        counts[kind] += 1
        if op == 'mulAdd' and kind == 'value' and xs[0] * xs[1] + xs[2] != rne:
            counts['double-rounding-differs'] += 1
        if message:
            counts['disagree'] += 1
            if len(failures) < 10:
                failures.append((parts[0][:n], [p[n] for p in parts], message))
    return op, counts, failures


if __name__ == '__main__':
    from multiprocessing import Pool
    totals, first = {op: Counter() for op in ARITY}, []
    with Pool(2) as pool:
        jobs = [(sys.argv[1], op, part) for op in ARITY for part in range(PARTS)]
        for name, counts, failures in pool.imap_unordered(_full_run, jobs):
            totals[name] += counts
            first += [(name, *failure) for failure in failures]
    for name, counts in totals.items():
        print(name, dict(counts))
    for failure in first[:10]:
        print(failure)
