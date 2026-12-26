import sys; sys.path.insert(0,sys.argv[1])
import warnings,functools,gc,threading,pickle,contextlib; warnings.simplefilter('ignore')
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from multiinterval import *
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D
from multiinterval.autodiff import Dual,derivative,gradient,jacobian
calls=[0]
def show(name,f):
    calls[0]=0
    try: r=repr(f())
    except Exception as e: r=f'!! {type(e).__module__}.{type(e).__name__}: {e} ctx={type(e.__context__).__name__}'
    print(f'{name:34}', r.replace('MultiInterval.parse','')[:230],'| calls',calls[0])
X=[M(1,2),M(3,4)]; P=[M(3),M(5)]
def C(f):
    def g(*a): calls[0]+=1; return f(*a)
    return g
def sw(th,d=0):
    try: return th()
    except: return d
def fin(th):
    r=7
    try: r=th()
    finally: return r
def sup(th):
    with contextlib.suppress(Exception): return th()
    return 9
for nm,w in dict(bare=sw,fin=fin,sup=sup).items():
    show('L1 '+nm,lambda:gradient(C(lambda x,y:x*y*w(lambda:x.derivative)),X))
    show('L2 inner sw '+nm,lambda:gradient(C(lambda x,y:y*w(lambda:gradient(lambda a,b:a*b*x,P)[0])),X))
    show('L2 in-F sw '+nm,lambda:gradient(C(lambda x,y:y*gradient(lambda a,b:a*b+w(lambda:a*x),P)[0]),X))
    show('L3 mid sw '+nm,lambda:gradient(C(lambda x,y:y*gradient(lambda a,b:a*w(lambda:gradient(lambda u,v:u*x+v*a,P)[1])+b,P)[0]),X))
    show('L3 deep sw '+nm,lambda:gradient(C(lambda x,y:y*gradient(lambda a,b:a*gradient(lambda u,v:u*v+w(lambda:x*u),P)[1]+b,P)[0]),X))
    show('L3 all sw '+nm,lambda:gradient(C(lambda x,y:y*w(lambda:gradient(lambda a,b:a*w(lambda:gradient(lambda u,v:u*v+w(lambda:x*u),P)[1])+b,P)[0])),X))
    show('early ret '+nm,lambda:gradient(C(lambda x,y:x if w(lambda:x.derivative)==M(1) else y*2),X))
def rr(x,y):
    if sw(lambda:x.derivative)!=M(1): raise KeyError('z')
    return x
show('raise after swallow',lambda:gradient(C(rr),X))
def wrap(x,y):
    try: return y*gradient(lambda a,b:a*x+b,P)[0]
    except TypeError as e: raise RuntimeError('wrapped') from e
show('wrapped refusal',lambda:gradient(C(wrap),X))
show('generator',lambda:gradient(C(lambda x,y:sum((q.derivative*q for q in (x,y)),0)),X))
def lc(x,y):
    h=functools.lru_cache(None)(lambda q:q.sin()); return h(x)*h(y)*h(x)
show('lru_cache',lambda:gradient(C(lc),X))
glob=functools.lru_cache(None)(lambda q:q.exp())
show('lru global 1',lambda:gradient(C(lambda x,y:glob(x)*y),X)); show('lru global 2',lambda:gradient(C(lambda x,y:glob(x)*y),X))
show('set/dict/in',lambda:gradient(C(lambda x,y:x*y*len({x,y})*(1 if x in [y,x] else 2)),X))
show('any-hasattr',lambda:gradient(C(lambda x,y:x*y*(2 if hasattr(x,'derivative') else 1)),X))
with ThreadPoolExecutor(4) as ex:
    show('F threads',lambda:gradient(C(lambda x,y:sum(ex.map(lambda q:q.sin()*x,[x,y,x]),0)),X))
    show('F threads read',lambda:gradient(C(lambda x,y:sum(ex.map(lambda q:q*q.derivative,[x,y,x]),0)),X))
    show('F threads swallow',lambda:gradient(C(lambda x,y:x*y*ex.submit(lambda:sw(lambda:x.derivative)).result()),X))
    show('par gradients',lambda:set(map(repr,ex.map(lambda i:gradient(lambda x,y:y*gradient(lambda a,b:a+b+x,P)[0]*x,X),range(40)))))
