import os, sys, random, warnings, math, time
os.environ['PROTO_B_AUTO'] = '0'
sys.path.insert(0, os.path.dirname(__file__))
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, reverse as r, kernel
import protoB
try:
    import mpmath; mpmath.mp.prec = 400
except ImportError: mpmath = None
print('mpmath', bool(mpmath))
rnd = random.Random(1225)
def fl(): return rnd.choice([rnd.uniform(0.1, 10), round(rnd.uniform(0.1, 10), 1), float(rnd.randint(1, 20)), rnd.uniform(1e-3, 1e3)])
def iv(open_p=1.0):
    a, b = sorted((fl(), fl()))
    while a == b: a, b = sorted((fl(), fl()))
    return a, b
OPS = {'+': (lambda x, y: x + y, lambda a, b: (a[0] + b[0], a[1] + b[1])),
       '*': (lambda x, y: x * y, lambda a, b: (a[0] * b[0], a[1] * b[1])),
       '/': (lambda x, y: x / y, lambda a, b: (a[0] / b[1], a[1] / b[0]))}
N = 4000
tot = {k: [0, 0, 0, 0, 0, 0] for k in OPS}  # calls, calls dropping a true double, open ends, inexact ends, ends dropping, proto mismatch
t0 = time.time()
for i in range(N):
    for k, (f, ex) in OPS.items():
        a, b = iv(), iv()
        A, B = M(a[0], a[1], start_closed=False, end_closed=False), M(b[0], b[1], start_closed=False, end_closed=False)
        R = f(A, B)
        elo, ehi = ex(tuple(map(F, a)), tuple(map(F, b)))
        (lo, lc, hi, hc), = kernel.pieces(R.cuts)
        assert lo == float(elo) and hi == float(ehi), (a, b, R)
        drop_lo = (not lc) and F(lo) > elo      # the double lo is strictly inside the exact open set
        drop_hi = (not hc) and F(hi) < ehi
        t = tot[k]; t[0] += 1; t[1] += drop_lo or drop_hi; t[2] += (not lc) + (not hc)
        t[3] += (F(lo) != elo) + (F(hi) != ehi); t[4] += drop_lo + drop_hi
        protoB.install(); R2 = f(A, B); protoB.uninstall()
        (lo2, lc2, hi2, hc2), = kernel.pieces(R2.cuts)
        want = (lo, lc or drop_lo, hi, hc or drop_hi)
        if lo == hi: want = (lo, True, hi, True)
        t[5] += (lo2, lc2, hi2, hc2) != want
        # no double added that is outside the exact set: closed ends of R2 that R had open must be strictly inside
        if lc2 and not lc and lo != hi: assert F(lo) > elo
        if hc2 and not hc and lo != hi: assert F(hi) < ehi
print('forward, both operands open float intervals, columns: calls, calls dropping a true double, open ends, inexact ends, ends dropping, prototype != independent rule')
for k, t in tot.items(): print(k, t)
print('time', round(time.time() - t0, 1))
