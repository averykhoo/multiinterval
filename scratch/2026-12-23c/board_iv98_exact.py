import warnings; warnings.simplefilter('ignore')
from fractions import Fraction as F
from multiinterval import MultiInterval as M
from multiinterval.autodiff import derivative as D
def dn(f, x, n):
    for _ in range(n): f = (lambda g: lambda a: D(g, a))(f)
    return f(x)
for n in (1,2,3): print(n, dn(lambda t: (t*10**200).atan(), M(F(1, 10**60)), n), dn(lambda t: (t*1e200).atan(), M(F(1, 10**60)), n))
