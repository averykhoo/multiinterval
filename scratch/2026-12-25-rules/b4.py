import os, sys, random, warnings, math, time
os.environ['PROTO_B_AUTO'] = '0'
sys.path.insert(0, os.path.dirname(__file__))
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, reverse as r, kernel
import protoB
rnd = random.Random(1226)
def fl(): return rnd.choice([rnd.uniform(0.1, 10), round(rnd.uniform(0.1, 10), 1), float(rnd.randint(1, 20)), rnd.uniform(1e-3, 1e3)])
def rflag(): return rnd.random() < 0.5
N = 1500
res = {}
for name in ('mul_rev', 'sqr_rev'):
    t = [0, 0, 0, 0, 0]  # calls, calls losing a true double (current), doubles lost, proto loses, proto adds a non-solution
    for i in range(N):
        c1, c2 = sorted((fl(), fl()))
        if c1 == c2: continue
        lc, hc = rflag(), rflag()
        C = M(c1, c2, start_closed=lc, end_closed=hc)
        x1, x2 = sorted((fl(), fl()))
        X = None if rnd.random() < 0.5 or x1 == x2 else M(x1 / 3, x2 * 3, start_closed=rflag(), end_closed=rflag())
        b = fl()
        def solves(d):  # exactly, is the double d a solution inside x
            v = F(d) * F(b) if name == 'mul_rev' else F(d) ** 2
            ok = (v > F(c1) or (lc and v == F(c1))) and (v < F(c2) or (hc and v == F(c2)))
            return ok and (X is None or d in X)
        def call():
            a = (b, C) if name == 'mul_rev' else (C,)
            return getattr(r, name)(*a) if X is None else getattr(r, name)(*a, X)
        R = call(); protoB.install(); R2 = call(); protoB.uninstall()
        t[0] += 1
        # candidate doubles: every end of either result and its neighbours
        cand = set()
        for S in (R, R2):
            for lo, _, hi, _ in kernel.pieces(S.cuts):
                for v in (lo, hi):
                    if math.isfinite(v):
                        cand |= {float(v), math.nextafter(float(v), math.inf), math.nextafter(float(v), -math.inf)}
        lost = [d for d in cand if solves(d) and d not in R]
        t[1] += bool(lost); t[2] += len(lost)
        t[3] += sum(1 for d in cand if solves(d) and d not in R2)
        t[4] += sum(1 for d in cand if d in R2 and d not in R and not solves(d))
    res[name] = t
print('reverse, all-float c with random flags, x absent or float: calls, calls losing a true double, doubles lost, lost with prototype, doubles the prototype adds that are no solution')
for k, t in res.items(): print(k, t)
