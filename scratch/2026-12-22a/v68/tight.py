# near-tie generator: ends within a few 1e-17..1e-20 of a small pool of values, simple divisors
import common
from common import *
base=[0,1,2,3,5,40,F(1,3),F(1,2),F(5,3),F(1,10),F(7,2),F(4,3)]
def val(r,kind):
    if r.random()<.05: return r.choice([INF,-INF])
    ex= kind=='e' or (kind=='m' and r.random()<.5)
    v=r.choice(base)*r.choice([1,-1])
    d=r.choice([0,0,0,F(1,10**17),F(1,10**20),F(3,10**17)])*r.choice([1,-1])
    return v+d if ex else fl(v) if r.random()<.7 else math.nextafter(fl(v),r.choice([INF,-INF]))
common.val=val
