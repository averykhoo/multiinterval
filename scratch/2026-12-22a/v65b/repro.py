import sys; sys.path.insert(0,sys.argv[1])
import time,warnings; warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, gradient, solve, jacobian
def F(x, y):
    one = getattr(x, 'value', x) * 0 + 1            # a point 1 of x's kind
    g = gradient(lambda a, b: a + b + x, [one, one])[0]   # = 1
    return (y * g - 1, x - y)
print(sys.argv[1],'root (1,1):',[(r.unique,*map(str,r.box)) for r in solve(F,[M(-10,10)]*2)])
print('values at (1,1):',*F(M(1),M(1)))
print('grad',*gradient(lambda x,y: y*gradient(lambda a,b:a+b+x,[1,2])[0],[3,5]))
for n in (40,120):
    t=time.process_time(); g=gradient(lambda *a: sum((u*u.sin() for u in a),0),[M(i,i+1) for i in range(n)]); print('n',n,len(g),hash(g),round(time.process_time()-t,2))
print('n=1',*gradient(lambda x:x**2,[M(1,2)]),*jacobian(lambda x:(x,3),[M(1,2)]))
