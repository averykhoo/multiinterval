"""independent oracle: rounded preimage of the branches near each end of a wide x, gmpy2 at 1400 bits"""
import math, random, sys, time, warnings
from fractions import Fraction as F
import gmpy2
from gmpy2 import mpfr, mpq
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, kernel, reverse

INF = math.inf
gmpy2.get_context().precision = 2600
PI = gmpy2.const_pi()

def q(v):  # exact Fraction of an mpfr
    a, b = v.as_integer_ratio()
    return F(int(a), int(b))

def hp(v):
    return mpfr(mpq(v.numerator, v.denominator)) if isinstance(v, F) else mpfr(v)

def rnd(t, d):  # exact Fraction -> double, d in -1, 0, 1
    r = float(t)
    if d < 0 and r > t: r = math.nextafter(r, -INF)
    if d > 0 and r < t: r = math.nextafter(r, INF)
    return r

_INV = {}
def inv(g, v):
    key = (g, v)
    if key not in _INV:
        if v == INF: _INV[key] = PI / 2
        elif v == -INF: _INV[key] = -PI / 2
        else: _INV[key] = getattr(gmpy2, g)(hp(F(v)))
    return _INV[key]

NAMES = {'sin': 'asin', 'cos': 'acos', 'tan': 'atan'}
OFF = {'sin': F(-1, 2), 'cos': F(0), 'tan': F(-1, 2)}

def branch(name, k):  # (m, sign, increasing)
    if name == 'sin': return k, 1 if k % 2 == 0 else -1, k % 2 == 0
    if name == 'cos': return (k, 1, False) if k % 2 == 0 else (k + 1, -1, True)
    return k, 1, True

def index(name, t):
    return int(gmpy2.floor(hp(F(t)) / PI - hp(OFF[name])))

def solution(name, k, v):
    """(exact value or None, high precision value as Fraction)"""
    m, s, _ = branch(name, k)
    g = NAMES[name]
    if m == 0 and v == (1 if g == 'acos' else 0):
        return F(0), F(0)
    return None, q(m * PI + s * inv(g, v))

def end(name, k, v, closed, want, outward):
    isf = isinstance(v, float)
    d = (want if outward else 0) if isf else want
    exact, t = solution(name, k, v)
    if exact is not None:
        return (0.0 if isf else 0), closed
    return rnd(t, d), closed and d == 0

def one(name, k, v, closed, outward):  # f at v alone, as an exact end: (lo, hi)
    return end(name, k, v, closed, -1, outward), end(name, k, v, closed, 1, outward)

FLOAT_IMAGE = [False]
def image_pieces(name, c):
    im = M(-1, 1) if name != 'tan' else M(-INF, INF, start_closed=False, end_closed=False)
    for source in kernel.pairs(c.cuts):
        fin = [isinstance(x.value, float) for x in source if abs(x.value) != INF]
        mixed = True in fin and False in fin
        if FLOAT_IMAGE[0] and name != 'tan' and all(isinstance(x.value, float) for x in source):
            im = M(-1.0, 1.0)
        else:
            im = M(-1, 1) if name != 'tan' else M(-INF, INF, start_closed=False, end_closed=False)
        for p in kernel.pieces(kernel.intersection(source, im.cuts)):
            yield p, mixed

def preimage(name, c, k, outward):
    out = []
    inc = branch(name, k)[2]
    for (lo, lc, hi, hc), mixed in image_pieces(name, c):
        a, b = (lo, lc), (hi, hc)
        if not inc: a, b = b, a
        low = end(name, k, *a, -1, outward)
        high = end(name, k, *b, 1, outward)
        ends = [low, high]
        if mixed and not outward:
            for v, cl in (a, b):
                if cl and not isinstance(v, float):
                    d, u = one(name, k, v, cl, outward)
                    if d[0] < u[0]:
                        ends += [d, u]
        lv, hv = min(e[0] for e in ends), max(e[0] for e in ends)
        if lv == hv: out.append(kernel.normalize([kernel.piece(lv, hv)]))
        else: out.append(kernel.normalize([kernel.piece(lv, hv, any(e[1] for e in ends if e[0] == lv), any(e[1] for e in ends if e[0] == hv))]))
    return kernel.union(*out) if out else kernel.EMPTY

def solves(name, c, t):
    if t == 0:
        v = F(1) if name == 'cos' else F(0)
    else:
        v = q(getattr(gmpy2, name)(hp(F(t))))
    return any(M.from_cuts(c.cuts).__contains__(v) for _ in (0,))

def expected(name, c, x, outward):
    (lo, lc, hi, hc), = kernel.pieces(x.cuts)
    parts = []
    for t, closed, side in ((lo, lc, 1), (hi, hc, -1)):
        if abs(t) == INF:
            continue
        u = math.ulp(float(t))
        n = int(3 * u / 3.14) + 8
        k0 = index(name, t)
        union = kernel.union(*(preimage(name, c, k0 + side * j, outward) for j in range(-2, n)))
        parts.append(kernel.intersection(union, x.cuts))
    res = kernel.union(*parts)
    if not res:
        return res
    if not outward:
        for t, closed in ((lo, lc), (hi, hc)):
            if closed and abs(t) != INF and solves(name, c, t):
                res = kernel.union(res, kernel.normalize([kernel.piece(t, t)]))
    h = list(kernel.pieces(kernel.hull(res)))[0]
    a, ac, b, bc = h
    if abs(lo) == INF: a, ac = -INF, False
    if abs(hi) == INF: b, bc = INF, False
    return kernel.normalize([kernel.piece(a, b, ac, bc)])

