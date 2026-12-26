import sys,time,warnings; from load import use; use(sys.argv[1]); warnings.simplefilter('ignore')
from multiinterval import *; from multiinterval import MultiInterval as M; from multiinterval.autodiff import *
x,y=M(1.1,2.3),M(-3.,4.5)
def lp(f,n):
    t=time.perf_counter()
    for _ in range(n): f()
    return (time.perf_counter()-t)/n*1e6
J={'mul':(lambda:x*y,1500),'div':(lambda:x/y,1500),'exp':(lambda:x.exp(),1500),'pow':(lambda:x**1.5,800),'d1':(lambda:derivative(lambda t:(t*t+1).exp()/t,x),80),
'd2':(lambda:derivative(lambda s:derivative(lambda t:(t*t+1).exp()/t,s),x),12),'grad':(lambda:gradient(lambda a,b:(a*b).sin()+a*a,[x,y]),60),'newton':(lambda:newton(lambda t:t*t*t-2*t-.5,M(-5.,5.)),2)}
print(' '.join('%s=%.2f'%(k,min(lp(f,n) for _ in range(5))) for k,(f,n) in J.items()))
