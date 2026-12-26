import sys,warnings; from load import use; use(sys.argv[1])
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import *
def d2(f,x): return derivative(lambda s:derivative(f,s),x)
for n,f,x in [('atan(1/t)',lambda t:(1/t).atan(),1e-200),('atan(1/t)',lambda t:(1/t).atan(),1e-160),('atan(1/t)',lambda t:(1/t).atan(),1e-150),('atan(1e200 t)',lambda t:(t*1e200).atan(),1.0),('acot(1/t)',lambda t:(1/t).acot(),1e-200),('asinh(1/t)',lambda t:(1/t).asinh(),1e-200),('1/(1+1/t)',lambda t:1/(1+1/t),1e-200),('tanh(1/t)',lambda t:(1/t).tanh(),1e-200),('t/(t*t)',lambda t:(1/(t*t)).sqrt(),1e-160)]:
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); y=d2(f,M(x)); k=len(w); cats={z.category.__name__ for z in w}
        o=d2(f,O(x))
    print(n,x,y,k,cats,'outward',o)
