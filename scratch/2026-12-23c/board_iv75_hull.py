# the hull over x wider than the branch limit against the hull of the union over chunks below it. argv[1]: patched copy or -
import sys, random, warnings, math, collections
from fractions import Fraction as F
if sys.argv[1] != '-': sys.path.insert(0, sys.argv[1])
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M
from multiinterval import reverse
rng = random.Random(11); N = int(sys.argv[2])
bad = collections.Counter(); ex = {}
def hull(s): return (s.cuts[0], s.cuts[-1]) if s else None
for name in ('sin_rev', 'cos_rev', 'tan_rev'):
    f = getattr(reverse, name)
    for kind in ('float', 'mixed', 'zero'):
        for i in range(N):
            lo = rng.uniform(-3, 3) if name == 'tan_rev' else rng.uniform(-1, 1)
            hi = lo + abs(rng.gauss(0, 0.3)) * rng.choice((0, 1, 1))
            if name != 'tan_rev': hi = min(hi, 1.0)
            if kind == 'mixed': lo = F(lo).limit_denominator(1000)
            if kind == 'zero': lo, hi = (0.0, max(hi, 0.0)) if rng.random() < .5 else (min(lo, 0.0), 0.0)
            if lo > hi: lo, hi = hi, lo
            c = M(lo, hi)
            a = rng.choice((0, 0.0, rng.uniform(-50, 50), F(rng.randint(-500, 500), 7), -math.pi, math.pi * rng.randint(-5, 5), math.pi / 2 * rng.randint(-9, 9)))
            w = 6400
            b = a + rng.choice((w, float(w), math.pi * (w // 3)))
            whole = f(c, M(a, b))
            n = 2
            pts = [a + (b - a) * F(j, n) for j in range(n + 1)]; pts[-1] = b
            parts = [f(c, M(p, q)) for p, q in zip(pts, pts[1:])]
            parts = [p for p in parts if p]
            if not parts: want = None
            else: want = (min(p.cuts[0] for p in parts), max(p.cuts[-1] for p in parts))
            got = hull(whole)
            if got != want:
                # classify
                if got is None or want is None: k = 'empty mismatch'
                else:
                    dl = float(got[0].value) - float(want[0].value); dh = float(got[1].value) - float(want[1].value)
                    k = 'value differs' if (dl or dh) else ('type or flag only')
                    if dl > 0 or dh < 0: k = 'hull SMALLER by value'
                    elif dl < 0 or dh > 0: k = 'hull larger by value'
                bad[(name, kind, k)] += 1; ex.setdefault((name, kind, k), (str(c), repr(a), repr(b), str(whole)[:70], str(want)[:160]))
print('N per cell', N)
for k in sorted(bad): print(k, bad[k], ex[k])