print('--- kept')
def keep(xs,f=lambda x,y:x*y):
    k=[]; gradient(lambda x,y:k.append((x,y)) or f(x,y),xs); return k
k1=keep(X); k2=keep(P); a=k1[0]; b=k2[0]
show('kept same pass',lambda:(a[0]*a[1]).derivative)
show('kept two passes mult',lambda:(a[0]*b[0]).derivative)
show('kept two in gradient',lambda:gradient(C(lambda x,y:x*a[0]*b[0]+y),X))
show('kept one in gradient',lambda:gradient(C(lambda x,y:x*a[0]+y),X))
show('kept returned',lambda:jacobian(C(lambda x,y:(a[0],a[1],x)),X))
show('kept in derivative',lambda:derivative(lambda t:t*a[0],M(2)))
show('kept two in derivative',lambda:derivative(lambda t:t*a[0]*b[1],M(2)))
show('kept two pow/sub/div',lambda:(a[0]**b[0]-a[1]/b[1]))
show('kept last',lambda:k1[-1][0].derivative)
show('kept list len',lambda:len(k1))
show('kept pickle',lambda:pickle.loads(pickle.dumps(a[0])))
kd=[]
def GS(x,y):
    if isinstance(x,Dual): kd.append(x)
    r=(x*x+y*y-1,x-y)
    return r if not isinstance(x,Dual) or len(kd)<2 else (r[0]+0*kd[0],r[1])
show('solve w kept',lambda:solve(GS,[M(-10,10)]*2))
cache={}
def GC(x,y):
    def h(q,n,f):
        if not isinstance(q,Dual): return f(q)
        k=(n,q.value); 
        if k not in cache: cache[k]=f(q)
        return cache[k]
    return (h(x,0,lambda q:q**2)+h(y,1,lambda q:q**2)-1,h(x,2,lambda q:q+0)-h(y,3,lambda q:q+0))
show('solve value-keyed cache',lambda:solve(GC,[M(-10,10)]*2))
memo={}
def mm(x,y):
    def h(q):
        if q.value not in memo: memo[q.value]=q.exp()
        return memo[q.value]
    return h(x)*h(y)
show('grad value cache A',lambda:gradient(C(mm),[M(1),M(2)])); show('grad value cache B',lambda:gradient(C(mm),[M(5),M(3)])); show('grad value cache A,B mix',lambda:gradient(C(mm),[M(1),M(3)]))
eS=[]
def ek(x,y):
    try: x.derivative
    except TypeError as e: eS.append(e)
    return x*y
show('stash exc then',lambda:gradient(C(ek),X)); print('   stashed',[ (type(e).__name__,str(e)) for e in eS])
print('--- nesting others')
show('derivative in grad',lambda:gradient(C(lambda x,y:y*derivative(lambda t:t*t*x,3)),P))
show('grad in derivative',lambda:derivative(C(lambda x:x*gradient(lambda a,b:a*b*x,P)[0]),M(2)))
show('grad in grad in deriv',lambda:derivative(C(lambda x:x*gradient(lambda a,b:a*gradient(lambda u,v:u*b+x*v,P)[1],P)[0]),M(2)))
show('newton in grad',lambda:gradient(C(lambda x,y:y*newton(lambda t:t*t-2,M(0,2))[0].interval),P))
show('newton r in grad',lambda:gradient(C(lambda x,y:y*list(newton(lambda t:t*t-2,M(0,2)))[0][0]),P))
show('newton closure x',lambda:gradient(C(lambda x,y:y*list(newton(lambda t:t*t-x,M(0,3)))[0][0]),P))
show('solve in grad',lambda:gradient(C(lambda x,y:y*solve(lambda s,t:(s*s+t-1,s-t),[M(0,1)]*2)[0].box[0]),P))
show('solve closure x',lambda:gradient(C(lambda x,y:y*solve(lambda s,t:(s*s+t-x,s-t),[M(0,3)]*2)[0].box[0]),P))
show('solve closure x swallow',lambda:gradient(C(lambda x,y:y*sw(lambda:solve(lambda s,t:(s*s+t-x,s-t),[M(0,3)]*2)[0].box[0],5)),P))
def gn(t):
    return t*t-2+0*(gradient(lambda a,b:a*b*t,[(t.value if isinstance(t,Dual) else t)*0+1]*2)[0] if isinstance(t,Dual) else 0)
