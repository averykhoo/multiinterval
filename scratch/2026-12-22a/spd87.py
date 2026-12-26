import time,sys
from multiinterval import MultiInterval as M
from multiinterval.reverse import sqr_rev
from fractions import Fraction as F
for n in (2000,20000):
    c=M.union_all([M(i,i+.5) for i in range(n)]) if hasattr(M,'union_all') else M.parse(' | '.join(f'[{i}, {i}.5]' for i in range(n)))
    t=time.time(); sqr_rev(c); print(n, round(time.time()-t,2))
