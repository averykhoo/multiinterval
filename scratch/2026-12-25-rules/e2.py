import time, warnings, multiinterval
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, reverse as r
for name in ('sin_rev', 'cos_rev', 'tan_rev'):
    for far in (1e300, 1e50):
        x = M(-far, far, start_closed=False, end_closed=False)
        t = time.perf_counter(); R = getattr(r, name)(M(0.5), x); print(name, far, round((time.perf_counter() - t) * 1000, 1), 'ms', R)
t = time.perf_counter(); R = r.sin_rev(0.5, M(0, 10**300)); print('exact 10**300', round((time.perf_counter() - t) * 1000, 1), 'ms', R)
