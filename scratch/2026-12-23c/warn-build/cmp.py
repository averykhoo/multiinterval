import sys, warnings, math, random, collections, time
sys.path.insert(0, sys.argv[1])
import multiinterval as m
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as Dec
from multiinterval import derivative, gradient, jacobian, newton, solve
F = {
 'sqrt':lambda x:x.sqrt(),'cbrt':lambda x:x.cbrt(),'root4':lambda x:x.rootn(4),'root5':lambda x:x.rootn(5),'rootm2':lambda x:x.rootn(-2),'rootm3':lambda x:x.rootn(-3),
 'exp':lambda x:x.exp(),'expm1':lambda x:x.expm1(),'exp2':lambda x:x.exp2(),'exp10':lambda x:x.exp10(),'log':lambda x:x.log(),'log2':lambda x:x.log2(),'log10':lambda x:x.log10(),'log1p':lambda x:x.log1p(),
 'abs':abs,'recip':lambda x:1/x,'pow2':lambda x:x**2,'pow3':lambda x:x**3,'powm2':lambda x:x**-2,'pow15':lambda x:x**1.5,'pow05':lambda x:x**0.5,'rpow':lambda x:2**x,'xx':lambda x:x**x,'pow1':lambda x:x**1.0,'powv':lambda x:x**(x*0+1),
 'poly':lambda x:x*x*x-2*x+1,'quot':lambda x:(x+1)/(x*x+1),'sincos':lambda x:x.sin()*x.cos(),'gauss':lambda x:(-x*x/2).exp(),'logistic':lambda x:1/(1+(-x).exp()),'zero_mix':lambda x:(x*0+2).exp()+x*0.0,
 'constexp':lambda x:(x*0+1000).exp()+x, 'xexp0':lambda x:x*0+x.exp(), 'sq_sqrt':lambda x:(x*x).sqrt(), 'x_x':lambda x:(x-x).exp(),
}
for n in 'sin cos tan cot sec csc asin acos atan acot sinh cosh tanh coth sech csch asinh acosh atanh acoth'.split():
    F[n] = (lambda n: lambda x: getattr(x, n)())(n)
def dn(f,x,n):
    for _ in range(n): f=(lambda g:lambda a:derivative(g,a))(f)
    return f(x)
pts=[0,0.0,1,1.0,-1,-1.0,0.5,-0.5,2.0,3.0,10.0,-10.0,100.0,700.0,1000.0,-1000.0,1e-8,1e8,1e-300,1e300,(0.0,1.0),(-1.0,1.0),(1.0,2.0),(-2.0,3.0),(0.5,0.75),(0,1),(1,2),(1.0,math.inf),(-math.inf,math.inf),math.inf,1e-60,1e160,(-1e200,1e200)]
out=[]
def run(tag,go):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: r=go(); r=repr(r)
        except Exception as e: r=type(e).__name__
    ws=sorted((x.category.__name__,str(x.message)) for x in w)
    out.append((tag,r,ws))
t0=time.time()
for name,f in F.items():
    for p in pts:
        for cls in (M,O,'D'):
            x=cls(*p) if (cls!='D' and isinstance(p,tuple)) else cls(p) if cls!='D' else Dec(M(*p) if isinstance(p,tuple) else M(p))
            for n in (1,2,3):
                if (cls!=M and (n==3 or pts.index(p)%3)) or (n==3 and pts.index(p)%2): continue
                run((name,str(p),str(cls),n),lambda:dn(f,x,n))
G=[lambda x,y:x*y.sin(),lambda x,y:x.exp()+y,lambda x,y:(x*1000.0).exp()+y,lambda x,y:x/y,lambda x,y:x**y,lambda x,y:(x*x+y*y).sqrt()]
for i,g in enumerate(G):
    for a in (0.0,1.0,-1.0,3,1000.0,(0.0,1.0)):
        for b in (0.0,1.0,2.0,1000.0):
            x=M(*a) if isinstance(a,tuple) else M(a)
            run(('grad',i,str(a),b),lambda:gradient(g,[x,M(b)]))
            run(('jac',i,str(a),b),lambda:jacobian(lambda u,v:(g(u,v),u*v),[x,M(b)]))
for i,f in enumerate([lambda t:t*t-2,lambda t:t.exp()-3,lambda t:t.sin(),lambda t:(t*1000.0).exp()-2,lambda t:derivative(lambda u:u.atan()*u,t),lambda t:t*1e200*1e-200*t-1,lambda t:(t*1e-200*1e-200+1000).exp()-t,lambda t:(t*1e200).atan()]):
    for C in (M,O):
        run(('newton',i,C.__name__),lambda:newton(f,C(-10,10),max_steps=200))
run('solve',lambda:solve(lambda x,y:(x*x+y*y-1,x-y),[M(-2,2),M(-2,2)],max_steps=200))
import pickle
pickle.dump(out,open(sys.argv[2],'wb'))
print(len(out),round(time.time()-t0,1))
