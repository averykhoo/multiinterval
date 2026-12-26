import math, random, sys, time, warnings, operator
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, sin_rev, cos_rev
rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
pi = math.pi
def logu(lo, hi):
    return rng.choice((-1, 1)) * 10 ** rng.uniform(lo, hi)
def g_ord(): return logu(-3, 3)
def g_dec(): return round(rng.uniform(-100, 100), rng.choice((0, 1, 2)))
def g_pi(): return rng.randint(-12, 12) * pi / rng.choice((1, 2, 3, 4, 6)) if rng.random() < .7 else round(rng.uniform(-10, 10), 1)
def g_ext(): return logu(-300, 300) if rng.random() < .7 else rng.choice((0.0, 5e-324, 1e-20, -1e-20, 2.0**53, 1e16, -1e16))
def iv(g, narrow=False):
    a = g()
    if narrow:
        b = a
        for _ in range(rng.randint(0, 3)): b = math.nextafter(b, math.inf)
    else:
        b = g()
    a, b = min(a, b), max(a, b)
    sc, ec = rng.random() < .5, rng.random() < .5
    if a == b: sc = ec = True
    return a, b, sc, ec
def mk(C, t): return C(t[0], t[1], start_closed=t[2], end_closed=t[3])
def ends(t): return [e for e, c in ((t[0], t[2]), (t[1], t[3])) if c and math.isfinite(e)]
UN = ['cos', 'sin', 'tan', 'cosh', 'exp', 'atan', 'sinh', 'sec']
BIN = {'%': operator.mod, '+': operator.add, '-': operator.sub, '*': operator.mul, '/': operator.truediv, '//': operator.floordiv}
def run(name, g, narrow=False):
    cnt, bad, ex = {}, {}, {}
    t0 = time.time()
    for i in range(N):
        t = iv(g, narrow)
        for u in UN:
            try: r = getattr(mk(M, t), u)()
            except Exception: continue
            cnt[u] = cnt.get(u, 0) + 1
            for e in ends(t):
                p = getattr(M(e), u)()
                if not p.issubset(r):
                    bad[u] = bad.get(u, 0) + 1; ex.setdefault(u, (t, e, str(r), str(p))); break
        s = iv(g, narrow)
        for b, f in BIN.items():
            try: r = f(mk(M, t), mk(M, s))
            except Exception: continue
            cnt[b] = cnt.get(b, 0) + 1
            hit = False
            for e in ends(t):
                for d in ends(s):
                    try: p = f(M(e), M(d))
                    except Exception: continue
                    if not p.issubset(r): hit = True; ex.setdefault(b, (t, s, e, d, str(r), str(p)))
            if hit: bad[b] = bad.get(b, 0) + 1
        # % by a point divisor
        d = g()
        if d:
            r = mk(M, t) % d; cnt['%pt'] = cnt.get('%pt', 0) + 1
            for e in ends(t):
                if not (M(e) % d).issubset(r):
                    bad['%pt'] = bad.get('%pt', 0) + 1; ex.setdefault('%pt', (t, d, e, str(r), str(M(e) % d))); break
    print(f'== {name} narrow={narrow} N={N} {time.time()-t0:.0f}s')
    for k in cnt: print(f'  {k:4s} {bad.get(k,0):6d} / {cnt[k]}')
    for k, v in ex.items(): print('   ex', k, v)
which = sys.argv[3] if len(sys.argv) > 3 else 'all'
for name, g in (('ordinary', g_ord), ('decimal', g_dec), ('pi-multiples', g_pi), ('extreme', g_ext)):
    if which in ('all', name):
        run(name, g); run(name, g, True)
