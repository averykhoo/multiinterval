from fractions import Fraction as F
import random,warnings
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.decorated import DecoratedInterval as D
from multiinterval.autodiff import Dual
r=random.Random(1);bad=n=0
for i in range(1500):
    q=F(r.randint(-50,50),r.randint(1,50)); k=r.randint(-4,4)
    if q==0: continue
    for c in (M,O):
        got=c(q)**k; n+=1
        if got!=c(q**k) or q**k not in got: bad+=1
print('workaround',n,'bad',bad)
q=F(1,3)
for x in (O(q)**2, D(O(q))**2, Dual(O(q),O(1))**2, O(F(1,2),F(2,3))**O(2), M(q)**M(2), O(2)**q, O(q)**F(1,2)): print(x)
