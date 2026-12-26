import sys; sys.path.insert(0,sys.argv[1])
import warnings; warnings.simplefilter('ignore')
import multiinterval; print(multiinterval.__file__)
from multiinterval import *
from multiinterval.autodiff import Dual, derivative, gradient, jacobian
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D
def show(name, f):
    try: r=f(); print(name,'->',[str(q) for q in r] if isinstance(r,(tuple,list)) else r)
    except Exception as e: print(name,'!!',type(e).__name__,e)
P=[M(3),M(5)]
show('N1 y*d/da(a+b+x), true (0,1)', lambda: gradient(lambda x,y: y*gradient(lambda a,b:a+b+x,[M(1),M(2)])[0],P))
show('N2 inner is x only, n inner 3, true (0,0+..)', lambda: gradient(lambda x,y: y*(1+gradient(lambda a,b,c:x,[M(1)]*3)[2]),P))
show('N2b inner n 2', lambda: gradient(lambda x,y: y*(1+gradient(lambda a,b:x,[M(1)]*2)[0]),P))
show('N2c outer 3 inner 2', lambda: gradient(lambda x,y,z: y*(1+gradient(lambda a,b:x,[M(1)]*2)[0]),P+[M(7)]))
show('N3 inner uses values', lambda: gradient(lambda x,y: y*gradient(lambda a,b:a*b*x.value,[x.value,y.value])[0],P))
show('N4 derivative inside', lambda: gradient(lambda x,y: y*derivative(lambda a:a+x,M(1)),P))
show('N5 inner n 3 mixed', lambda: gradient(lambda x,y: y*gradient(lambda a,b,c:a+b+x,[M(1)]*3)[0],P))
def G(x,y):
    if isinstance(x,Dual):
        c=x.value; one=type(c)(O(1)) if isinstance(c,D) else type(c)(1)
        g=gradient(lambda a,b:a+b+x,[one,one])[0]
    else: g=1
    return (y*g-1, x-y*g)
show('S1 solve with inner gradient (root 1,1)', lambda: [(r.unique,*map(str,r.box)) for r in solve(G,[M(-10,10),M(-10,10)])])
def G2(x,y):
    # true system: y + x*?.. inner = d/da(a - b - 1.0*x) = 1
    if isinstance(x,Dual):
        one=D(O(1)) if isinstance(x.value,D) else O(1)
        g=gradient(lambda a,b:a-b-2*x,[one,one])[0]
    else: g=1
    return (y*g-1+0*x, x-1)
show('S2', lambda: [(r.unique,*map(str,r.box)) for r in solve(G2,[M(-10,10),M(-10,10)])])
print('--- derivative-touching')
X=[M(1,2),M(3,4)]
def t(name,ask):
    n=[0]
    def F(x,y):
        n[0]+=1
        return x*y*(2 if ask(x.derivative) else 1)
    show(name,lambda:gradient(F,X)); print('    calls',n[0])
def tr(d):
    try: return d==M(1)
    except TypeError: return False
t('isinstance M',lambda d:isinstance(d,M)); t('hasattr',lambda d:hasattr(d,'inf')); t('getattr def',lambda d:getattr(d,'is_empty',None) is None)
t('try ==',tr); t('repr',lambda d:'_Tangent' in repr(d)); t('str=="[1]"',lambda d:str(d)=='[1]')
t('in set',lambda d:d in M(0,5)); t('M==d',lambda d:M(1)==d); t('d[0]',lambda d:d[0]); t('iter',lambda d:list(d)); t('D==d',lambda d:D(M(1))==d); t('in D',lambda d:d in D(M(0,5)))
t('d is None',lambda d: d in [None,M(1)]); t('len',len)
import pickle,copy
t('pickle',lambda d:pickle.loads(pickle.dumps(d))==M(1)); t('float',float)
for m in sorted(x for x in dir(M) if not x.startswith('__')):
    a=getattr(M(0,5),m)
    if callable(a):
        T=gradient.__globals__.get('_Tangent')
        if T:
            try: r=a(T([M(1),M(0)])); print('   M.method accepts tangent:',m,repr(r)[:80])
            except (TypeError,AttributeError): pass
            except Exception as e: print('   other exc',m,type(e).__name__,e)
print('--- errors')
def st():
    n=[0]
    def F(x,y):
        n[0]+=1
        if n[0]==1: raise TypeError('transient')
        return x*y
    return F
show('transient',lambda:gradient(st(),X))
show('assert',lambda:gradient(lambda x,y:(_ for _ in ()).throw(AssertionError('a')) if not isinstance(x.derivative,M) else x,X))
for nm,F in dict(notdual=lambda x,y:'s',bool=lambda x,y:True,none=lambda x,y:None,argc=lambda x:x,own=lambda x,y:1+'a',attr=lambda x,y:x.foo,setret=lambda x,y:x.value,tang=lambda x,y:x.derivative).items():
    show('grad '+nm,lambda:gradient(F,X)); show('jac '+nm,lambda:jacobian(F,X)); show('jac1 '+nm,lambda:jacobian(lambda *a:(F(*a),),X)); show('solve '+nm,lambda:solve(F,X)); show('solve2 '+nm,lambda:solve(lambda *a:(F(*a),)*2,X))
show('solve len',lambda:solve(lambda x,y:(x,),X)); show('solve len3',lambda:solve(lambda x,y:(x,y,x),X)); show('jac empty',lambda:jacobian(lambda x,y:(),X)); show('jac gen',lambda:jacobian(lambda x,y:(i for i in (x,y)),X))
def only_dual_bad(k):
    def F(x,y):
        if isinstance(x,Dual): return k(x,y)
        return (x-y,x+y-1)
    return F
for nm,k in dict(len=lambda x,y:(x,),s=lambda x,y:('s',x),bare=lambda x,y:(Dual(M(1),M(1)),x),err=lambda x,y:x.foo,boo=lambda x,y:(True,x)).items(): show('solve dual-bad '+nm,lambda:solve(only_dual_bad(k),[M(-1,1),M(-1,1)]))
