import math, random, timeit, warnings
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, sin_rev, cos_rev, tan_rev
rng = random.Random(1)
C = [M(*sorted((rng.uniform(-1, 1), rng.uniform(-1, 1)))) for _ in range(200)]
P = []
for _ in range(20000):
    a = rng.uniform(-7, 7); P.append(M(a, a + rng.uniform(0, 4), start_closed=rng.random() < .5))
X = {'near hull': [M(-5000 - i, 5000 + i) for i in range(200)],
     'far 1e16': [M(1e16 + 1e3 * i, 1e16 + 1e3 * i + 2e4) for i in range(200)],
     'huge 1e300': [M(1e300, 1.0000000000001e300)] * 200}
def best(f, n=5): return min(timeit.repeat(f, number=1, repeat=n))

X = {"near hull": X["near hull"]}
for k, xs in X.items():
    n = 20 if k.startswith('huge') else 200
    print(f'sin_rev/cos_rev {k}: %.1f ms/call' % (best(lambda: [(sin_rev(c, x), cos_rev(c, x)) for c, x in zip(C[:n], xs)], 9) * 1000 / (2 * n)))
for label, c in ():
    for e in (10**400, 10**10000, 10**40000):
        print(label, f'x=[0, 10**{len(str(e)) - 1 if e < 10**4000 else (e.bit_length() * 30103 // 100000)}]', '%.3f s' % best(lambda: sin_rev(c, M(0, e)), 1))
