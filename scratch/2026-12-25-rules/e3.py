import random, sys
sys.path.insert(0, 'iv94')
from multiinterval import reverse as new
import importlib.util
spec = importlib.util.spec_from_file_location('old_reverse', '/home/user/multiinterval/multiinterval/reverse.py'); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
rnd = random.Random(7); bad = 0; n = 0
for _ in range(20000):
    k = rnd.randint(-10**6, 10**6); step = rnd.choice([1, -1])
    N = rnd.choice([0, 1, 2, 3, rnd.randint(0, 50), rnd.randint(0, 10**rnd.randint(1, 40))])  # misses holds for offsets < N (per parity, shifted by up to 1)
    shift = rnd.choice([0, 1])
    def misses(j, k=k, step=step, N=N, shift=shift):
        off = (j - k) * step
        return off < N + (shift if off % 2 else 0)
    hints = tuple(sorted({max(2, N + rnd.randint(-10, 10)), rnd.randint(2, 10**rnd.randint(1, 45)), max(2, N - 4)}, reverse=True))
    n += 1; bad += old._leap(misses, k, step) != new._leap(misses, k, step, hints)
print('_leap with arbitrary hints vs without, monotone predicates:', n, 'cases,', bad, 'differ')
