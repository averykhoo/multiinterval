"""IV-65: whole-solve time with solver._jacobian's n passes vs one vector pass (same Dual chain rules, tuple derivative)"""
import sys, time
from numbers import Real
from multiinterval import autodiff, solver, MultiInterval as M
from multiinterval.autodiff import Dual
from multiinterval.decorated import DecoratedInterval as D, Decoration
from multiinterval import OutwardMultiInterval as O

class Vec:
    __slots__ = ('p',)
    __array_ufunc__ = None
    def __init__(s, p): s.p = tuple(p)
    def __neg__(s): return Vec(-a for a in s.p)
def _b(name):
    import operator
    op = getattr(operator, name)
    def f(s, o): return Vec(op(a, b) for a, b in zip(s.p, o.p)) if isinstance(o, Vec) else Vec(op(a, o) for a in s.p)
    def r(s, o): return Vec(op(o, a) for a in s.p)
    return f, r
for nm in ('add', 'sub', 'mul', 'truediv'):
    f, r = _b(nm); setattr(Vec, f'__{nm}__', f); setattr(Vec, f'__r{nm}__', r)

def nocheck(self, v, d):
    object.__setattr__(self, '_value', v); object.__setattr__(self, '_derivative', d)
Dual.__init__ = nocheck       # both arms: Vec is not a _PART

orig = solver._jacobian
spent = [0.0]
def timed(j):
    def f(F, box):
        t = time.process_time()
        try: return j(F, box)
        finally: spent[0] += time.process_time() - t
    return f
def vector(F, box):
    hull = [D(c.closed_hull) for c in box]; n = len(box); rows = []; smooth = True
    zero, one = D(type(hull[0].interval)(0)), D(type(hull[0].interval)(1))
    for y in solver._outputs(F(*(Dual(c, Vec(one if k == j else zero for j in range(n))) for k, c in enumerate(hull))), n):
        if isinstance(y, Real): rows.append(tuple(O(0) for _ in range(n))); continue
        d = y.derivative.p
        smooth = smooth and y.value.decoration >= Decoration.DAC and all(e.decoration >= Decoration.DAC for e in d)
        rows.append(tuple(e.interval for e in d))
    return tuple(rows), smooth

def chain(n):      # broyden tridiagonal-like, one root near 0..1
    def F(*x): return [(3 - 2 * x[i]) * x[i] - (x[i-1] if i else 0) - 2 * (x[i+1] if i < n-1 else 0) + 1 for i in range(n)]
    return F
def elem(n):       # elementary-heavy, contraction
    def F(*x): return [x[i] - (x[(i+1) % n].sin() * x[i].exp() + x[(i+2) % n].cos()) / 8 for i in range(n)]
    return F
def dense(n):      # every output uses every variable through an elementary function
    def F(*x):
        return [4 * x[i] + sum(((x[j] * (i + 1)).sin() for j in range(n)), 0 * x[0]) / n - 1 for i in range(n)]
    return F
cases = [('circle/sin 2', lambda x, y: [x**2 + y**2 - 1, y - x.sin()], 2, (-2, 2)),
         ('chain', chain(2), 2, (-0.9, 0.1)), ('chain', chain(4), 4, (-0.9, 0.1)), ('chain', chain(8), 8, (-0.75, -0.3)),
         *[('elem', elem(n), n, (-.5, .5)) for n in (2, 3, 4, 6, 8)],
         *[('dense', dense(n), n, (-.5, .5)) for n in (2, 4, 6, 8)]]
if len(sys.argv) > 1: cases = [('dense', dense(int(k)), int(k), (-.5, .5)) for k in sys.argv[1:]]
REPS = 2 if len(sys.argv) > 1 else 3
for name, F, n, (a, b) in cases:
    box = [M(a, b)] * n; best = {}; out = {}; share = {}
    for rep in range(REPS):
        for arm, j in (('n', orig), ('v', vector)):
            solver._jacobian = timed(j); spent[0] = 0.0
            t = time.process_time(); r = solver.solve(F, box, max_steps=60); t = time.process_time() - t
            if t < best.get(arm, 9e9): best[arm] = t; share[arm] = (spent[0] / t, spent[0])
            assert out.setdefault('r', r) == r, name
    print(f"{name:13} n={n} roots={len(r)} solve {best['n']:.3f}->{best['v']:.3f}s x{best['n']/best['v']:.2f}; "
          f"jacobian share {share['n'][0]:.0%}, jac x{share['n'][1]/share['v'][1]:.2f}, non-jac {best['n']-share['n'][1]:.3f}/{best['v']-share['v'][1]:.3f}s, ceiling x{1/(1-share['n'][0]):.2f}", flush=True)
