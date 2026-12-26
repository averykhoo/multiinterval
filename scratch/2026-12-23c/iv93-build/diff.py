"""usage: PYTHONPATH=<tree> python diff.py run fwd|rev SEED N out.pkl ; python diff.py cmp fwd|rev old.pkl new.pkl [tree]"""
import math, pickle, random, sys, time, warnings
from fractions import Fraction as F

mode, kind = sys.argv[1], sys.argv[2]
INF = math.inf

def gen(kind, seed, n):
    rng = random.Random(seed)
    def logu(lo, hi): return rng.choice((-1, 1)) * 10 ** rng.uniform(lo, hi)
    SPEC = (0.0, -0.0, 5e-324, -5e-324, 1e-20, -1e-20, 2.0**53, 1e16, -1e16, 1e308, -1e308, 1.7976931348623157e308,
            math.pi, -math.pi, math.pi/2, 2*math.pi, 1.0, -1.0, INF, -INF)
    def val():
        r = rng.random()
        if r > .9 and kind == 'fwd':
            v = rng.randint(-6, 6) * math.pi / 2
            for _ in range(rng.choice((0, 0, 0, 1, 2))): v = math.nextafter(v, rng.choice((-INF, INF)))
            return v if rng.random() < .8 else rng.choice((1e-9, -1e-9, 1e-30, -1e-30, 0.0))
        r = rng.random()
        if r < .25: return rng.uniform(-10, 10)
        if r < .40: return rng.randint(-12, 12) * math.pi / rng.choice((1, 2, 3, 4, 6))
        if r < .55: return logu(-3, 3)
        if r < .70: return logu(-300, 300)
        if r < .85: return logu(14, 18)
        return rng.choice(SPEC)
    def typed(v, how):
        if how == 'f' or math.isinf(v): return v
        q = F(v) + (F(1, 10**rng.choice((18, 40, 400))) if rng.random() < .5 else 0)
        return q.numerator if q.denominator == 1 else q
    def piece(a, b, how):
        a, b = typed(a, how[0]), typed(b, how[1])
        if a > b: a, b = b, a
        sc, ec = rng.random() < .5, rng.random() < .5
        if a == b: sc = ec = True
        return (a, b, sc, ec)
    def how():
        return rng.choice(('ff', 'ff', 'ff', 'ee', 'fe', 'ef'))
    def near(a):  # a narrow piece
        b = a
        for _ in range(rng.randint(1, 3)): b = math.nextafter(b, INF)
        return b
    for i in range(n):
        if kind == 'fwd':
            ps = []
            for _ in range(rng.choice((1, 1, 1, 3))):
                a = val()
                r = rng.random()
                if r < .2: b = near(a)
                elif r < .7 and math.isfinite(a): b = a + rng.uniform(0, 8)
                else: b = val()
                ps.append(piece(a, b, how()))
            yield i, rng.choice(('cos', 'cos', 'sin', 'sin', 'sec', 'csc', 'cot', 'tan')), rng.random() < .25, ps
        else:
            name = rng.choice(('sin_rev', 'cos_rev', 'tan_rev'))
            lim = 1.2 if name != 'tan_rev' else 100.0
            cs = []
            ch = how()
            for _ in range(rng.choice((1, 1, 1, 2, 3))):
                a, b = (rng.choice((0.0, 1.0, -1.0, 1e-20, rng.uniform(-lim, lim), rng.uniform(-lim, lim),
                                    rng.uniform(-lim, lim))) for _ in range(2))
                cs.append(piece(a, b, ch if rng.random() < .85 else how()))
            r = rng.random()
            if r < .15: a, b = rng.uniform(-100, 100), rng.uniform(-100, 100)
            elif r < .30: a, b = logu(3, 7), None
            elif r < .60: a, b = logu(15, 17), None
            elif r < .70: a, b = 3506925376518223.5 + rng.randrange(0, 40000) / 2, None
            elif r < .85: a, b = logu(17, 300), None
            elif r < .92: a, b = rng.choice((-1, 1)) * 1.7e308, val()
            else: a, b = val(), val()
            if b is None:
                b = a + max(7000.0, rng.randint(1, 5) * math.ulp(a)) * rng.choice((-1, 1)) + rng.randrange(0, 60)
            xh = rng.choice(('ff', 'ff', 'ff', 'ee', 'fe', 'ef'))
            x = piece(a, b, xh)
            if rng.random() < .02: x = (x[0], 2**1100 + rng.randrange(100), x[2], True)
            yield i, name, rng.random() < .25, (cs, x)

def build(C, ps):
    out = C()
    for a, b, sc, ec in ps:
        out |= C(a, b, start_closed=sc, end_closed=ec)
    return out

