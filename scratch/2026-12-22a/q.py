import time
from fractions import Fraction as F
from multiinterval import MultiInterval as M
for n in (400,1000,2000):
    a=M.parse('(1.0, 2.0)')
    a=M(*[float(i+3) for i in range(0)]) | a if 0 else a
    from functools import reduce
    pts=M.union(*[M(float(i+3)) for i in range(n)]) if hasattr(M,'union') else reduce(lambda x,y:x|y,[M(float(i+3)) for i in range(n)])
    a=a|pts
    b=reduce(lambda x,y:x|y,[M(v) for v in (0,1,F(1,2)/(1-F(1,10**20)),F(1,3),F(1,7),F(1,11))])
    t=time.process_time(); a/b; print(n,round(1000*(time.process_time()-t)))
