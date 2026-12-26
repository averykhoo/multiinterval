import sys, warnings
if len(sys.argv) > 1: sys.path.insert(0, sys.argv[1])
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import derivative as D
def dn(f, x, n):
    for _ in range(n): f = (lambda g: lambda a: D(g, a))(f)
    return f(x)
for name, f, p in [('atan3', lambda t: (t*1e200).atan(), 1e-60), ('asinh3', lambda t: (t*1e200).asinh(), 1e-60),
                   ('atan k=1e160', lambda t: (t*1e160).atan(), 1e-100), ('tanh', lambda t: (t*1e180).tanh(), 1e-200)]:
  for n in (2, 3):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        r = dn(f, M(p), n)
    print(name, n, r, sorted({x.category.__name__ + ': ' + str(x.message)[:70] for x in w}))
# plain arithmetic to nearest, for comparison
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    a = M(1e200); print('inf*0:', (a*a)*M(0.0), '| inf-inf:', a*a - a*a, '| inf*tiny:', (a*a)*(M(1e-200)*M(1e-200)), [str(x.message)[:60] for x in w])
