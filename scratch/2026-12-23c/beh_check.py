import warnings,time
from multiinterval import MultiInterval as M
import multiinterval as m
from multiinterval.autodiff import Dual, derivative
warnings.simplefilter('ignore')
t=time.time(); r=m.newton(lambda x:0,M(0,1)); print(len(r),r[:2],round(time.time()-t,1))
t=time.time(); r=m.newton(lambda x:abs(x)-x,M(-1,1)); print(len(r),sum(q.unique for q in r),[q for q in r if q.unique][:2],round(time.time()-t,1))
for f in (Dual.constant,Dual.variable):
    try: print(f(2.0))
    except Exception as e: print(type(e).__name__,e)
print(M(1)==1, 1 in M(0,2), M(1)<2, M.from_pieces([(2,3,False)]))
warnings.simplefilter('always'); derivative(lambda x:x.sqrt(),0); M(3)//M(0,2)
