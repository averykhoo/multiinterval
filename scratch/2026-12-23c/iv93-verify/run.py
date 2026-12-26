"""run.py old|new kind seed n secs -> out file: repr + warnings per case (cases depend on seed only)"""
import sys,os,random,math,warnings,pickle,time
from fractions import Fraction as F
which,kind,seed,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),which); sys.path.insert(0,root)
import multiinterval as mi
assert mi.__file__.startswith(root+os.sep),mi.__file__
M,O=mi.MultiInterval,mi.OutwardMultiInterval
from multiinterval import kernel
r=random.Random(seed)
def fl():
    q=r.random()
    if q<.35:
        v=r.randint(-8,8)*math.pi/2
        for _ in range(r.randint(0,3)): v=math.nextafter(v,r.choice([-9e9,9e9]))
        return v
    if q<.5: return r.uniform(-7,7)
    if q<.6: return r.choice([-1,1])*10**r.uniform(-320,-3)
    if q<.7: return r.randint(-10**6,10**6)*math.pi/2
    if q<.85: return r.choice([-1,1])*10**r.uniform(3,308)
    if q<.9: return float(r.randint(-7,7))
    return r.choice([0.0,-0.0,1.0,-1.0,5e-324,sys.float_info.max])
def ex(v):
    return F(v)+r.choice([0,0,F(1,10**30),F(-1,3)]) if r.random()<.6 else r.randint(-7,7)
def piece(a,b,ca,cb):
    if a>b:a,b=b,a
    if a==b: ca=cb=True
    return (a,b,ca,cb)
def mk(C,ps):
    out=C()
    for a,b,ca,cb in ps: out=out|C(a,b,start_closed=ca,end_closed=cb)
    return out
rb=lambda p=.5:r.random()<p
def typ(style,v):
    if style=='float' or math.isinf(v): return v
    if style=='exact': return ex(v)
    return v if rb() else ex(v)
def cval():
    q=r.random()
    if q<.12: return r.choice([-1.0,1.0,0.0])
    if q<.25: return r.choice([-1,1])*10**r.uniform(-300,-1)
    if q<.3: return r.choice([-1,1])*(1-10**r.uniform(-16,-2))
    return r.uniform(-1.05,1.05)
def cset(style,x,name):
    ps=[]
    for _ in range(r.choice([1,1,1,2,3])):
        a=cval()
        if rb(.5): # near f(end of x)
            e=r.choice(x)[r.randint(0,1)]
            if not math.isinf(e): 
                import gmpy2
                with gmpy2.context(precision=2000): a=float(getattr(gmpy2,name)(gmpy2.mpfr(e)if isinstance(e,float) else gmpy2.mpfr(gmpy2.mpq(e))))
                for _ in range(r.choice([0,0,0,1,2])): a=math.nextafter(a,r.choice([-9,9]))
        b=r.choice([cval(),a+r.uniform(-.1,.1),math.nextafter(a,9)])
        if rb(.04): b=r.choice([math.inf,-math.inf])
        ps.append(piece(typ(style,a),typ(style,b),rb(.3),rb(.3)))
    return ps
def xset(style):
    ps=[]
    for _ in range(r.choice([1,1,1,2])):
        q=r.random()
        if q<.45:
            a=r.choice([-1,1])*10**r.uniform(4,18 if rb(.7) else 308); w=r.choice([0,1,2,30,10**4,10**7,10**15])
            b=a+w*max(math.ulp(a),r.choice([math.ulp(a),1.0])) if w else a
        elif q<.8:
            a=fl(); b=a+r.choice([-1,1])*r.uniform(7000,60000)
        elif q<.9: a=fl(); b=r.choice([math.inf,-math.inf])
        else: a,b=fl(),fl()
        if math.isinf(b) and rb(0): pass
        ps.append(piece(typ(style,a),typ(style,b),rb(.75),rb(.75)))
    return ps
out=[];t0=time.time()
for i in range(n):
    outward=rb(.15); C=O if outward else M
    if kind=='fwd':
        style=r.choice(['float']*4+['exact','mixed'])
        name=r.choice(['cos','sin']*3+['tan','sec','csc','cot'])
        ps=[]
        for _ in range(r.choice([1,1,1,2])):
            a=fl(); b=r.choice([fl(),a+r.uniform(-7,7),-a,a+2*math.pi*r.choice([1,-1]),math.nextafter(a,9e99),math.pi*r.randint(-3,3)-a, math.inf if rb(.1) else a+1])
            ps.append(piece(typ(style,a),typ(style,b),rb(),rb()))
        args=(ps,); x=mk(C,ps); f=lambda:getattr(x,name)()
    else:
        cs,xs=r.choice([('float','float')]*5+[('exact','exact'),('mixed','mixed'),('float','exact'),('exact','float'),('float','mixed'),('mixed','float')])
        style=(cs,xs)
        base=r.choice(['sin','cos','tan']); name=base+'_rev'
        xp=xset(xs); cp=cset(cs,xp,base) if rb(.98) else []
        args=(cp,xp); c,x=mk(C,cp),mk(C,xp); f=lambda:getattr(mi,name)(c,x)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: v=f(); res=[(type(p[0]).__name__,type(p[2]).__name__)+tuple(p) for p in kernel.pieces(v.cuts)]; rr=repr(v)
        except Exception as e: res=None; rr=repr(e)
    out.append((name,outward,style,args,res,rr,[str(q.message) for q in w]))
pickle.dump(out,open(f'{os.path.dirname(root)}/{which}-{kind}-{seed}.pkl','wb'))
print(which,kind,seed,n,round(time.time()-t0,1))
