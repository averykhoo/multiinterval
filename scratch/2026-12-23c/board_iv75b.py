import time, warnings, math
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M
from multiinterval.reverse import sin_rev, cos_rev, tan_rev
t = time.perf_counter(); r = sin_rev(0.5, M(0, 10**10000)); print('4: 10**10000 %.2f s' % (time.perf_counter() - t), r)
t = time.perf_counter(); r = sin_rev(0.5, M(10**9990, 10**10000)); print('4: 10**9990..10**10000 %.2f s' % (time.perf_counter() - t), r)
y = M.parse('{[-inf], (-1e300, inf]}'); x = M.parse('(0, 2**1030)') if 0 else None
try:
    x = M.from_cuts(M(0, 2**1030).cuts) ; xo = M(0, 2**1030) - M(0) - M(2**1030)
except Exception as e: print('x', e); xo = M(0, 2**1030)
for xx in (xo, M(0, 2**1030)):
    try: print('3:', xx if len(str(xx)) < 60 else 'x', '->', y.atan2(xx))
    except Exception as e: print('3 err', repr(e)[:200])
