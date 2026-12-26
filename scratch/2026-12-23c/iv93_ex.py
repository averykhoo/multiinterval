import math
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, sin_rev
for C in (M, O):
    print(C.__name__)
    a = C(-0.3, -1e-20, start_closed=False)
    print(' %', a % 0.1, repr(-1e-20 % 0.1))
    b = C(0.0, 2*math.pi, start_closed=False)
    print(' cos', b.cos(), math.cos(2*math.pi))
    c = C(-0.9166283267264026, 0.5934365632513043, start_closed=False); x = C(3506925376518223.5, 3506925376525256.5)
    r = sin_rev(c, x); print(' sinrev', r, math.sin(3506925376525256.5), math.sin(3506925376525255.5), math.sin(3506925376525256.0))
