import sys, random, warnings, time, math
from fractions import Fraction as F
warnings.simplefilter('ignore')
import multiinterval
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, reverse as r
seed, n = int(sys.argv[1]), int(sys.argv[2])
rnd = random.Random(seed)
out = []
t0 = time.time()
def end(mag):
    v = rnd.uniform(1, 9.99) * 10.0 ** mag
    k = rnd.random()
    if k < 0.15: return 2.0 ** rnd.randint(61, 1000)
    if k < 0.3: return int(v) if rnd.random() < 0.5 else F(int(v)) + F(1, 3)
    if k < 0.36: return math.inf
    if k < 0.4: return math.pi * 2.0 ** rnd.randint(60, 900)
    return v
for i in range(n):
    name = rnd.choice(['sin_rev', 'cos_rev', 'tan_rev'])
    mag = rnd.choice([18, 19, 20, 25, 30, 50, 80, 100, 150, 200, 250, 300, 305])
    a, b = rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2)
    if rnd.random() < 0.2: a = b
    a, b = min(a, b), max(a, b)
    kind = rnd.random()
    if kind < 0.25 and a != b: a = F(a).limit_denominator(1000)
    elif kind < 0.35 and a < 1: b = 1 if rnd.random() < 0.5 else 1.0
    cls = O if rnd.random() < 0.15 else M
    C = cls(a, b) if a == b else cls(a, b, start_closed=rnd.random() < 0.5, end_closed=rnd.random() < 0.5)
    hi = end(mag); lo = rnd.choice([0, -1.5, 3.25, -end(mag), -end(rnd.choice([18, 60, 300])), end(mag - 1) if not isinstance(hi, float) or math.isfinite(hi) else 1e17])
    if isinstance(lo, float) and math.isnan(lo): lo = 0
    if not lo < hi: lo, hi = (hi, lo) if hi < lo else (0, hi)
    X = cls(lo, hi, start_closed=rnd.random() < 0.5 and lo != -math.inf, end_closed=rnd.random() < 0.5 and hi != math.inf)
    t = time.time()
    try:
        R = repr(getattr(r, name)(C, X))
    except Exception as e:
        R = 'EXC ' + repr(e)
    out.append(f'{i} {name} {C!r} {X!r} -> {R}')
    sys.stderr.write(f'{time.time() - t:.4f}\n')
print('\n'.join(out))
sys.stderr.write(f'TOTAL {time.time() - t0:.1f} {multiinterval.__file__}\n')
