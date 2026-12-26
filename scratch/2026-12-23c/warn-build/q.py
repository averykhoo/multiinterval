import sys,warnings
sys.path.insert(0,sys.argv[1])
from multiinterval import MultiInterval as M, derivative
def nth(f,n):
    for _ in range(n): f=(lambda g:lambda t:derivative(g,t))(f)
    return f
u=lambda t:t*1e-200*1e-200
for name,f in [('log',lambda t:(M(1e-200)+u(t)).log()),('1/t',lambda t:1/(M(1e-200)+u(t))),('sqrt',lambda t:(M(1e-300)+u(t)).sqrt()),('atan',lambda t:((M(1e-200)+u(t)).log()*1e200).exp()),
  ('exp-scaled',lambda t:((t*1e200+u(t))*1e200).exp()),('exp',lambda t:(u(t)*u(t)+700+t*1e-200*1e-200).exp()), ('lin',lambda t:((u(t)+M(1e-200))*1e200*1e200*1e200).sinh())]:
    for n in (2,3):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always'); y=nth(f,n)(M(1.0))
        print(name,n,y,[str(x.message)[:14] for x in w])
