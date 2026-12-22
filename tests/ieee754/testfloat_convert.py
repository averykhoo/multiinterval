"""
choose tests/ieee754/testfloat_<op>.tsv from testfloat_gen output (README.md has the commands). args: gendir outdir

gendir holds <op>.<mode>.txt for mode rmin, rmax, rnear_even: the same operands in the same order under each
mode. rows with a NaN operand or result are dropped. a row's category is the first quota that took it: the
quotas are filled in the order below from a seeded shuffle of the rows each one matches, then `random` fills
the file to its size. exception flags are dropped. standard library only, deterministic.
"""
import math
import random
import struct
import sys
from fractions import Fraction

SEED = 67
MODES = ('rmin', 'rmax', 'rnear_even')
ARITY = {'add': 2, 'sub': 2, 'mul': 2, 'div': 2, 'sqrt': 1, 'mulAdd': 3}
SIZE = {'add': 300, 'sub': 300, 'mul': 300, 'div': 300, 'sqrt': 200, 'mulAdd': 500}
# category -> quota (`double_rounding` is fma's own, and larger)
QUOTAS = {'double_rounding': 120, 'tie': 30, 'cancellation': 30, 'exact_zero': 20, 'overflow': 30,
          'underflow': 30, 'subnormal_operand': 20, 'infinite': 25, 'zero_operand': 25,
          'divide_by_zero': 15, 'exact': 25}


def as_float(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def rows(gendir, op):
    """(hex words of operands, rd, ru, rne) for every NaN-free generated case"""
    n = ARITY[op]
    files = [open(f'{gendir}/{op}.{m}.txt', encoding='ascii') for m in MODES]
    for lines in zip(*files, strict=True):
        parts = [line.split() for line in lines]
        assert all(len(p) == n + 2 and p[:n] == parts[0][:n] for p in parts), lines
        words = (*parts[0][:n], *(p[n] for p in parts))
        if not any(math.isnan(as_float(w)) for w in words):
            yield words
    for f in files:
        f.close()


def categories(op, words):
    """the quota names a row matches"""
    n = ARITY[op]
    xs = [as_float(w) for w in words[:n]]
    rd, ru, rne = (as_float(w) for w in words[n:])
    finite = all(map(math.isfinite, xs))
    cats = set()
    if op == 'mulAdd' and xs[0] * xs[1] + xs[2] != rne:  # two roundings (a NaN from inf - inf included)
        cats.add('double_rounding')
    if any(0 < abs(x) < 2.0 ** -1022 for x in xs):
        cats.add('subnormal_operand')
    if 0 in xs:
        cats.add('zero_operand')
    if op == 'div' and xs[1] == 0:
        cats.add('divide_by_zero')
        return cats
    if not finite or (rd == ru and math.isinf(rd)):
        cats.add('infinite')
        return cats
    if math.isinf(rd) or math.isinf(ru):
        cats.add('overflow')
    if rd == ru:
        cats.add('exact')
    if op == 'sqrt':
        if 0 < xs[0] < 2.0 ** -1022:
            cats.add('underflow')  # a root is never subnormal: the subnormal radicands
        return cats
    a = Fraction(xs[0])
    b = Fraction(xs[1])
    if op == 'div':
        exact, terms = a / b, []
    elif op == 'mul':
        exact, terms = a * b, []
    elif op == 'mulAdd':
        terms = [a * b, Fraction(xs[2])]
        exact = terms[0] + terms[1]
    else:
        terms = [a, b if op == 'add' else -b]
        exact = terms[0] + terms[1]
    if exact == 0 and 0 not in xs:
        cats.add('exact_zero')
    if exact and abs(exact) < Fraction(2) ** -1022:
        cats.add('underflow')
    if terms and exact and abs(exact) * 2 ** 20 < max(map(abs, terms)):
        cats.add('cancellation')
    if rd != ru and math.isfinite(rd) and math.isfinite(ru) and 2 * exact == Fraction(rd) + Fraction(ru):
        cats.add('tie')
    return cats


def main(gendir, outdir):
    for op, n in ARITY.items():
        table = list(dict.fromkeys(rows(gendir, op)))  # distinct cases, in generator order
        matched = {name: [] for name in QUOTAS}
        for i, words in enumerate(table):
            for name in categories(op, words):
                matched[name].append(i)
        rng = random.Random(f'{SEED}-{op}')
        chosen = {}
        for name, quota in QUOTAS.items():
            free = [i for i in matched[name] if i not in chosen]
            chosen.update((i, name) for i in rng.sample(free, min(quota, len(free))))
        free = [i for i in range(len(table)) if i not in chosen]
        chosen.update((i, 'random') for i in rng.sample(free, SIZE[op] - len(chosen)))
        operands = ' '.join('abc'[:n])
        with open(f'{outdir}/testfloat_{op}.tsv', 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'# category {operands} rd ru rne (binary64 hex); f64_{op} of Berkeley testfloat_gen 3e\n')
            for i in sorted(chosen):
                f.write('\t'.join((chosen[i], *(w.lower() for w in table[i]))) + '\n')
        counts = {name: sum(1 for c in chosen.values() if c == name) for name in (*QUOTAS, 'random')}
        print(op, len(table), 'distinct NaN-free;', len(chosen), 'kept', {k: v for k, v in counts.items() if v},
              'available', {k: len(v) for k, v in matched.items() if v})


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
