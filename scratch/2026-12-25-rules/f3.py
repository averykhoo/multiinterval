import sys, os, functools, warnings
sys.path.insert(0, os.path.dirname(__file__))
warnings.simplefilter('ignore')
import protoF
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
import multiinterval as mi
@functools.lru_cache
def f(x): return x + 1
print('lru_cache proto: f(1.0), f(M(1)) ->', f(1.0), repr(f(M(1))), f.cache_info())
print('lru_cache proto: f(M(2)), f(2.0), f(2) ->', repr(f(M(2))), repr(f(2.0)), repr(f(2)))
print('sets:', {True, M(1), 1}, {M(1), True, 1}, {1, M(1), True}, len({M(1), True}), len({True, 1}))
from decimal import Decimal
print('Decimal(1)==1', Decimal(1) == 1, 'Decimal(1)==M(1)', Decimal(1) == M(1), 'complex', (1+0j) == M(1), 'hashes', hash(Decimal(1)) == hash(M(1)))
d = mi.derivative if hasattr(mi, 'derivative') else None
import inspect
print(inspect.signature(mi.Dual.__init__))
try:
    D1 = mi.Dual(M(1), M(0))
    print('Dual == 1', D1 == 1, 'Dual == M(1)', D1 == M(1), 'M(1) == Dual', M(1) == D1, 'hash eq', hash(D1) == hash(1))
except Exception as e: print('Dual', e)
from multiinterval import ieee1788
I = ieee1788.nums_to_interval(1, 1) if hasattr(ieee1788, 'nums_to_interval') else None
print('1788 Interval', I, I == 1, I == M(1), M(1) == I)
