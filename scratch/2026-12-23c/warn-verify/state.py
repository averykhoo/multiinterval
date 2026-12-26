import warnings,threading,asyncio,contextvars,time; from load import use; use('new')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D, newton, solve
from multiinterval.applicator import WATCH, recorded
from multiinterval.errors import *
from multiinterval.autodiff import *
def und(t): return (1000+t*1e-200*1e-200).exp()
def d2(t): return derivative(lambda s:derivative(lambda z:(z*1e200).atan(),s),t)
def go(name,g):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:y=g()
        except BaseException as e:y=repr(e)[:110]
    print(name,'->',str(y)[:100],[(str(z.message)[:20],z.filename.split('/')[-1],z.lineno) for z in w],'WATCH',WATCH.get())
def boom(t): (t*1e300*1e300).exp(); und(t); raise ValueError('x')
go('boom',lambda:derivative(boom,1.0)); go('after boom',lambda:derivative(lambda t:t.sin(),1.0)); go('after und',lambda:derivative(und,1.0))
def err(g):
    with warnings.catch_warnings():
        warnings.simplefilter('error'); 
        try: return g()
        except Warning as e: return 'RAISED '+str(e)[:30],WATCH.get()
for f in (lambda:derivative(und,1.0),lambda:d2(M(1e-60)),lambda:derivative(lambda t:t.sin(),1.0)): print(err(f))
print('solver -W error',err(lambda:newton(lambda t:und(t)-t,M(-10,10),max_steps=30))[:2], err(lambda:newton(lambda t:derivative(und,t)-t,M(-10,10),max_steps=30))[:2],
  err(lambda:newton(lambda t:t-derivative(und,1.0),M(-10,10),max_steps=30)))
# threads
res={}
def th(i):
    ok=0
    for _ in range(60):
        with recorded() as s: derivative(und if i%2 else (lambda t:t.sin()),1.0)
        ok+= len(s)==(i%2)
    res[i]=ok
ts=[threading.Thread(target=th,args=(i,)) for i in range(4)];[t.start() for t in ts];[t.join() for t in ts];print('threads',res)
async def co(i):
    n=0
    for _ in range(30):
        with recorded() as s:
            derivative(und if i%2 else (lambda t:t.sin()),1.0); await asyncio.sleep(0)
        n+=len(s)
    return n
async def main(): return await asyncio.gather(*[co(i) for i in range(4)])
print('asyncio',asyncio.run(main()))
def inthread(t):
    ctx=contextvars.copy_context(); out=[]
    k=threading.Thread(target=lambda:out.append(ctx.run(lambda:und(t)))); k.start();k.join(); return out[0]
go('f in thread, copied ctx',lambda:derivative(inthread,1.0))
def inthread0(t):
    out=[];k=threading.Thread(target=lambda:out.append(und(t)));k.start();k.join();return out[0]
go('f in thread, no ctx',lambda:derivative(inthread0,1.0))
def gen():
    for _ in range(2): yield derivative(und,1.0)
g=gen(); go('gen1',lambda:next(g)); go('plain',lambda:derivative(lambda t:t.sin(),1.0)); go('gen2',lambda:next(g))
gg=(derivative(und,1.0) for _ in range(3))
go('gen inside f',lambda:derivative(lambda t:t*next(gg),1.0))
go('inner const',lambda:derivative(lambda t:t*derivative(und,1.0),1.0))
saved=[]
def keep(t): saved.append(contextvars.copy_context()); return t
derivative(keep,1.0); go('later in saved ctx',lambda:saved[0].run(lambda:derivative(und,1.0)))
go('hand Dual',lambda:und(Dual.variable(M(1.0)))); go('hand Dual product',lambda:Dual(M(1000.0),M(0.0)).exp())
go('hand Dual in',lambda:derivative(lambda t:t*Dual(M(1000.0),M(0.0)).exp().value,1.0))
go('O outer M inner',lambda:derivative(lambda t:t*O(derivative(und,M(1.0))),O(1.0)))
go('float0 trig',lambda:gradient(lambda x,y:((x-1)**2+y).tan(),[1.0,M(1.5,1.6)]))
# speed
