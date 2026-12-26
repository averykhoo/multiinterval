import sys; sys.path.insert(0,sys.argv[1])
import warnings,random,time; warnings.simplefilter('ignore')
from fractions import Fraction as Q
from multiinterval import *
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
T=time.process_time(); out=open(f'slv_{sys.argv[1]}.txt','w')
for i in range(int(sys.argv[2])):
    if time.process_time()-T>200: break
    r=random.Random(i); n=r.choice([1,2,2,2,3])
    row=[]
    for _ in range(n):
        c=[r.choice([1,-1,2,Q(1,2),0.3]) for _ in range(n)]; g=[r.choice(['id','sin','exp','sq','abs','sqrt','inv','atan']) for _ in range(n)]; k=r.choice([0,1,Q(1,2),0.7,2]); row.append((c,g,k))
    fn=dict(id=lambda u:u,sin=lambda u:u.sin(),exp=lambda u:u.exp(),sq=lambda u:u**2,abs=abs,sqrt=lambda u:u.sqrt(),inv=lambda u:1/u,atan=lambda u:u.atan())
    F=lambda *a:[sum((ci*fn[gi](x) for ci,gi,x in zip(c,g,a)),0)-k for c,g,k in row]
    B=[M(r.choice([-3,0,-1.5]),r.choice([1,2,Q(7,2)]),start_closed=r.random()<.7) for _ in range(n)]
    try: s=repr(solve(F,B,tol=1e-6,max_steps=25))
    except Exception as e: s=type(e).__name__+str(e)
    print(i,n,s,file=out)
print('solve n',i+1)
