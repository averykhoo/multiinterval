import sys; sys.path.insert(0,sys.argv[1])
import threading,time,gc,weakref,warnings; warnings.simplefilter('ignore')
from multiinterval import *
from multiinterval import MultiInterval as M
from multiinterval.autodiff import Dual,gradient
X=[M(1,2),M(3,4)]
# another thread's running gradient's Dual
box={};e1=threading.Event();e2=threading.Event()
def FA(x,y):
    box.setdefault('x',x); e1.set(); e2.wait(5); return x*y
ra=[]; t=threading.Thread(target=lambda:ra.append(gradient(FA,X))); t.start(); e1.wait()
try: print('thread B',*gradient(lambda x,y:x*y*box['x'],X))
except Exception as e: print('thread B',type(e).__name__,e)
e2.set(); t.join(); print('thread A',*ra[0])
# memory
import tracemalloc
n=60;k=[];tracemalloc.start()
gradient(lambda *a:k.append(sum((q*q for q in a),0)) or k[-1],[M(i,i+1) for i in range(n)])
k[1:]=[]; gc.collect(); print('bytes kept by one Dual n=60',tracemalloc.get_traced_memory()[0]); tracemalloc.stop()
class Big: pass
b=Big(); w=weakref.ref(b); keep=[]
def G(x,y,b=b): keep.append(x); return x*y
gradient(G,X); del G,b; gc.collect(); print('F freed though Dual kept',w() is None)
# late look
for n in (2,3,6):
    def F(*a):
        r=sum((q.sin()*q.exp() for q in a),0)
        for _ in range(4): r=r.sin()
        str(r); return r
    B=[M(i/7,i/7+.1) for i in range(n)]; best=9
    for _ in range(5):
        t=time.process_time(); [gradient(F,B) for _ in range(5)]; best=min(best,time.process_time()-t)
    print('late look n',n,round(best,4))
def dense(n):
    return lambda *a:[sum(((a[j]*(1+(i+j)%3)/n).sin() for j in range(n)),0)+3*a[i]-1 for i in range(n)]
for n in (2,4):
    best=9
    for _ in range(3):
        t=time.process_time(); solve(dense(n),[M(-2,2)]*n,max_steps=40); best=min(best,time.process_time()-t)
    print('solve dense',n,round(best,3))
