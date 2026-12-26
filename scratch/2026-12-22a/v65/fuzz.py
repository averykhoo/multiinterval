import sys; sys.path.insert(0,sys.argv[1])
import warnings,random,time,hashlib
from fractions import Fraction as Q
import numpy as np
from multiinterval import *
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D
from multiinterval.autodiff import Dual, gradient, jacobian
from multiinterval import solver
from multiinterval.decorated import Decoration
def dump(v):
    if isinstance(v,D): return ('D',v.decoration.name,dump(v.interval))
    if isinstance(v,M): return (type(v).__name__,dump(v._cuts))
    if isinstance(v,(tuple,list)): return tuple(map(dump,v))
    return (type(v).__name__,repr(v))
FN=['sqrt','cbrt','exp','expm1','exp2','exp10','log','log2','log10','log1p','sin','cos','tan','cot','sec','csc','asin','acos','atan','acot','sinh','cosh','tanh','coth','sech','csch','asinh','acosh','atanh','acoth','reciprocal','__abs__','__neg__','__pos__']
def num(r): return r.choice([0,1,-1,2,3,-2,Q(1,3),Q(-3,2),0.5,0.1,-0.7,2.0,np.float64(0.1),np.int64(2),np.float32(1.5)])
def rset(r,c):
    k=r.random()
    if k<.06: return c()
    if k<.25: return c(r.choice([0,1,Q(1,3),0.1,-2]))
    e=lambda:r.choice([r.randint(-3,3),Q(r.randint(-9,9),r.randint(1,7)),round(r.uniform(-3,3),3)])
    def one():
        a,b=sorted((e(),e()))
        if a==b: return c(a)
        if r.random()<.06: a=float('-inf')
        if r.random()<.06: b=float('inf')
        return c(a,b,start_closed=r.random()<.6 and a!=float('-inf'),end_closed=r.random()<.6 and b!=float('inf'))
    s=one()
    if r.random()<.2: s=s|one()
    return s
def box(r,n):
    k=r.choice(['M','O','DM','DO','mix','num'])
    out=[]
    for i in range(n):
        c={'M':M,'O':O,'DM':M,'DO':O}.get(k) or r.choice([M,O])
        s=rset(r,c)
        if k[0]=='D':
            s=D(s)
            if r.random()<.2 : 
                try: s=D(s.interval,r.choice([Decoration.TRV,Decoration.DEF,Decoration.DAC]))
                except Exception: pass
        if k=='num' or r.random()<.15: s=num(r)
        out.append(s)
    return out,k
def expr(r,n,d,k):
    """returns function of args tuple"""
    if d==0 or r.random()<.1:
        q=r.random()
        if q<.88: i=r.randrange(n); return lambda a:a[i]
        c=num(r); return lambda a:c
    q=r.random(); f=expr(r,n,d-1,k)
    if q<.42:
        nm=r.choice(FN)
        def g(a):
            u=f(a); return getattr(u,nm)() if isinstance(u,(Dual,M,D)) and not (nm=='sqrt' and 0) else u
        return g
    if q<.62:
        e=r.choice([0,1,2,3,-1,-2,Q(1,2),Q(-2,3),0.5,2.0,1.7,np.float64(1.5),np.int64(3),True]); return lambda a:f(a)**e
    if q<.66: m=r.choice([2,3,-3]); return lambda a:f(a).rootn(m)
    if q<.69: b=r.choice([2,3,10,0.5]); return lambda a:f(a).log(b)
    if q<.75:
        s=rset(r,r.choice([M,O])); s=D(s) if k[0]=='D' else s; op=r.randrange(6)
        return lambda a:[lambda u:u+s,lambda u:s-u,lambda u:u/s,lambda u:s/u,lambda u:u**s,lambda u:s*u][op](f(a))
    h=expr(r,n,d-1,k); op=r.randrange(6)
    if op==5 : return lambda a:f(a)**h(a)
    if op==4: return lambda a:(lambda u: Dual(u.value.sin(),u.value.cos()*u.derivative) if isinstance(u,Dual) else u)(f(a))
    return lambda a:[lambda u,v:u+v,lambda u,v:u-v,lambda u,v:u*v,lambda u,v:u/v][op](f(a),h(a))
def run(fn):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: v=dump(fn())
        except RecursionError: raise
        except Exception as e: v=('EXC',type(e).__name__,str(e))
    return v,sorted({(x.category.__name__,str(x.message)) for x in w}),len(w)
T=float(sys.argv[2]); N=int(sys.argv[3]); out=open(f'fuzz_{sys.argv[1]}.txt','w'); t0=time.process_time()
for i in range(N):
    if time.process_time()-t0>T: break
    r=random.Random(i); n=r.choice([1,2,2,3,3,4,7]); xs,k=box(r,n)
    m=r.randint(1,3); fs=[expr(r,n,r.randint(1,4),k) for _ in range(m)]
    F=lambda *a:tuple(f(a) for f in fs)
    a=run(lambda:jacobian(F,xs)); b=run(lambda:gradient(lambda *a:fs[0](a),xs))
    fs2=[expr(r,n,r.randint(1,3),'DO') for _ in range(n)]
    hb=[rset(r,O) for _ in range(n)]
    c=run(lambda:solver._jacobian(lambda *a:tuple(f(a) for f in fs2),hb)) if all(not h.is_empty for h in hb) else ('skip',[],0)
    print(i,n,k,'|',a[0],'|',b[0],'|',c[0],'|',a[1],b[1],'|',a[2]+b[2],file=out)
print('n',i)
