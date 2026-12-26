import sys, inspect, fractions
from fractions import Fraction as F
from multiinterval import OutwardMultiInterval as O, MultiInterval as M
print(sys.version.split()[0], F(1,9) in F(1,3)**O(2), F(1,3)**O(2), O(F(1,3))**O(2), F(1,3)**M(2))
s=inspect.getsource(F.__pow__); print(s[s.index('if isinstance(b, numbers.Rational)'):][-330:])
