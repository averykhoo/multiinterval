import sys,time; from load import use; use(sys.argv[1])
from multiinterval import MultiInterval as M
x,y=M(1.1,2.3),M(-3.,4.5)
def b(f):
    m=9
    for _ in range(60):
        t=time.perf_counter()
        for _ in range(200): f()
        m=min(m,(time.perf_counter()-t)/200)
    return round(m*1e6,2)
print(sys.argv[1],b(lambda:x*y),b(lambda:x+y),b(lambda:x/y),b(lambda:x.exp()))
