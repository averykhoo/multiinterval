# results of the far hull, printed for a diff between the tracked code and a patched copy; argv[1] path or -, argv[2] N
import sys, random, warnings, math, time
from fractions import Fraction as F
if sys.argv[1] != '-': sys.path.insert(0, sys.argv[1])
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval import reverse
rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 5); N = int(sys.argv[2]); T = 0.0
def far():
    e = rng.choice((17, 20, 30, 50, 100, 200, 300, 308))
    v = rng.uniform(1, 9.9) * 10.0 ** e if e < 308 else rng.choice((1.7976931348623157e308, 1e308))
    return rng.choice((v, -v, int(v), -int(v), int(v) + 1, F(int(v)) + F(1, 3)))
for i in range(N):
    name = rng.choice(('sin_rev', 'cos_rev', 'tan_rev')); f = getattr(reverse, name)
    lo = rng.uniform(-1, 1); hi = min(1.0, lo + abs(rng.gauss(0, .3)) * rng.choice((0, 1)))
    kind = rng.choice('ffffmz')
    if kind == 'm': lo = F(lo).limit_denominator(100)
    if kind == 'z': lo, hi = 0.0, max(0.0, hi)
    cls = rng.choice((M, M, M, O))
    c = cls.parse('%s%s, %s%s' % (rng.choice('[('), lo, hi, rng.choice('])'))) if lo < hi else cls(lo)
    a, b = far(), rng.choice((far(), 0, rng.uniform(-100, 100), math.inf, -math.inf))
    if a > b: a, b = b, a
    if a == b: continue
    try: x = cls.parse('%s%s, %s%s' % (rng.choice('[('), a, b, rng.choice('])')))
    except Exception as e: print(i, 'parse', a, b); continue
    t = time.perf_counter()
    try: r = str(f(c, x))
    except Exception as e: r = repr(e)[:80]
    T += time.perf_counter() - t
    print(i, name, cls.__name__[0], c, x if len(str(x)) < 80 else str(x)[:80], '->', r)
print('time %.1f' % T, file=sys.stderr)
