import sys,os,random,time,math,warnings
from fractions import Fraction as F
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'tree'))
import multiinterval as mi
from multiinterval import reverse as new,_oldrev as old,elementary as el,kernel,backend
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
assert 'verify/tree' in mi.__file__
assert hasattr(new,'_hints') and not hasattr(old,'_hints')
mode,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3])
r=random.Random(seed)
INF=math.inf; MAX=sys.float_info.max
if 0:
    el._WORK_BUDGET=0
    W=[F(0)]; inside=[0]; rz=el._ziv; rr=el.rounded_inverse_trig
    def ziv(enclose,direction,*a,**kw):
        if not inside[0]: return rz(enclose,direction,*a,**kw)
        def wide(p):
            lo,hi=enclose(p); return (lo-W[0],hi+W[0]) if abs(lo)>2**57 else (lo,hi)
        return rz(wide,direction,*a,**kw)
    def rit(*a,**kw):
        inside[0]+=1
        try: return rr(*a,**kw)
        finally: inside[0]-=1
    el._ziv=ziv; el.rounded_inverse_trig=rit
stats=dict(n=0,hint=0,leap=0,mono=0,warned=0,plw=0,diffres=0,diffwarn=0,tnew=0.,told=0.,empty=0)
# instrument: hints accepted, and direct monotonicity sampling
real=new._leap
MONO=mode=='mono'
def leap(misses,k,step,hints=()):
    got=real(misses,k,step,hints); stats['leap']+=1
    if MONO:
        both=lambda n:misses(k+n*step) and misses(k+(n+1)*step)
        n=(got-k)*step
        if n:
            t=n-1 # first n with both false
            assert both(t-1) and not both(t),('threshold',k,step,n)
            for _ in range(12):
                a=r.randrange(0,t); b=t+r.choice([0,1,2,3,r.randrange(0,2*t+9),r.randrange(0,9*t+9)])
                assert both(a) and not both(b),('NONMONO',k,step,t,a,b)
                stats['mono']+=2
    return got
new._leap=leap
rh=new._hints
def hints(*a):
    for h in rh(*a):
        stats['hint']+=1; yield h
new._hints=hints
def mag(lo=58):
    q=r.random()
    if q<.6: e=r.uniform(lo,200)
    elif q<.9: e=r.uniform(200,700)
    else: e=r.uniform(700,1024)
    if mode in('forced','mono'): e=r.uniform(lo,110) if q<.85 else e
    if r.random()<.25: return 2.0**min(int(e),1023)
    if r.random()<.04: return MAX
    return 2.0**min(int(e),1023)*r.uniform(1,1.9999)
def far():
    d=mag(); q=r.random()
    if q<.5: v=d
    elif q<.8: # exact, relative to the doubles near
        u=F(math.ulp(d)); v=F(d)+u*r.choice([F(1,2),F(-1,2),F(1,4),F(-1,4),F(r.randrange(-999,999),2000)])+r.choice([0,F(1,7),-F(1,7),1,-1,F(1,10**30)])
    elif q<.9: v=int(d)+r.randrange(-3,4)
    elif q<.96: v=2**r.choice([1024,1025,1030,1100,3000])+r.randrange(-9,9)
    else: v=F(MAX)+F(math.ulp(MAX))*r.choice([F(1,3),F(1,2),F(2,3),1,-F(1,3)])
    if isinstance(v,F) and v.denominator==1: v=int(v)
    return v
