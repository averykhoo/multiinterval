import sys,warnings; from load import use; use(sys.argv[1])
from multiinterval import *; from multiinterval import MultiInterval as M; from multiinterval.autodiff import *
F1=[lambda t:t*t-2,lambda t:t.exp()-3,lambda t:t.sin(),lambda t:(t*1e200).atan(),lambda t:(1000+t*1e-200*1e-200).exp()-t,lambda t:derivative(lambda s:s**3-s,t),lambda t:derivative(lambda s:(s*1e200).atan(),t)-1,lambda t:t.tan()-1,lambda t:1/t-3,lambda t:t.sqrt()-1,lambda t:(t*1000.0).exp()-2,lambda t:t**5-t+.1]
F2=[lambda x,y:(x*x+y*y-1,x-y),lambda x,y:(x.exp()-y,x+y-1),lambda x,y:((x*1000.0).exp()-1,y*y-2)]
import signal
for i,(s,f,b) in enumerate([(newton,f,b) for f in F1 for b in (M(-10,10),M(.5,3),M(-1e200,1e200))]+[(solve,f,[M(-3,3),M(-2,4)]) for f in F2]):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: y=s(f,b,max_steps=150)
        except Exception as e: y=repr(e)
    print(i,y,sorted((str(z.message)) for z in w))
