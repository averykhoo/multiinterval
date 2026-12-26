import sys; sys.argv=['x',sys.argv[1]]
from lib2 import *
print(which,M(0.0,2*math.pi,start_closed=False).cos(),mi.sin_rev(M(-0.6040480919939414,-0.49765474743214544,start_closed=False,end_closed=False),M(1119900303396504.0,6213842508248906.0)))
print(M(-0.3,-1e-20,start_closed=False)%0.1,-1e-20%0.1,M(-1e300,-1.0)//M(0.0,1e-10,start_closed=False),-1e300//1e-10, M(-math.pi/2,3*math.pi/2,start_closed=False).sin())
print((1119900303396508.2-1119900303396504.0)/math.ulp(1119900303396504.0))
from fractions import Fraction as F
print(mi.sin_rev(M(-0.6040480919939414,-0.49765474743214544,start_closed=False,end_closed=False),M(1119900303396504,6213842508248906)))
