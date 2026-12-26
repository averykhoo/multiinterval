# usage: cmp.py old|new seed n out ; prints one line per case: result repr, exc; and warnings multiset
import signal, sys, random, warnings, json, math
from load import use; use(sys.argv[1])
import numpy as np
from fractions import Fraction
from multiinterval import *
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D
from multiinterval.autodiff import derivative, gradient, jacobian, Dual
r=random.Random(int(sys.argv[2])); N=int(sys.argv[3])
UN='exp expm1 exp2 exp10 log log2 log10 log1p sin cos tan cot sec csc asin acos atan acot sinh cosh tanh coth sech csch asinh acosh atanh acoth sqrt cbrt'.split()
def num():
    k=r.random()
    if k<.25: return r.choice([0,1,-1,2,-3,1000,Fraction(1,3),0.0,1.0,-1.0,.5])
    if k<.6: return r.choice([-1,1])*r.uniform(.1,5)
    if k<.8: return r.choice([-1,1])*10**r.uniform(-20,20)
    return r.choice([-1,1])*10**r.uniform(-307,307)
def tree(d,nv):
    if d==0 or r.random()<.1:
        if r.random()<.65: return ('v',r.randrange(nv))
        return ('c',num())
    k=r.random()
    if k<.45: return ('u',r.choice(UN),tree(d-1,nv))
    if k<.5: return ('n',r.choice([2,3,-1,-3,4,.5,1.5,-2.5]),tree(d-1,nv))
    if k<.55: return ('r',r.choice([2,3,-1,-3,4]),tree(d-1,nv))
    if k<.6: return ('a',tree(d-1,nv))
    if k<.65: return ('np',r.choice(['exp','sin','sqrt','negative','square']),tree(d-1,nv))
    return (r.choice(['+','-','*','/','*','**']),tree(d-1,nv),tree(d-1,nv))
def ev(t,v):
    k=t[0]
    if k=='v': return v[t[1]]
    if k=='c': return t[1]
    if k=='u':
        x=ev(t[2],v); 
        if not hasattr(x,t[1]): x=M(x)
        return getattr(x,t[1])()
    if k=='n': return ev(t[2],v)**t[1]
    if k=='r':
        x=ev(t[2],v)
        if not hasattr(x,'rootn'): x=M(x)
        return x.rootn(t[1])
    if k=='a': return abs(ev(t[1],v))
    if k=='np':
        x=ev(t[2],v); return getattr(np,t[1])(x)
    a,b=ev(t[1],v),ev(t[2],v)
    return a+b if k=='+' else a-b if k=='-' else a*b if k=='*' else a/b if k=='/' else a**b
def box():
    c=r.choice([M,M,M,O]); a=num()
    if r.random()<.15: a=r.choice([math.inf,-math.inf,0.0])
    k=r.random()
    if k<.5: x=c(a)
    elif k<.8:
        b=num(); x=c(min(a,b),max(a,b)) if a!=b else c(a)
    elif k<.9: x=c(a)|c(num())
    else: x=c(a)
    return D(x) if r.random()<.2 else x
def show(x):
    if isinstance(x,Dual): return 'Dual(%s;%s)'%(show(x.value),show(x.derivative))
    if isinstance(x,(list,tuple)): return '[%s]'%','.join(map(show,x))
    if isinstance(x,np.ndarray): return 'arr'+show(list(x.ravel()))
    if isinstance(x,D): return 'D(%s,%s)'%(show(x.interval),x.decoration)
    if hasattr(x,'cuts'): return type(x).__name__+str([(type(c.value).__name__,repr(c)) for c in x.cuts])
    return type(x).__name__+repr(x)
def nth(f,n):
    for _ in range(n): f=(lambda g:lambda t:derivative(g,t))(f)
    return f
class TO(BaseException): pass
def _al(*a): raise TO
signal.signal(signal.SIGALRM,_al)
out=open(sys.argv[4],'w')
sys.set_int_max_str_digits(0)
for i in range(N):
    nv=r.choice([1,1,2,3]); t=tree(r.choice([1,2,2,3]),nv); xs=[box() for _ in range(nv)]
    if len({(isinstance(x,D),type(x)) for x in xs})>1 and r.random()<.9: xs=[xs[0]]*nv
    mode=r.choice(['d1','d2','d3','grad','jac','dgrad','dual','value','arr','num'])
    f=lambda *v: ev(t,v)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        signal.setitimer(signal.ITIMER_REAL,1.0)
        try:
            if mode[0]=='d' and mode[1:].isdigit(): y=nth(lambda x:f(*([x]*nv)),int(mode[1]))(xs[0])
            elif mode=='grad': y=gradient(f,xs)
            elif mode=='jac': y=jacobian(lambda *v:[f(*v),f(*v)*2],xs)
            elif mode=='dgrad': y=derivative(lambda x:gradient(f,[x]+xs[1:])[-1],xs[0])
            elif mode=='dual': y=f(*[Dual.variable(x) for x in xs])
            elif mode=='value': y=f(*xs)
            elif mode=='num': y=derivative(lambda x:f(*([x]*nv)),num())
            else:
                a=np.empty(2,object); a[0]=Dual.variable(xs[0]); a[1]=Dual.constant(xs[0]) ; y=(a*2+a).tolist()+[f(*([z]*nv)) for z in a]
            s=show(y)
        except TO: s='TIMEOUT'
        except Exception as e: s='EXC %s %s'%(type(e).__name__,str(e)[:150])
    signal.setitimer(signal.ITIMER_REAL,0)
    if s=='TIMEOUT': w=[]
    out.write(json.dumps([mode,s,sorted([type(z.message).__name__,str(z.message),z.filename.split('/')[-1],z.lineno] for z in w),repr(t),repr(xs)])+'\n')
