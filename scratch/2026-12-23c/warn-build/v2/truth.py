import sys,random,warnings,math,collections; from load import use; use('new')
import mpmath as mp; mp.mp.prec=2300
from multiinterval import MultiInterval as M
from multiinterval.autodiff import *
class J:  # taylor coeffs c0..c3
    def __init__(s,c): s.c=c
    @staticmethod
    def of(x): return x if isinstance(x,J) else J([mp.mpf(x)]+[mp.mpf(0)]*3)
    def __add__(a,b): b=J.of(b); return J([p+q for p,q in zip(a.c,b.c)])
    __radd__=__add__
    def __neg__(a): return J([-p for p in a.c])
    def __sub__(a,b): return a+-J.of(b)
    def __rsub__(a,b): return J.of(b)+-a
    def __mul__(a,b): b=J.of(b); return J([mp.fsum(a.c[i]*b.c[k-i] for i in range(k+1)) for k in range(4)])
    __rmul__=__mul__
    def inv(a):
        r=[1/a.c[0]]
        for k in range(1,4): r.append(-mp.fsum(a.c[i]*r[k-i] for i in range(1,k+1))/a.c[0])
        return J(r)
    def __truediv__(a,b): return a*J.of(b).inv()
    def __rtruediv__(a,b): return J.of(b)*a.inv()
    def integ(a,c0): return J([c0]+[a.c[k]/(k+1) for k in range(3)])
    def d(a): return J([a.c[k+1]*(k+1) for k in range(3)]+[mp.mpf(0)])
    def exp(a):
        if abs(a.c[0])>1e25: raise OverflowError
        r=[mp.exp(a.c[0])]
        for k in range(1,4): r.append(mp.fsum(i*a.c[i]*r[k-i] for i in range(1,k+1))/k)
        return J(r)
    def log(a): return (a.d()/a).integ(mp.log(a.c[0]))
    def atan(a): return (a.d()/(1+a*a)).integ(mp.atan(a.c[0]))
    def asinh(a): return (a.d()*(1+a*a).powr(-.5)).integ(mp.asinh(a.c[0]))
    def powr(a,p): return (a.log()*mp.mpf(p)).exp()
    def __pow__(a,p):
        if isinstance(p,int):
            r=J.of(1)
            for _ in range(abs(p)): r=r*a
            return r if p>=0 else r.inv()
        return a.powr(p) if not isinstance(p,J) else (a.log()*p).exp()
    def __rpow__(a,b): return (a*mp.log(mp.mpf(b))).exp()
    def sqrt(a): return a.powr(.5)
    def sinh(a): return (a.exp()-(-a).exp())*.5
    def cosh(a): return (a.exp()+(-a).exp())*.5
    def tanh(a): return a.sinh()/a.cosh()
    def exp2(a): return (a*mp.log(2)).exp()
    def reciprocal_(a): return a.inv()
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); B=float(sys.argv[3])
U=['exp','sinh','cosh','exp2','log','atan','asinh','tanh','sqrt','inv','sq','p15','pm3','p2t','cube']
def u(n,x):
    if n=='inv': return 1/x
    if n=='sq': return x*x
    if n=='p15': return x**1.5
    if n=='pm3': return x**-3
    if n=='cube': return x**3
    if n=='p2t': return 2.5**x
    return getattr(x,n)()
def nth(f,n):
    for _ in range(n): f=(lambda g:lambda t:derivative(g,t))(f)
    return f
st=collections.Counter(); ex=collections.defaultdict(list)
def mag(): return r.choice([-1,1,1,1])*10**r.uniform(-B,B)
for i in range(N):
    k1,k2,c,x=mag(),mag(),r.choice([0.,1.,mag(),r.uniform(-900,900)]),r.choice([1.0,abs(mag())])
    ns=[r.choice(U) for _ in range(r.choice([1,2,2]))]; shape=r.choice('lpqs')
    def f(t):
        y=u(ns[0],c+t*k1)
        if len(ns)>1: y=u(ns[1],y*k2)
        return y*t if shape=='p' else y/(1+t*t) if shape=='q' else y+t if shape=='s' else y
    n=r.choice([1,1,2,3])
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: y=nth(f,n)(M(x))
        except Exception as e: st['exc']+=1; continue
    our=[str(z.message)[:14] for z in w if str(z.message).startswith(('a derivative that','a nested der'))]
    try: T=f(J([mp.mpf(x),mp.mpf(1),mp.mpf(0),mp.mpf(0)])).c[n]*math.factorial(n)
    except Exception as e: st['truthexc']+=1; continue
    if isinstance(T,mp.mpc) or not mp.isfinite(T): st['cplx']+=1; continue
    big=abs(T)>=mp.mpf(2)**1024; tiny=abs(T)<mp.mpf(2)**-1074
    if y.is_empty if hasattr(y,'is_empty') and not callable(y.is_empty) else not y.cuts: kind='empty'; 
    else:
        lo,hi=float(y.inf),float(y.sup)
        if math.isinf(lo) or math.isinf(hi): kind='inf-true' if big else 'inf-WRONG'
        elif lo==hi==0: kind='zero-true' if tiny else 'zero-WRONG'
        elif big: kind='finite-WRONG'
        else:
            e=abs(mp.mpf(lo)-T)/abs(T) if T else 1
            kind='ok' if e<1e-6 or tiny else 'far-off(cancel?)'
    key=(f'n{min(n,2)}',kind,'WARN' if our else 'othw' if w else 'silent'); st[key]+=1
    if (key[2]!='WARN' and 'WRONG' in kind) or (key[2]=='WARN' and kind in('ok','zero-true')): ex[key].append((n,ns,shape,k1,k2,c,x,str(y),mp.nstr(T,5)))
for k in sorted(st,key=str): print(k,st[k])
for k,v in ex.items():
    print(k); [print('   ',e) for e in v[:4]]
