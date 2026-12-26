import sys,time; sys.path.insert(0,sys.argv[1])
from multiinterval import MultiInterval as M, solve
from multiinterval.autodiff import Dual
def f(u): return Dual(u.value.sin(), u.value.cos()*u.derivative) if isinstance(u,Dual) else u.sin()
F=lambda x,y,z:(4*x+f(y)-1,4*y+f(z)-1,4*z+f(x)-1)
b=9
for _ in range(4):
    t=time.process_time(); solve(F,[M(-.5,.5)]*3); b=min(b,time.process_time()-t)
print('own chain rule, n=3',sys.argv[1],round(b,3))
