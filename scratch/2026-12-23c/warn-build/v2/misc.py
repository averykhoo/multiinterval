import warnings; from load import use; use('new')
from multiinterval import MultiInterval as M
from multiinterval.autodiff import *
def nth(f,n):
    for _ in range(n): f=(lambda g:lambda t:derivative(g,t))(f)
    return f
def go(name,g):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:y=g()
        except Exception as e:y=repr(e)[:90]
    print(name,'->',str(y)[:90],[str(z.message)[:45] for z in w])
go("t*log(t*1e200) at 1e200, true 923",lambda:derivative(lambda t:t*(t*1e200).log(),1e200))
go("log(t*1e200) at 1e200, true 1e-200",lambda:derivative(lambda t:(t*1e200).log(),1e200))
go("pow [1,10]**1000 2nd",lambda:nth(lambda t:t**1000.0,2)(M(1.,10.)))
go("pow [1.5,10]**1000 2nd",lambda:nth(lambda t:t**1000.0,2)(M(1.5,10.)))
go("atan(t**400) [1,10] 2nd",lambda:nth(lambda t:(t**400.0).atan(),2)(M(1.,10.)))
go("atan(t**400) [1.5,10] 2nd",lambda:nth(lambda t:(t**400.0).atan(),2)(M(1.5,10.)))
go("atan(1/t) at 1e-310 2nd, true 2e-310",lambda:nth(lambda t:(1/t).atan(),2)(M(1e-310)))
go("atan(1/t) at 1e-310 3rd, true 2",lambda:nth(lambda t:(1/t).atan(),3)(M(1e-310)))
go("atan(1/t) at 1e-200 2nd",lambda:nth(lambda t:(1/t).atan(),2)(M(1e-200)))
go("exp zero via pow",lambda:derivative(lambda t:(1+t*1e-200*1e-200)*0+1e200**(2+t*1e-200*1e-200),1.0))
go("(10+u)**400, u underflowed, base int",lambda:derivative(lambda t:(M(1.0,10.0)+t*1e-200*1e-200)**400.0,1.0))
go("sinh",lambda:derivative(lambda t:(1000+t*1e-200*1e-200).sinh(),1.0))
go("cosh",lambda:derivative(lambda t:(1000+t*1e-200*1e-200).cosh(),1.0))
go("exp2",lambda:derivative(lambda t:(2000+t*1e-200*1e-200).exp2(),1.0))
go("product",lambda:derivative(lambda t:(t*1e-200*1e-200)*M(1000.0).exp(),1.0))
go("product2",lambda:derivative(lambda t:(t*1e-200*1e-200)*(t*1000.0).exp(),1.0))
go("quot",lambda:derivative(lambda t:(t*1e-200*1e-200)/M(1e-320),1.0))
go("nested und",lambda:nth(lambda t:(1000+t*1e-200*1e-200).exp(),2)(M(1.)))
# ordinary sweep
import random,collections
r=random.Random(5);c=collections.Counter();ex=[]
UN='exp log tan cot sec csc atan sin cos sqrt tanh sinh cosh asinh exp2 cbrt'.split()
import time;t0=time.time()
while time.time()-t0<50:
    n1,n2=r.choice(UN),r.choice(UN); a=r.uniform(-6,6); x=M(a) if r.random()<.5 else M(a,a+r.choice([.1,1,3])); n=r.choice([1,2,2,3])
    k=r.choice([1,1,2.5])
    f=lambda t:getattr(getattr(t*k,n1)()+ .5,n2)()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        nth(f,n)(x); 
        gradient(lambda p,q:f(p)*q+p,[x,.5])
    kind='pt' if x.inf==x.sup else 'iv'
    c[kind]+=1
    m=[str(z.message)[:14] for z in w if str(z.message).startswith(('a derivative that','a nested der'))]
    if m: 
        trig=bool({n1,n2}&set('tan cot sec csc'.split())); c[kind+(' trig ' if trig else ' other ')+m[0]]+=1
        if not trig and not ({n1,n2}&set('exp sinh cosh exp2'.split())): ex.append((n1,n2,k,str(x),n))
print(dict(c)); print(ex)
