import warnings,random,collections,time,math; from load import use; use('new')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import *
def nth(f,n):
    for _ in range(n): f=(lambda g:lambda t:derivative(g,t))(f)
    return f
def run(g):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:y=g()
        except Exception as e:y=repr(e)[:90]
    return y,[str(z.message)[:14] for z in w if str(z.message).startswith(('a derivative that','a nested der'))],len(w)
def go(n,g): y,o,k=run(g); print(n,'->',str(y)[:110],o,k)
U=lambda t:t*1e-200*1e-200
for n,g in {
 'hand sqrt':lambda:(Dual.variable(M(0.0))**2+M(0.0,1.0)).sqrt(),
 'grad x/(2+U(y))':lambda:gradient(lambda x,y:(1000+x/(2+U(y))).exp(),[1.0,1.0]),
 'grad (2+U(y))/x':lambda:gradient(lambda x,y:(1000+(2+U(y))/x).exp(),[1.0,1.0]),
 'grad x*(2+U(y))':lambda:gradient(lambda x,y:(1000+x*(2+U(y))).exp(),[1.0,1.0]),
 'grad (2+U(y))*x':lambda:gradient(lambda x,y:(1000+(2+U(y))*x).exp(),[1.0,1.0]),
 'grad x**(2+U(y))':lambda:gradient(lambda x,y:(1000+x**(2+U(y))).exp(),[2.0,1.0]),
 'grad (2+U(y))**x':lambda:gradient(lambda x,y:(1000+(2+U(y))**x).exp(),[2.0,1.0]),
 '1e200**(2+U)':lambda:derivative(lambda t:1e200**(2+U(t)),1.0),
 '(1e200+U)**2':lambda:derivative(lambda t:(1e200+U(t))**2.5,1.0),
 '(1e200+U)**3':lambda:derivative(lambda t:(1e200+U(t))**3,1.0),
 'sinh':lambda:derivative(lambda t:(1000+U(t)).sinh(),1.0),'cosh':lambda:derivative(lambda t:(1000+U(t)).cosh(),1.0),'exp2':lambda:derivative(lambda t:(2000+U(t)).exp2(),1.0),
 "atan(1/t)''":lambda:nth(lambda t:(1/t).atan(),2)(M(1e-200)),
 "atan(t**2.5) 1e150 ''":lambda:nth(lambda t:(t**2.5).atan(),2)(M(1e150)),
 "log(t**2.5) 1e150 ''":lambda:nth(lambda t:(t**2.5).log(),2)(M(1e150)),
 "log(t**400.) 10 ''":lambda:nth(lambda t:(t**400.0).log(),2)(M(10.)),
 "(t**1000.0)'' [1.5,10]":lambda:nth(lambda t:t**1000.0,2)(M(1.5,10.)),
 "(t**1000)'' [1.5,10]":lambda:nth(lambda t:t**1000,2)(M(1.5,10.)),
 "1/t'' 1e-200":lambda:nth(lambda t:1/t,2)(M(1e-200)),"1/t'' [1e-100,1]":lambda:nth(lambda t:1/t,2)(M(1e-100,1.)),"1/t'' [1e-110,1]":lambda:nth(lambda t:1/t,2)(M(1e-110,1.)),
 }.items(): go(n,g)
import mpmath as mp
r=random.Random(77);c=collections.Counter();ex=[]
UN='exp log tan cot sec csc atan sin cos sqrt tanh sinh cosh asinh exp2 exp10 expm1 cbrt log1p asin acosh atanh coth csch sech'.split()
EXP=set('exp sinh cosh exp2 exp10 expm1'.split())
OPS={'inv':lambda t:1/t,'invsh':lambda t:1/(t-1.3),'inv2':lambda t:t**-2,'p15':lambda t:t**1.5,'p7':lambda t:t**7,'pt':lambda t:t**t,'prod':lambda t:t*t.sin(),'rat':lambda t:(t+1)/(t*t-2),'r3':lambda t:t.rootn(-3),'2t':lambda t:2**t,'neg':lambda t:-t*3}
def app(n,t): return OPS[n](t) if n in OPS else getattr(t,n)()
names=UN+list(OPS); t0=time.time()
while time.time()-t0<70:
    n1,n2=r.choice(names),r.choice(names); a=r.choice([r.uniform(-6,6),r.uniform(1e-9,1e-3)]); x=r.choice([M(a),M(a,a+r.choice([1e-6,.1,1,3])),M(0.0,1.0,start_closed=False)]); n=r.choice([1,2,2,3]); k=r.choice([1,.5,-2.5])
    f=lambda t:app(n2,app(n1,t*k)+.5)
    kind='pt' if x.inf==x.sup else 'iv'; c[kind]+=1
    y,o,_=run(lambda:nth(f,n)(x)); o2=run(lambda:gradient(lambda p,q:f(p)*q+p,[x,.5]))[1]
    if o or o2:
        e=bool({n1,n2}&(EXP|{'2t','pt'})); c[kind+(' FLAG exp' if e else ' FLAG NOexp')+(' grad' if o2 else '')]+=1
        # real overflow? the largest finite magnitude of f'' on dense samples, high precision by log scale of the inner
        big=O(x.inf,x.sup); ex.append((e,n1,n2,k,str(x),n,str(y)[:60]))
print(dict(c)); 
for e in [e for e in ex if not e[0]][:12]+[e for e in ex if e[0]][:25]: print(e)
