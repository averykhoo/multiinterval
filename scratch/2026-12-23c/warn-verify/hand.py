import warnings; from load import use; use('new')
from multiinterval import MultiInterval as M
from multiinterval.autodiff import *
def go(name,g):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); y=g()
    print(name,'->',str(y)[:90],[str(z.message)[:40] for z in w])
v=Dual.variable
go('hand sqrt sing',lambda:(v(M(0.0,1.0))*0.0).sqrt())
go('hand x-x sqrt',lambda:(v(M(1.0))*1.0-v(M(1.0))+M(0.0,1.0)).sqrt())
go('call x-x sqrt',lambda:derivative(lambda x:(x*1.0-x+M(0.0,1.0)).sqrt(),M(1.0)))
go('call x-x log',lambda:derivative(lambda x:(x*1.0-x+M(0.0,1.0)).log(),M(1.0)))
go('hand x-x log',lambda:(v(M(1.0))*1.0-v(M(1.0))+M(0.0,1.0)).log())
go('norm grad hand',lambda:(v(M(0.0))**2+M(0.0,1.0)).sqrt())
