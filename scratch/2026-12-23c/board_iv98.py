import sys, warnings, time
if len(sys.argv) > 1: sys.path.insert(0, sys.argv[1])
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import derivative as D
import multiinterval; print(multiinterval.__file__)
def d3(f, x): return D(lambda a: D(lambda b: D(f, b), a), x)
def d2(f, x): return D(lambda a: D(f, a), x)
fs = {'atan': lambda t: (t*1e200).atan(), 'acot': lambda t: (t*1e200).acot(), 'asinh': lambda t: (t*1e200).asinh(),
      'acosh': lambda t: (t*1e200).acosh(), 'acoth': lambda t: (t*1e200).acoth(), 'atanh_ctl': lambda t: (t*1e-3).atanh()}
for scale, pt in ((1e200, 1e-60), (1e200,1e-100),(1e200,1e-150),(1e200, 1e-10)):
  for n, f in fs.items():
    g = (lambda f, scale: (lambda t: f(t*(scale/1e200))))(f, scale)
    for cls in (M, O):
        try: r = (D(g, cls(pt)), d2(g, cls(pt)), d3(g, cls(pt)))
        except Exception as e: r = repr(e)
        print(scale, pt, n, cls.__name__[0], r)
