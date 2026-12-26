# nearest derivatives of op(k*t) at a point against a 3000-bit truth. argv[1]: optional path of a patched copy
import sys, warnings, math, collections
if len(sys.argv) > 1 and sys.argv[1] != '-': sys.path.insert(0, sys.argv[1])
sys.path.insert(0, '/home/user/multiinterval/.claude/worktrees/agent-a3c7f63943cb4f1d9')
warnings.simplefilter('always')
from multiinterval.autodiff import _BLOWN, _ZEROED
cnt=collections.Counter(); ex={}
import gmpy2
from gmpy2 import mpfr
gmpy2.get_context().precision = 3000
gmpy2.get_context().emax = 10**9; gmpy2.get_context().emin = -10**9
from multiinterval import MultiInterval as M
from multiinterval.autodiff import derivative as D
def dn(f, x, n):
    for _ in range(n): f = (lambda g: lambda a: D(g, a))(f)
    return f(x)
T = {
 'atan': lambda k,u: (k/(1+u*u), -2*k*k*u/(1+u*u)**2, k**3*(6*u*u-2)/(1+u*u)**3),
 'acot': lambda k,u: (-k/(1+u*u), 2*k*k*u/(1+u*u)**2, -k**3*(6*u*u-2)/(1+u*u)**3),
 'acoth': lambda k,u: (k/(1-u*u), 2*k*k*u/(1-u*u)**2, k**3*(2+6*u*u)/(1-u*u)**3),
 'atanh': lambda k,u: (k/(1-u*u), 2*k*k*u/(1-u*u)**2, k**3*(2+6*u*u)/(1-u*u)**3),
 'asinh': lambda k,u: (k/gmpy2.sqrt(1+u*u), -k*k*u/gmpy2.sqrt(1+u*u)**3, k**3*(2*u*u-1)/gmpy2.sqrt(1+u*u)**5),
 'acosh': lambda k,u: (k/gmpy2.sqrt(u*u-1), -k*k*u/gmpy2.sqrt(u*u-1)**3, k**3*(2*u*u+1)/gmpy2.sqrt(u*u-1)**5),
 'log': lambda k,u: (k/u, -k*k/u**2, 2*k**3/u**3),
 'sqrt': lambda k,u: (k/(2*gmpy2.sqrt(u)), -k*k/(4*gmpy2.sqrt(u)**3), 3*k**3/(8*gmpy2.sqrt(u)**5)),
 'exp': lambda k,u: (k*gmpy2.exp(u), k*k*gmpy2.exp(u), k**3*gmpy2.exp(u)),
 'tanh': lambda k,u: (k/gmpy2.cosh(u)**2, -2*k*k*gmpy2.tanh(u)/gmpy2.cosh(u)**2, k**3*(4*gmpy2.tanh(u)**2-2/gmpy2.cosh(u)**2)/gmpy2.cosh(u)**2),
}
dom = {'acoth': lambda u: abs(u) > 1, 'atanh': lambda u: abs(u) < 1, 'acosh': lambda u: u > 1, 'log': lambda u: u > 0, 'sqrt': lambda u: u > 0}
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 20
MAXK = int(sys.argv[3]) if len(sys.argv) > 3 else 300
bad = collections.defaultdict(list); tot = 0
MAXD, MIND = mpfr(2)**1024, mpfr(2)**-1022
for op, truth in [(o, T[o]) for o in (sys.argv[4].split(',') if len(sys.argv) > 4 else T)]:
  for ke in range(-MAXK, MAXK+1, STEP):
    for pe in range(-300, 301, STEP):
        k, p = float('1e%d'%ke), float('1e%d'%pe)
        u = k*p
        if math.isinf(u) or u < 2.3e-308 or not dom.get(op, lambda u: True)(u): continue
        if op == 'exp' and u > 700: continue
        tv = truth(mpfr(k), mpfr(u))
        for n in (1,2,3):
            t = tv[n-1]; tot += 1
            warnings.resetwarnings(); ctx=warnings.catch_warnings(record=True); W=ctx.__enter__(); warnings.simplefilter('always')
            try: a = dn(lambda x: getattr(x*k, op)(), M(p), n)
            except Exception as e:
                bad[(op,n,'raises '+type(e).__name__)].append((ke,pe,str(e)[:40],float(t))); continue
            s = str(a)
            ctx.__exit__(None,None,None)
            w = any(str(x.message)==_BLOWN for x in W); z=any(str(x.message)==_ZEROED for x in W)
            other = any(str(x.message) not in (_BLOWN,_ZEROED) and 'Indeterminate' in x.category.__name__ for x in W)
            inf = bool(a) and (math.isinf(a.inf) or math.isinf(a.sup))
            if abs(t) >= MAXD: cl='true overflows'
            elif abs(t) < MIND: cl='true underflows'
            elif inf: cl='INF true finite'
            elif not a: cl='EMPTY true finite'
            elif abs(a.inf)==0==abs(a.sup): cl='zero true finite'
            elif abs(mpfr(a.inf)/t - 1) > 1e-9 or abs(mpfr(a.sup)/t - 1) > 1e-9: cl='wrong finite'
            else: cl='right'
            key=(n,cl,'BLOWN' if w else ('indet' if other else 'silent'), 'Z' if z else '')
            cnt[key]+=1; ex.setdefault(key,(op,ke,pe,s))
            if abs(t) >= MAXD:
                want = math.copysign(math.inf, t)
                if not a: kind = 'EMPTY true overflows'
                elif a.inf == a.sup == want: continue
                elif a.inf == a.sup == -want: kind = 'WRONG-SIGN inf, true overflows'
                else: kind = 'other, true overflows'
            elif abs(t) < MIND:
                if not a: kind = 'EMPTY true underflows'
                elif abs(a.inf) <= 1e-300 and abs(a.sup) <= 1e-300: continue
                else: kind = 'WRONG true underflows'
            else:
                if not a: kind = 'EMPTY true finite'
                elif math.isinf(a.inf) or math.isinf(a.sup): kind = 'INF true finite'
                elif a.inf == 0 == a.sup: kind = 'ZERO true finite'
                elif abs(mpfr(a.inf)/t - 1) > 1e-9 or abs(mpfr(a.sup)/t - 1) > 1e-9: kind = 'WRONG VALUE true finite'
                else: continue
            bad[(op,n,kind)].append((ke,pe,s,'%.3e' % t if abs(t) < MAXD else str(t)[:8]+'...big'))
print('total', tot)
for k_,v_ in sorted(cnt.items()): print(k_,v_,ex[k_])
sys.exit()
for key, v in sorted(bad.items()):
    v.sort(key=lambda r: abs(r[0]))
    print(key, len(v), 'min |k| 1e%d' % v[0][0], 'e.g. k=1e%d t=1e%d got %s true %s' % v[0])
