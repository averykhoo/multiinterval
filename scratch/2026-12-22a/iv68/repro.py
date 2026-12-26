import sys; from fractions import Fraction as F
from math import inf
import multiinterval; print(multiinterval.__file__)
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.cuts import Cut, Side
t=4.244776083817099e-257
A,B=Side.ABOVE,Side.BELOW
def op(lo,hi): return (Cut(lo,A),Cut(hi,B))
for lab,a,b in (("example",op(-2,t),op(-inf,-2)),("all-float",op(-2.0,t),op(-inf,-2.0)),("int/float div",op(-2,t),op(-inf,-2.0)),
  ("float/int div",op(-2.0,t),op(-inf,-2)),("merged crossing",op(-1.3199842219447736e-179,0.0)+op(0.0,3.0),M(F(5,3)).cuts)):
    for c in (M,O):
        x=c.from_cuts(a);y=c.from_cuts(b); print(lab,c.__name__,(x%y).cuts and repr(x%y), divmod(x,y)[1]==x%y)
e=F(1,10**20)
print("plus all-float hole?", M.from_cuts(op(0.0,1.0))+M.from_cuts(M(0.0).cuts+M(1.0-2**-53).cuts), M.from_cuts(op(0.0,1.0))+M.from_cuts(M(0).cuts+M(1-e).cuts))
