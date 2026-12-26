import sys, random, math, warnings, importlib.util
from fractions import Fraction as F
R='/home/user/multiinterval/.scratch/2026-12-22a/v68/'
sys.path.insert(0,R+'new'); sys.dont_write_bytecode=True
import multiinterval; assert 'v68/new' in multiinterval.__file__
from multiinterval import modulo as N, kernel as K, ops, MultiInterval as M, OutwardMultiInterval as O
from multiinterval.cuts import Cut, Side
from multiinterval.rounding import exact_cuts
s=importlib.util.spec_from_file_location('oldmod',R+'old/multiinterval/modulo.py'); Old=importlib.util.module_from_spec(s); s.loader.exec_module(Old)
warnings.simplefilter('ignore')
INF=math.inf
def isf(v): return isinstance(v,float) and abs(v)!=INF
def typed(c): return [(type(x.value),x.value,x.side) for x in c]
def fl(v):
    try: return float(v)
    except OverflowError: return INF if v>0 else -INF
EX=[0,0,1,2,3,-1,-2,-3,5,F(1,3),F(5,3),F(-1,3),F(-5,2),F(1,7),F(3,7),F(3,2),F(1,2),F(12,11),F(1,10**400),F(-1,10**400),10**400,F(1,10),-F(1,10),2**53+1,F(1,3)+F(1,10**30)]
FL=[0.0,0.1,-0.1,0.5,1.0,2.0,3.0,-1.0,-2.0,-3.0,1.5,-2.5,1.65,1/3,5/3,-1/3,1e-20,-1e-20,4.2e-257,-4.2e-257,5e-324,-5e-324,1e308,1.7976931348623157e308,1e17]
def val(r,kind):
    k=r.random()
    if k<.08: return r.choice([INF,-INF])
    ex = kind=='e' or (kind=='m' and r.random()<.5)
    if ex:
        v=r.choice(EX) if r.random()<.6 else F(r.randint(-60,60),r.randint(1,12))
        if r.random()<.25: v=v+r.choice([1,-1])*F(1,10**r.choice([5,17,20,30,350]))
        return v
    v=r.choice(FL) if r.random()<.6 else r.choice([round(r.uniform(-10,10),r.randint(0,3)),r.uniform(-10,10)])
    if r.random()<.25: v=math.nextafter(v,r.choice([INF,-INF]))
    if abs(v)==INF: v=1.0
    return v
def gen(r,kind,maxp=3):
    n=r.choice([1,1,1,2,maxp]); ps=[]
    for _ in range(n):
        a=val(r,kind)
        if r.random()<.2: ps.append(K.piece(a,a)); continue
        b=val(r,kind)
        if a>b: a,b=b,a
        if a==b: ps.append(K.piece(a,a)); continue
        ps.append(K.piece(a,b,r.random()<.5,r.random()<.5))
    return K.normalize(ps)
def pts(r,c,n=8):
    out=[]
    for lo,lc,hi,hc in K.pieces(c):
        if lc: out.append(lo)
        if hc: out.append(hi)
        if lo==hi: continue
        L=lo if abs(lo)!=INF else (F(hi) if abs(hi)!=INF else 0)-1000
        H=hi if abs(hi)!=INF else F(L)+1000
        L,H=F(L),F(H)
        if L>=H: continue
        for t in (F(1,2),F(1,10**6),1-F(1,10**6),F(1,10**25),1-F(1,10**25),F(r.randint(1,99),100)):
            v=L+(H-L)*t; out.append(v); f=fl(v)
            if abs(f)!=INF: out.append(f)
        for e,d in((lo,INF),(hi,-INF)):
            if abs(e)!=INF:
                f=fl(e)
                if abs(f)!=INF: out+= [f,math.nextafter(f,d)]
        out+=[0,0.0,1,F(5e-324),5e-324,-5e-324]
    return [v for v in dict.fromkeys((type(v),v) for v in out) if K.contains_point(c,v[1])]
