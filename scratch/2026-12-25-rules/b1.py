from fractions import Fraction as F
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
import multiinterval as mi
from multiinterval import reverse as r
print(mi.__version__ if hasattr(mi,'__version__') else '')
def P(s): return M.parse(s)
# forward
for e in ["P('(0.1, 1]') + 0.2", "P('(0.1, 1]') * 3", "P('(1, 2]') / 3", "P('(1, 3]') / 3", "P('(0.1, 0.5)') + 0.2",
          "P('(0.1,0.3)')*3", "P('(2.0, 3.0]').sqrt()", "P('(1,2)')+P('(1e-17,1)')", "P('(1.0,2.0)')+1e-17", "P('(1e16,2e16)')+1.0",
          "P('(0.5, 1.0)') * 0.1", "P('(1.0, 2.0)') * 0.1", "P('(1.0, 2.0)') / 10",
          "r.mul_rev(10, P('(1, 2)'))", "r.mul_rev(10.0, P('(1.0, 2.0)'))", "r.mul_rev(3.0, P('(1.0, 2.0)'))",
          "r.sqr_rev(P('(2.0, 3.0)'))", "r.mul_rev(10, P('(1, 2)'), M(0.1))", "r.mul_rev(10.0, P('(1.0, 2.0)'), M(0.1))",
          "r.mul_rev(10.0, P('(1.0, 2.0)'), M(0,1))","r.mul_rev(3.0, P('(1.0, 2.0)'), M(0,1))",
          ]:
    try: print(e, '->', eval(e))
    except Exception as ex: print(e, 'ERR', ex)
print(0.1+0.2, F(0.1)+F(0.2) < F(0.30000000000000004))
print(F(1.0)/F(10.0) < F(0.1), 1.0/10.0)
