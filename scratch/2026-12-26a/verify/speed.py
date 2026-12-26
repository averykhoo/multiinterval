import sys,time,warnings,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'tree'))
from multiinterval import MultiInterval as M, reverse as n,_oldrev as o, elementary as el
from fractions import Fraction
warnings.simplefilter('ignore')
print(M(1)==1, {1}==1, M(1).eq_pointwise(1), 1 in M(1))
for X in (1e19,1e50,1e300):
    x=M(-X,X,start_closed=False,end_closed=False)
    for m in (n,o):
        ts=[]
        for _ in range(5):
            el._inverse_enclosure_at.cache_clear(); t=time.perf_counter(); g=m.sin_rev(M(.5),x); ts.append(time.perf_counter()-t)
        print(X,m.__name__[-7:],['%.2fms'%(1e3*t) for t in ts],g)
