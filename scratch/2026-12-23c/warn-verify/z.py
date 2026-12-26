import sys,warnings; from load import use; use(sys.argv[1])
from multiinterval import OutwardMultiInterval as O, MultiInterval as M
from multiinterval.autodiff import *
from multiinterval.autodiff import WATCH
import contextvars
saved=[]
for n,g in [('O t*0.0',lambda:derivative(lambda t:(1000+t*0.0).exp(),O(1.0))),('O cos',lambda:derivative(lambda t:(1000+t*t).exp(),O(0.0))),
 ('ctx',lambda:(derivative(lambda t:(saved.append(contextvars.copy_context()),t)[1],1.0),saved[-1].run(lambda:derivative(lambda t:(1000+t*1e-200*1e-200).exp(),1.0)))[1])]:
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); y=g()
    print(n,y,len(w))