if mode == 'run':
    from multiinterval import MultiInterval as M, OutwardMultiInterval as O, reverse
    seed, n, out = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    res, t0 = [], time.time()
    for i, name, outward, arg in gen(kind, seed, n):
        C = O if outward else M
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            try:
                if kind == 'fwd':
                    r = getattr(build(C, arg), name)()
                else:
                    r = getattr(reverse, name)(build(C, arg[0]), build(C, [arg[1]]))
                shown = [(type(c.value).__name__, c.value, c.side.name) for c in r.cuts]
            except Exception as e:
                shown = ('error', type(e).__name__)
        res.append((shown, sorted({x.category.__name__ for x in w})))
    pickle.dump((seed, n, res), open(out, 'wb'))
    import multiinterval
    print(multiinterval.__file__, len(res), f'{time.time()-t0:.0f}s')
else:
    import collections
    import gmpy2
    from multiinterval import MultiInterval as M, reverse
    seed, n, old = pickle.load(open(sys.argv[3], 'rb'))
    _, _, new = pickle.load(open(sys.argv[4], 'rb'))
    def allf(ps): return all(isinstance(v, float) for p in ps for v in p[:2])
    def mk(shown):
        it = iter(shown); out = M()
        for lo, hi in zip(it, it):
            out |= M(lo[1], hi[1], start_closed=lo[2] == 'BELOW', end_closed=hi[2] == 'ABOVE')
        return out
    def mpq(v): return gmpy2.mpq(F(v).numerator, F(v).denominator)
    def true_solution(name, t, cs):
        with gmpy2.context(precision=max(5000, 1200 + 2 * int(abs(F(t))).bit_length())):
            v = getattr(gmpy2, name[:-4])(gmpy2.mpfr(mpq(t)))
            v = gmpy2.mpq(v)
        for a, b, sc, ec in cs:
            lo = None if a == -INF else mpq(a)
            hi = None if b == INF else mpq(b)
            if a == INF or b == -INF: continue
            if (lo is None or v > lo or (v == lo and sc)) and (hi is None or v < hi or (v == hi and ec)):
                return True
        return False
    stats = collections.Counter(); bad = []
    for (i, name, outward, arg), (o, ow), (nw, nww) in zip(gen(kind, seed, n), old, new):
        # asked of the BUILT set (a union can drop every exact end): fwd, some piece of two floats; rev, c's floats alone
        if kind == 'fwd':
            cuts = build(M, arg).cuts
            float_case = any(isinstance(p.value, float) and isinstance(q.value, float) for p, q in zip(cuts[::2], cuts[1::2]))
        else:
            image = M(-1, 1) if name != 'tan_rev' else M(-INF, INF, start_closed=False, end_closed=False)
            float_case = all(isinstance(v, float) for p in build(M, arg[0]).pieces if not (p & image).is_empty
                             for v in (p.inf, p.sup))
        group = ('outward' if outward else 'allfloat' if float_case else 'exact/mixed')
        stats[group] += 1
        if o == nw and [type(x[1]) for x in o if isinstance(x, tuple)] == [type(x[1]) for x in nw if isinstance(x, tuple)]:
            if ow != nww: stats['warnings differ ' + group] += 1; bad.append(('warn', i, name, arg, ow, nww))
            continue
        stats['differ ' + group + ' ' + name] += 1
        if group != 'allfloat' or o[0] == 'error' or nw[0] == 'error':
            bad.append(('group', i, name, arg, o, nw)); continue
        a, b = mk(o), mk(nw)
        if not a.issubset(b): bad.append(('narrower', i, name, arg, str(a), str(b)))
        gained = b.difference(a)
        if ow != nww: stats['warnings differ allfloat'] += 1
        if kind == 'fwd':
            # only flags close: same values, same types, a cut's side moves outward; each gained point is a closed end's answer
            if not all(p.inf == p.sup for p in gained.pieces):
                stats['fwd gained not points'] += 1
            C = M
            for p in gained.pieces:
                attained = [e for q in arg for e, c in ((q[0], q[2]), (q[1], q[3])) if c and -INF < e < INF
                            and p.inf in getattr(M(e), name)()]
                if p.inf != p.sup or not attained: bad.append(('unattained', i, name, arg, str(a), str(b)))
                else: stats['fwd gained point attained at a closed end'] += 1
        else:
            cs, x = arg
            ok = False
            for e, c in ((x[0], x[2]), (x[1], x[3])):
                if c and -INF < e < INF and e in b and e not in a:
                    if true_solution(name, e, cs): stats['rev new end is a true solution (mpfr)'] += 1; ok = True
                    else: bad.append(('not a solution', i, name, arg, e, str(a), str(b)))
            if not ok: bad.append(('grew without an end', i, name, arg, str(a), str(b)))
            # the new result is the hull of the old one and the new ends
            want = a
            for e in (x[0], x[1]):
                if -INF < e < INF and e in b and e not in a: want = want | M(e)
            if b.cuts != want.hull.cuts: bad.append(('not the hull of old and the end', i, name, arg, str(a), str(b)))
            else: stats['rev new == hull(old, new ends)'] += 1
    # sweep: after the change, is any closed solving end of x still out of a hulled result, x all-float ends or not
    for k, v in sorted(stats.items()): print(f'  {k}: {v}')
    print('  BAD', len(bad), [x[0] for x in bad][:10])
    for x in bad[:5]: print('   ', str(x)[:700])
