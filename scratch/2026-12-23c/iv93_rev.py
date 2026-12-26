import math, random, sys, time, warnings
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, sin_rev, cos_rev, tan_rev
rng = random.Random(3); N = int(sys.argv[1])
def c_iv(C=M):
    a, b = sorted((rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2)))
    return a, b, rng.random() < .5, rng.random() < .5
def mk(C, t): return C(t[0], t[1], start_closed=t[2], end_closed=t[3])
def run(name, xgen):
    for fn, f in (('sin_rev', sin_rev), ('cos_rev', cos_rev)):
        n = bad = sol = 0; ex = None; t0 = time.time()
        for _ in range(N):
            c = c_iv(); a, b = sorted((xgen(), xgen()))
            if a == b: continue
            r = f(mk(M, c), M(a, b)); n += 1
            hit = False
            for e in (a, b):
                # e is a true solution iff the outward point call is not empty
                if not f(mk(O, c), O(e)).is_empty:
                    sol += 1
                    if not r.contains(e): hit = True; ex = ex or (c, a, b, e, str(r) if len(str(r)) < 200 else str(r)[:80] + '...' + str(r)[-80:])
            bad += hit
        print(f'{name:10s} {fn} lost {bad} / {n} calls ({sol} solving ends) {time.time()-t0:.0f}s', ex)
run('near', lambda: rng.uniform(-100, 100))
run('wide', lambda: rng.choice((-1, 1)) * 10 ** rng.uniform(3, 6))
run('far1e15', lambda: rng.choice((-1, 1)) * 10 ** rng.uniform(15, 17) )
run('far-narrow', lambda: 3506925376518223.5 + rng.randrange(0, 40000) / 2)
run('huge', lambda: rng.choice((-1, 1)) * 10 ** rng.uniform(17, 300))
