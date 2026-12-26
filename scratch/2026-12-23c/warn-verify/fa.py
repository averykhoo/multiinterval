import warnings; from load import use; use('new')
from multiinterval import MultiInterval as M
from multiinterval.autodiff import *
def nth(f,n):
    for _ in range(n): f=(lambda g:lambda t:derivative(g,t))(f)
    return f
def go(name,g):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:y=g()
        except Exception as e:y=repr(e)[:90]
    print(name,'->',y,[str(z.message)[:45] for z in w])
for n in 'tan cot sec csc'.split():
    for x in (M(1.5,1.6),M(3.,3.5),M(2.,4.),M(10,12),M(1.,2.),M(4.,5.)):
        go(f'{n}\'\' {x}',lambda:nth(lambda t:getattr(t,n)(),2)(x))
go('grad tan',lambda:gradient(lambda x,y:x.tan()*(y-y*1.0),[M(1.5,1.6),M(1.)]))
go('tan t-t',lambda:derivative(lambda t:(t-t*1.0+M(1.5,1.6)).tan(),M(1.)))
go("1/(t*t) small",lambda:nth(lambda t:1/t,2)(M(1e-200)))
go("log 1e-200''",lambda:nth(lambda t:t.log(),2)(M(1e-200)))
go("1/t [1e-320]",lambda:nth(lambda t:1/t,2)(M(1e-320)))
for F in ('x+y-y','x*1.0-x'): pass
go('softmax',lambda:gradient(lambda x,y:x.exp()/(x.exp()+y.exp()),[1000.0,1.0]))
go('logistic1000',lambda:derivative(lambda x:1/(1+(-x).exp()),-1000.0))
go('gauss',lambda:derivative(lambda x:(-(x*x)).exp(),1000.0))
go('exp(1000*x)*(y-1)**2',lambda:gradient(lambda x,y:x.exp()*(y-1)**2,[1000.0,1.0]))
go('norm*exp',lambda:gradient(lambda x,y:((x-1)**2+y).exp(),[1.0,1000.0]))
go('stationary',lambda:derivative(lambda x:(1000-(x-1)*(x-1)).exp(),1.0))
go('cos stationary',lambda:derivative(lambda x:(1000*x.cos()).exp(),0.0))
go('abs/sign sq',lambda:derivative(lambda x:(1000+x**2).exp(),0.0))
