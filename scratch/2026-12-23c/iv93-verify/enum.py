from lib2 import *
import gmpy2
r=random.Random(9);c=collections.Counter()
gmpy2.get_context().precision=300
for mode in('ordinary','tight'):
  for i in range(3000):
    n=r.choice(['sin','cos','tan']);a=r.uniform(-100,100);b=a+r.uniform(1,30)
    if mode=='ordinary':u,v=sorted((r.uniform(-1,1),r.uniform(-1,1)))
    else:u=getattr(math,n)(a);v=u+r.uniform(.01,.3)
    f=getattr(gmpy2,n)(gmpy2.mpfr(a))
    if not u<f<v: continue
    c[mode+' solving']+=1; y=getattr(mi,n+'_rev')(M(u,v,start_closed=False,end_closed=False),M(a,b))
    c[mode+' missing']+=not M(a).issubset(y)
print(which,dict(c))