show('grad in newton',lambda:newton(gn,M(0,2)))
print('--- numpy')
A=np.array([[1,2],[3,0.5]])
show('A@v',lambda:jacobian(C(lambda *v:tuple(A@np.array(v,dtype=object))),X))
show('np.sin arr',lambda:jacobian(C(lambda *v:list(np.sin(np.array(v,dtype=object))*np.float32(2))),X))
show('np.array auto',lambda:jacobian(C(lambda *v:list(np.array(v)**2/np.int64(3))),X))
show('arr*x',lambda:gradient(C(lambda x,y:(np.array([1.5,2])*x).sum()+np.float64(2)*y),X))
show('arr==arr',lambda:gradient(C(lambda x,y:x*y*int((np.array([x,y],dtype=object)==np.array([x,x],dtype=object)).sum())),[M(1),M(1)]))
show('np.sum/prod/dot',lambda:gradient(C(lambda x,y:np.sum([x,y])+np.prod([x,y])+np.dot([x,y],[y,2])),X))
show('0-d',lambda:gradient(C(lambda x,y:np.array(2.0)*x+y),X))
show('arr const left deriv',lambda:gradient(C(lambda x,y:Dual(x.value,np.float64(2)*x.derivative)),X))
show('np ret scalars',lambda:jacobian(C(lambda x,y:(np.float64(3),np.int64(1),x)),X))
show('mixed kinds',lambda:gradient(C(lambda x,y:x*y),[M(1,2),O(3,4)])); show('dec bare const',lambda:gradient(C(lambda x,y:x+M(1)),[D(M(1,2)),3]))
import logging,io
h=io.StringIO(); lg=logging.getLogger('q'); lg.addHandler(logging.StreamHandler(h)); lg.propagate=False; lg.setLevel(20)
se=sys.stderr; sys.stderr=io.StringIO(); show('logging %s',lambda:gradient(C(lambda x,y:lg.info('x %s',x) or x*y),X)); err=sys.stderr.getvalue(); sys.stderr=se
print('   log lines',h.getvalue().count('\n'),'stderr noise lines',err.count('\n'),'Pass' in err)
print('--- call counts')
def nest(n,depth,use,read):
    cnt=[0]
    def lev(d,outer):
        def f(*a):
            cnt[0]+=1
            env=outer+[a]
            r=a[0]*a[1]
            if use=='all':
                for o in outer: r=r+o[0]*a[0]
            if use=='prev' and outer: r=r+outer[-1][0]*a[0]
            if d: r=r*sw2(lambda:gradient(lev(d-1,env),[M(i+1) for i in range(n)])[0]) if d else r
            if read: a[0].derivative
            return r
        return f
    sw2=(lambda t:sw(t,1)) if use=='swall' or read==2 else (lambda t:t())
    try: gradient(lev(depth-1,[]),[M(i+1) for i in range(n)])
    except Exception as e: return type(e).__name__
    return cnt[0]
for n in (2,3):
  for d in (3,4):
    print(n,d,{(u,r):nest(n,d,u,r) for u in('none','prev','all') for r in (0,1,2)})
