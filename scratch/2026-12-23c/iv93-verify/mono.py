"""x inside a one-ulp..wider x': does new's answer lose points? count for old and new; ordinary and far"""
import sys,os,random,math,warnings,collections
which,mode,n=sys.argv[1],sys.argv[2],int(sys.argv[3])
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),which); sys.path.insert(0,root)
import multiinterval as mi
assert mi.__file__.startswith(root+os.sep)
warnings.simplefilter('ignore'); M=mi.MultiInterval; r=random.Random(5); c=collections.Counter(); shown=0
for i in range(n):
    name=r.choice(['sin','cos','tan'])
    if mode=='ordinary':
        a=r.uniform(-100,100); b=a+r.uniform(7000,20000); u,v=sorted((r.uniform(-1,1),r.uniform(-1,1)))
        ca=cb=r.random()<.5
    elif mode=='tight': # c's open end is the double nearest f(end)
        a=r.uniform(-100,100); b=a+r.uniform(7000,20000); u=getattr(math,name)(a); v=u+r.uniform(.01,.3); ca=cb=False
        if r.random()<.5:u,v=-v+2*u,u
    else:
        a=10**r.uniform(10,18); b=a+r.uniform(1e4,1e6)*max(1,math.ulp(a)); u,v=sorted((r.uniform(-1,1),r.uniform(-1,1))); ca=cb=False
    a2=a
    for _ in range(r.choice([1,1,2,5])): a2=math.nextafter(a2,-9e99)
    if mode!='tight' and r.random()<.5: a2=a-r.uniform(0,3)*max(1,math.ulp(a))
    f=getattr(mi,name+'_rev'); C=M(u,v,start_closed=ca,end_closed=cb)
    p,q=f(C,M(a,b)),f(C,M(a2,b)); c['n']+=1
    if not p.issubset(q):
        c['nonmonotone']+=1
        if shown<3: shown+=1; print(f'{name}_rev({C!r}, M({a!r},{b!r}))={p!r}; from {a2!r}: {q!r}')
print(which,mode,dict(c))
