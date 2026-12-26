import sys,os,random,math,warnings,collections
from fractions import Fraction as F
which=sys.argv[1]
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),which); sys.path.insert(0,root)
import multiinterval as mi
assert mi.__file__.startswith(root+os.sep)
warnings.simplefilter('ignore'); M=mi.MultiInterval; r=random.Random(7); c=collections.Counter(); sh=0
# mixed c, tight, larger x
for i in range(700):
    name=r.choice(['sin','cos','tan']); a=r.uniform(-100,100); b=a+r.uniform(7000,20000); u=getattr(math,name)(a)
    C=M(u,F(u)+F(r.randint(1,30),100),start_closed=False,end_closed=False); f=getattr(mi,name+'_rev')
    c['mixed n']+=1; c['mixed c nonmono']+=not f(C,M(a,b)).issubset(f(C,M(math.nextafter(a,-9e99),b)))
# forward
for mode in('uniform','ties'):
  for i in range(60000):
    n=r.choice(['sin','cos'])
    a=r.uniform(-7,7) if mode=='uniform' else r.randint(-6,6)*math.pi/2+r.randint(-3,3)*1e-16
    if mode=='uniform': b=a+r.uniform(0,6.2)
    else: b=r.randint(-6,6)*math.pi/2+r.randint(-3,3)*1e-16
    if a>b:a,b=b,a
    if a==b: continue
    x=M(a,b,start_closed=r.random()<.5,end_closed=r.random()<.5)
    a2,b2=(math.nextafter(a,-99),b) if r.random()<.5 else (a,math.nextafter(b,99))
    y=M(a2,b2,start_closed=(a2!=a and r.random()<.5) or x.contains(a) if hasattr(x,'contains') else a in x,end_closed=(b2!=b and r.random()<.5) or b in x)
    if not x.issubset(y): continue
    p,q=getattr(x,n)(),getattr(y,n)(); c[mode+' n']+=1
    if not p.issubset(q):
        c[mode+' nonmono']+=1
print(which,dict(c))
