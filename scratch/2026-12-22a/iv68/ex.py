from multiinterval import *; from multiinterval.cuts import Cut,Side; from fractions import Fraction as F
from multiinterval.rounding import exact_cuts; from multiinterval import modulo
T=F(1,10**400)
a=(Cut(0.0,Side.BELOW),Cut(T,Side.BELOW)); b=(Cut(-F(12,11),Side.BELOW),Cut(1.65,Side.ABOVE))
import warnings; warnings.simplefilter('ignore')
def n(c): return [('T*%s'%(x.value/T) if isinstance(x.value,F) and 0<x.value<1e-300 else x.value,x.side.name) for x in c]
print(n(modulo.mod(a,b)),n(modulo.mod(exact_cuts(a),exact_cuts(b))), n(modulo.mod(a,b,True)))
