import time, warnings
from multiinterval import *
from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI
for name, f, X in [('0', lambda x: 0, MI(0,1)), ('abs(x)-x', lambda x: abs(x)-x, MI(-1,1)), ('x*0', lambda x: x*0, MI(0,1)), ('(x-1)^2 (x+2)', lambda x:(x-1)**2*(x+2), MI(-5,5)), ('sin(1/x)', lambda x:(1/x).sin(), MI(0.01,1)), ('x^3 float tol', lambda x: x**3, MI(-1.0, 1.0))]:
    t0=time.time()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        r = newton(f, X)
    u = sum(1 for q in r if q.unique)
    print(name, 'n=',len(r), 'unique=',u, '%.1fs'%(time.time()-t0), [str(q.interval) for q in r[:3]], '...', [str(q.interval) for q in r[-2:]], len(w))
t0=time.time(); r = newton(lambda x: 0, MI(0,1), max_steps=100); print(len(r), time.time()-t0)
