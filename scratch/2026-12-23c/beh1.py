import warnings, math, traceback
from fractions import Fraction
from decimal import Decimal
import multiinterval as m
from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI
def t(src, g=globals()):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:
            r = eval(src, g)
            out = repr(r) if not isinstance(r,(MI,)) else str(r)+'  <'+type(r).__name__+'>'
        except Exception as e:
            out = 'RAISES %s: %s' % (type(e).__name__, str(e)[:200])
    print('%-55s -> %s %s' % (src, out[:300], ['%s:%s'%(x.category.__name__, str(x.message)[:90]) for x in w] or ''))
for s in '''MI(0.1)+0.2
MI(1,2)
MI(2,1)
MI(1,2)==MI(1.0,2.0)
MI(1)==1
1 in MI(0,2)
MI(0,1) in MI(0,2)
bool(MI())
bool(MI(0))
len(MI(0,1)|MI(2,3))
list(MI(0,1)|MI(2,3))
float(MI(1))
float(MI(1,2))
int(MI(1))
MI(0,1) < MI(2,3)
bool(MI(0,1) < MI(2,3))
bool(MI(0,3) < MI(2,3))
MI(0,1).inf, MI(0,1).sup
MI().inf
MI().mid()
MI(0,1).mid()
MI(-math.inf,math.inf).mid()
MI(0,1) + OMI(0,1)
OMI(0,1) + MI(0,1)
OMI(1)/3
OMI(1.0)/3
OMI(0.1)
OMI('0.1')
MI('0.1')
MI(Decimal('0.1'))
MI(0.1, Decimal('0.2'))
MI(math.nan)
MI(1, math.nan)
MI([1,2])
MI((1,2))
MI(1,2,False)
MI(1,2,3)
MI(True)
MI(1+0j)
MI(0,1)*MI()
MI(0,1)+MI()
MI(1)/MI(0)
MI(0,1)/0
1/MI(0,1)
MI(-1,1).sqrt()
MI(-1).sqrt()
MI(-1,1).log()
MI(0).log()
MI(2)**0.5
MI(-8)**(1/3)
MI(4)**Fraction(1,2)
MI(0)**0
MI(0,1)**MI(0,1)
abs(MI(-1,2))
-MI(1,2)
round(MI(1.234,2.567),1)
math.sqrt(MI(4))
math.floor(MI(1.5))
math.exp(MI(1))
MI(1,2).exp()
MI(1,2).hull
MI(1,2).wid()
MI(1,2).rad()
MI(1,2).mag()
min(MI(1,2), MI(0,3))
max(MI(1,2), MI(0,3))
sorted([MI(1,2), MI(0,3)])
sum([MI(1,2), MI(0,3)])
m.sum_([MI(1,2), MI(0,3)])
m.sum_([0.1]*10)
m.dot([1,2],[3,4])
hash(MI(1))==hash(MI(1.0)), MI(1)==MI(1.0)
MI(1) == OMI(1)
MI(0,1).issubset(OMI(0,1))
MI(0,1) | 5
MI(0,1) & 0.5
MI(0,1) - MI(0,1)
MI(0,1).difference(MI(0,1))
m.EMPTY, m.REALS
repr(MI(0.1))
str(OMI(0.1)+0.2)
repr(OMI(0.1)+0.2)
MI(1e308)*10
OMI(1e308)*10
MI(1e-320)/1e10
OMI(1e-320)/1e10
MI(0.1).rounded() if hasattr(MI,'rounded') else None
(OMI(1)/3).rounded()
OMI(1,2).mid()
(OMI(1)/3).mid()
MI(0,1)[0.5]
MI(0,1)[0.2:0.5]
MI(0,10)[::2]
m.__version__'''.splitlines():
    t(s)
