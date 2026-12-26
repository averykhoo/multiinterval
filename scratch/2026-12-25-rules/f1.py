import warnings, math, sys, datetime
from fractions import Fraction as F
from decimal import Decimal
import numpy as np
warnings.simplefilter('ignore')
import multiinterval as mi
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D
names = [n for n in dir(mi) if not n.startswith('_')]
print([n for n in names if 'nterval' in n or n in ('Dual',)])
def show(e):
    try: v = eval(e)
    except Exception as ex: v = f'{type(ex).__name__}: {ex}'
    print(f'{e:58} {v!r}'[:170])
for e in ["M(1) == 1", "1 == M(1)", "M(1) != 1", "M(1) == 1.0", "M(1) == M(1.0)", "hash(M(1)) == hash(M(1.0))", "hash(M(1)) == hash(1)",
          "M(1) == O(1)", "hash(M(1)) == hash(O(1))", "O(1) == M(1)", "M(1) == F(1)", "F(1) == M(1)", "M(1) == True", "M(1) == Decimal(1)",
          "1 in M(1)", "M(1) in [1]", "M(1) in {1}", "1 in {M(1)}", "{M(1): 'a'}.get(1)", "M(1) <= 1", "M(1) >= 1", "M(1) < 2", "M(1) | 1", "M(1).equals(1) if hasattr(M, 'equals') else None",
          "M(float('nan')) if False else M(1) == float('nan')", "M(math.inf) == math.inf", "M(1) == np.float64(1)", "np.float64(1) == M(1)", "np.int64(1) == M(1)",
          "M(1) == np.array([1, 2])", "np.array([1, 2]) == M(1)", "np.array([M(1), M(2)], dtype=object) == 1", "np.equal(M(1), 1)",
          "D(M(1)) == M(1)", "D(M(1)) == 1", "M(1) == 'a'", "M(1) == None", "M() == 0", "bool(M(0))", "M(0) == False", "[0, 1, 2].index(M(1))",
          "sorted({1, M(1), 1.0, O(1)}, key=str)", "M(0.1) + 0.2 == 0.30000000000000004", "M(1, 2) == (1, 2)"]:
    show(e)
