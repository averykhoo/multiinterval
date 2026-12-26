import sys, warnings, math
if len(sys.argv) > 1: sys.path.insert(0, sys.argv[1])
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import derivative as D
def dn(f, x, n):
    for _ in range(n): f = (lambda g: lambda a: D(g, a))(f)
    return f(x)
ops = ['atan','acot','asinh','acosh','acoth','atanh','log','sqrt','tanh','exp','sin']
bad = {}; tot = 0
for op in ops:
  for ke in range(0, 301, 20):
    for pe in range(-300, 301, 20):
      if op=='atanh' and ke+pe >= 0: continue
      if op=='exp' and ke+pe > 2: continue
      for n in (1,2,3):
        k, p = float('1e%d'%ke), float('1e%d'%pe)
        f = lambda t: getattr(t*k, op)()
        try:
            a, b = dn(f, M(p), n), dn(f, O(p), n)
        except Exception as e: continue
        tot += 1
        if not b: continue   # outward empty: outside the domain
        if not a: kind = 'empty'
        else:
            lo, hi = b.inf, b.sup
            # nearest point must lie in outward hull
            ok = all(lo <= piece.inf and piece.sup <= hi for piece in a.pieces)
            if ok: continue
            kind = 'outside'
        bad.setdefault((op, n, kind), []).append((ke, pe, str(a), str(b)))
print('total', tot)
for key, v in sorted(bad.items()):
    v.sort(key=lambda r: r[0])
    print(key, len(v), 'min k 1e%d' % v[0][0], 'e.g.', v[0])
