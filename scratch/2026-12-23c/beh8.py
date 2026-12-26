import warnings, math
from fractions import Fraction
from multiinterval import *
from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI
def t(f):
    try: print(repr(f())[:300])
    except Exception as e: print('RAISES', type(e).__name__, str(e)[:300])
keep = []
t(lambda: derivative(lambda x: keep.append(x) or x, 1))
t(lambda: keep[0] * 2)
t(lambda: derivative(lambda x: keep[0] * x, 1))
t(lambda: newton(lambda x: keep[0] * x - 1, MI(0, 3)))
t(lambda: Dual.variable(2))
t(lambda: Dual.constant(2.0))
t(lambda: Dual(2, 1))
t(lambda: Dual.variable(MI(1,2)).value)
t(lambda: Dual.variable(MI(1,2)) + MI(1,2))
t(lambda: Dual.variable(MI(1,2)) + OMI(1,2))
t(lambda: Dual.variable(MI(1,2)) ** Dual.variable(MI(1,2)))
t(lambda: Dual.variable(MI(1,2)).sqr() )
t(lambda: Dual.variable(MI(1,2)).hypot(3) )