def nxt(v,s):
    if isinstance(v,float): 
        for _ in range(r.choice([1,1,2,3,40])): v=math.nextafter(v,s*INF)
        return v
    return v+s*r.choice([1,10**6,int(abs(v))//2**52+1,int(abs(v))//2**50,int(abs(v))//2**54])
def x():
    q=r.random()
    if q<.4: a,b=-far(),far()
    elif q<.55: a,b=far(),far()
    elif q<.65: a,b=-INF,far()*r.choice([1,-1])
    elif q<.75: a,b=far()*r.choice([1,-1]),INF
    elif q<.9:
        a=far()*r.choice([1,-1]); b=nxt(a,1)
    else: a,b=r.choice([0,1.5,-3,F(1,3),1e6]),far()
    if a>b: a,b=b,a
    if r.random()<.3: a,b=-b,-a
    if a==b: b=nxt(b,1)
    return M(a,b,start_closed=r.random()<.5,end_closed=r.random()<.5)
def val(tan,ex):
    q=r.random()
    v=r.choice([0,1,-1,.5,-.5,1.0,-1.0,5e-324,1e-300,.1,math.nextafter(1,0)]) if q<.45 else r.uniform(-1,1) if q<.9 or not tan else r.choice([1e300,-1e5,INF,-INF,3.0])
    if tan and r.random()<.3: v*=r.choice([1,10,1e9])
    if ex and not math.isinf(v):
        v=F(v) if r.random()<.5 else F(v).limit_denominator(10**r.randrange(1,12))
        return int(v) if v.denominator==1 else v
    return float(v)
def cset(tan):
    kind=r.choice(['f','f','m','m','e']); out=M()
    for _ in range(r.choice([1,1,1,2,3])):
        e=[kind=='e' or(kind=='m' and r.random()<.5) for _ in 'ab']
        a=val(tan,e[0]); b=a if r.random()<.35 else val(tan,e[1])
        if a>b:a,b=b,a
        if a==b: p=M(a)
        else: p=M(a,b,start_closed=r.random()<.6,end_closed=r.random()<.6)
        out=out|p
    return out
def run(mod,name,c,xx):
    t=time.perf_counter()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: g=repr(getattr(mod,name)(c,xx))
        except Exception as e: g='EXC %r'%e
    return g,[(i.category.__name__,str(i.message)) for i in w],time.perf_counter()-t

import gmpy2
el._WORK_BUDGET=1<<18   # genuine give-ups: exact c end within 2**-3000 of f(boundary)
P=3000
def near(name,D):
    with gmpy2.context(precision=P+1200):
        v=getattr(gmpy2,name[:3])(gmpy2.mpfr(gmpy2.mpq(D.numerator,D.denominator)))
        q=gmpy2.mpq(v)
    return F(int(q.numerator),int(q.denominator)).limit_denominator(2**(P//2)) if r.random()<.5 else F(round(F(int(q.numerator),int(q.denominator))*2**P),2**P)
end=time.time()+T
PI=F(314159265358979323846264338327950288419716939937510582097494459230781640628620899,10**80)
while time.time()<end:
    name=r.choice(['sin_rev','cos_rev','tan_rev'])
    d=2.0**r.randrange(60,110)*(1 if r.random()<.3 else r.uniform(1,1.999)); u=F(math.ulp(d))
    D=F(d)+u*r.choice([-1,0,0,1,1,1,2,2,3,F(1,2),F(3,2)])
    q=r.random()
    if q<.4: e=d
    elif q<.8: e=D-r.choice([1,1,3,5])*2**r.randrange(1,max(3,int(u).bit_length()+1))*PI+r.choice([0,1,-1,2,3])
    else: e=F(d)+u*F(r.randrange(-500,500),1000)
    if isinstance(e,F) and e.denominator==1: e=int(e)
    v=near(name,D); tan=name[0]=='t'
    k=r.random()
    if k<.6: # mixed piece
        w=val(tan,False); c=M(min(v,w),max(v,w),start_closed=r.random()<.6,end_closed=r.random()<.6) if v!=w else M(v)
    elif k<.8: c=M(v)
    else:
        w=r.uniform(-1,1); c=M(v)|M(w)
    far_=r.choice([INF,2.0**200,F(10)**70]); xx=M(e,far_,start_closed=r.random()<.5,end_closed=False)
    if r.random()<.5:
        xx=-xx; c=c if name[0]=='c' else -c
    if r.random()<.25: xx=O.from_cuts(xx.cuts)
    a=run(new,name,c,xx); b=run(old,name,c,xx)
    stats['n']+=1; stats['plw']+=any(k=='PrecisionLimitWarning' for k,_ in b[1]+a[1])
    if a[0].startswith('EXC'): stats['exc']=stats.get('exc',0)+1
    for key,i in(('diffres',0),('diffwarn',1)):
        if a[i]!=b[i]:
            stats[key]+=1
            if stats[key]<3: print(key,name,float(d),float((D-F(d))/u),float((F(e)-F(d))/u),k,[z for z,_ in a[1]],[z for z,_ in b[1]])
print('real giveup',seed,backend.name(),stats)
