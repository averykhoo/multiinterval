import sys,timeit,warnings; sys.path.insert(0,sys.argv[1]); warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, derivative, gradient, newton
def dn(f,x,n):
    for _ in range(n): f=(lambda g:lambda a:derivative(g,a))(f)
    return f(x)
x=M(1.3,1.4)
C={'d1 poly':(lambda:derivative(lambda t:t*t*t-2*t+1,x),300),'d1 mixed':(lambda:derivative(lambda t:(t*t).exp().atan()/(1+t),x),200),'d3':(lambda:dn(lambda t:t.sin()*t.exp(),x,3),30),
'grad':(lambda:gradient(lambda a,b:a*b.sin()+a/b,[x,x]),200),'newton':(lambda:newton(lambda t:t**3-2*t-5,M(-10,10)),5),'mul':(lambda:x*x+x,3000)}
for k,(f,n) in C.items():
    print(k, round(min(timeit.repeat(f,number=n,repeat=7))/n*1e6,1))
