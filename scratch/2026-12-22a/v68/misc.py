from common import *
# reflected/scalars/divmod + closed-reading promise + decorations
r=random.Random(5); import time; import tight
from multiinterval.decorated import *
import multiinterval.decorated as D
t0=time.time(); n=bad=flagonly=0; dec=[c for c in vars(D).values() if isinstance(c,type) and 'Decorated' in c.__name__]; print(dec)
def closed(c): return K.normalize([K.piece(a,b) for a,_,b,_ in K.pieces(c)])
while time.time()-t0<50:
    a=gen(r,r.choice('mef'));s=tight.val(r,r.choice('ef'))
    if not a: continue
    A=M._wrap(a)
    for g,h in((lambda:A%s,lambda:N.mod(a,M(s).cuts)),(lambda:s%A,lambda:N.mod(M(s).cuts,a)),(lambda:divmod(A,s)[1],lambda:N.mod(a,M(s).cuts)),(lambda:divmod(s,A)[1],lambda:N.mod(M(s).cuts,a))):
        assert typed(g().cuts)==typed(h())
    b=gen(r,'m')
    if not b or not ops.mixed(a,b): continue
    n+=1; res=N.mod(a,b); old=Old.mod(a,b); cl=closed(res)
    Y=pts(r,b); Y=r.sample(Y,min(12,len(Y)))
    for _,x in pts(r,a)[:40]:
        for _,y in Y:
            if abs(x)==INF or abs(y)==INF or y==0: continue
            v=F(x)%F(y); f=fl(v)
            if not(K.contains_point(cl,v) or K.contains_point(cl,f)): bad+=1; print('PROMISE BROKEN',a,b,x,y) if bad<4 else 0

for _ in range(1500):
    a,b=gen(r,'m'),gen(r,'m')
    if not a or not b: continue
    da,db=D.DecoratedInterval(M._wrap(a)),D.DecoratedInterval(M._wrap(b)); g=N.mod
    def dec(f):
        N.mod=f
        try: x=da%db; y=divmod(da,db)[1]; return x.decoration,y.decoration
        finally: N.mod=g
    if dec(g)!=dec(Old.mod): print('DECORATION',a,b)
print('sets',n,'closed-reading failures',bad)
