import warnings,time
import multiinterval as m
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import derivative
def d(f,n):
    for _ in range(n):
        f=(lambda g:lambda t:derivative(g,t))(f)
    return f
def show(name,f):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); t=time.time()
        try: r=f()
        except Exception as e: r=repr(e)
        print(name,'->',r,sorted({x.category.__name__ for x in w}),f'{time.time()-t:.2f}s')
for C in (M,O):
    n=C.__name__
    show(n+' 98 d3',lambda:d(lambda t:(t*1e200).atan(),3)(C(1e-60)))
    show(n+' 98 d2',lambda:d(lambda t:(t*1e200).atan(),2)(C(1e-60)))
    show(n+' 92',lambda:derivative(lambda x:(1000+x*1e-200*1e-200).exp(),C(1.0)))
    show(n+' 92 structural x*0',lambda:derivative(lambda x:(1000+x*0).exp(),C(1.0)))
    show(n+' 92 structural x*0.0',lambda:derivative(lambda x:(1000+x*0.0).exp(),C(1.0)))
    show(n+' 92 const',lambda:derivative(lambda x:(x*0+1000).exp()+x,C(1.0)))
    show(n+' 94',lambda:m.sin_rev(C(0.5),C(-1e300,1e300,start_closed=False,end_closed=False)))