def run(name, c, x, cls):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return getattr(reverse, name + '_rev')(cls.from_cuts(c.cuts), x)

# ---- inputs
def frac(v):
    f = F(v).limit_denominator(random.choice((3, 100, 10**6, 10**20)))
    return int(f) if f.denominator == 1 else f

def cvalue(name, x_ends):
    r = random.random()
    big = name == 'tan'
    if r < .12: return random.choice((0, 1, -1))
    if r < .2: return random.choice((0.0, 1.0, -1.0))
    if r < .28:
        v = random.choice((0.0, 1.0, -1.0, 0.5, -0.5))
        for _ in range(random.randint(1, 3)): v = math.nextafter(v, random.choice((-INF, INF)))
        return max(-1.0, min(1.0, v))
    if r < .34: return random.choice((1, -1)) * random.choice((5e-324, 1e-300, 1e-20, 1e-17, 1e-12, 1e-8))
    if r < .55 and x_ends:  # f at an end of x, or a double beside it
        v = float(getattr(gmpy2, name)(hp(F(random.choice(x_ends)))))
        for _ in range(random.randint(0, 3)): v = math.nextafter(v, random.choice((-INF, INF)))
        v = v if big else max(-1.0, min(1.0, v))
        return v if random.random() < .7 else frac(v)
    v = random.uniform(-1, 1)
    if big and random.random() < .4: v = random.choice((-1, 1)) * 10 ** random.uniform(0, 30)
    return v if random.random() < .6 else frac(v)

def cset(name, x_ends):
    out = M()
    for _ in range(random.choice((1, 1, 1, 2, 3))):
        a, b = sorted((cvalue(name, x_ends), cvalue(name, x_ends)))
        if a == b or random.random() < .08: out |= M(a)
        else: out |= M(a, b, start_closed=random.random() < .5, end_closed=random.random() < .5)
    return out

def xend():
    r = random.random()
    if r < .3:
        k = random.choice((0, 0, 1, -1, 2, -2, 3, random.randint(-10**4, 10**4), random.randint(-10**7, 10**7), random.randint(10**14, 10**16)))
        v = float(q(k * PI / 2))
    elif r < .5: v = random.choice((-1, 1)) * 10 ** random.uniform(0, 17)
    elif r < .65: v = random.uniform(-10, 10)
    elif r < .72: v = random.choice((0.0, -1.5, 1.5, 5e-324, -5e-324))
    elif r < .85: v = random.choice((-1, 1)) * 2.0 ** random.randint(50, 58)
    else: v = random.uniform(-1e5, 1e5)
    for _ in range(random.choice((0, 0, 1, 2, 5))): v = math.nextafter(v, random.choice((-INF, INF)))
    return v

def xpiece():
    a = xend()
    width = random.choice((6400, 7000, 9000, 1e5)) + random.uniform(0, 10)
    u = math.ulp(a)
    width = max(width, 3 * u)
    b = a + width if random.random() < .5 else a - width
    ends = []
    for v in sorted((a, b)):
        r = random.random()
        if r < .12: v = frac(v)
        elif r < .2: v = F(v) + F(math.ulp(v)) * F(random.randint(-8, 8), random.choice((8, 24)))
        elif r < .25: v = int(v)
        ends.append(v)
    lo, hi = sorted(ends)
    if random.random() < .08: lo = -INF
    elif random.random() < .08: hi = INF
    return M(lo, hi, start_closed=random.random() < .7 and lo != -INF, end_closed=random.random() < .7 and hi != INF)

def types(cuts):
    return [type(a.value) for a in cuts]

def main(seed, seconds):
    random.seed(seed)
    start = time.time(); n = skipped = 0; bad = []; DOC = []
    while time.time() - start < seconds:
        name = random.choice(('sin', 'cos', 'tan'))
        x = xpiece()
        if x.sup - x.inf < 6400: continue
        ends = [v for v in (x.inf, x.sup) if abs(v) != INF]
        c = cset(name, ends)
        img = M(-1, 1)
        if not c or (name != 'tan' and (img.issubset(c) or not c & img)): continue
        if name == 'tan' and not (c & M(-INF, INF, start_closed=False, end_closed=False)): continue
        _INV.clear()
        for cls in (M, O):
            got = run(name, c, x, cls)
            want = expected(name, c, x, cls is O)
            if not want: skipped += 1; continue
            n += 1
            if got.cuts == want and types(got.cuts) == types(want):
                continue
            FLOAT_IMAGE[0] = True
            alt = expected(name, c, x, cls is O)
            FLOAT_IMAGE[0] = False
            if got.cuts == alt and types(got.cuts) == types(alt):
                DOC.append('float-image'); continue
            if any(got.cuts == w and all(a == b or (p.value == 0) for p, a, b in zip(w, types(got.cuts), types(w))) for w in (want, alt)):
                DOC.append('type-of-0'); continue
            if True:
                bad.append((name, cls.__name__, c, x, got, M.from_cuts(want)))
                if len(bad) <= 8:
                    print('BAD', name, cls.__name__, repr(c), repr(x), '\n  got ', repr(got), '\n  want', repr(M.from_cuts(want)), got.cuts == want, flush=True)
    print('seed', seed, 'cases', n, 'skipped', skipped, 'bad', len(bad), 'float-image', DOC.count('float-image'), 'type-of-0', DOC.count('type-of-0'))

if __name__ == '__main__':
    main(int(sys.argv[1]), float(sys.argv[2]))
