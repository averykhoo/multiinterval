import sys, time, os
ns = [int(k) for k in sys.argv[2:]]; sys.path.insert(0, sys.argv[1])
import multiinterval; print(os.path.dirname(multiinterval.__file__), file=sys.stderr)
from multiinterval import MultiInterval as M, solve
def elem(n): return lambda *x: [x[i] - (x[(i+1) % n].sin() * x[i].exp() + x[(i+2) % n].cos()) / 8 for i in range(n)]
def dense(n): return lambda *x: [4 * x[i] + sum(((x[j] * (i + 1)).sin() for j in range(n)), 0 * x[0]) / n - 1 for i in range(n)]
def chain(n): return lambda *x: [(3 - 2*x[i])*x[i] - (x[i-1] if i else 0) - 2*(x[i+1] if i < n-1 else 0) + 1 for i in range(n)]
for nm, mk, (a, b) in (('chain', chain, (-.75, -.3)), ('elem', elem, (-.5, .5)), ('dense', dense, (-.5, .5))):
    for n in ns:
        best = 9e9
        for _ in range(2 if n > 5 else 3):
            t = time.process_time(); r = solve(mk(n), [M(a, b)] * n, max_steps=60); best = min(best, time.process_time() - t)
        print(f'{nm} {n} {best:.3f} {hash(repr(r)) if 0 else len(r)} {__import__("hashlib").md5(repr(r).encode()).hexdigest()[:8]}', flush=True)
