import sys; sys.path.insert(0,sys.argv[1])
import warnings; warnings.simplefilter('ignore')
from multiinterval import *
from multiinterval import MultiInterval as M
from multiinterval.autodiff import Dual,gradient
X=[M(1,2),M(3,4)]
print(sys.argv[1],'isinstance-dispatch',*gradient(lambda x,y: Dual(x.value*2, x.derivative*2 if isinstance(x.derivative,M) else M(0)),X))
def t(x,y):
    try: seed = x.derivative.sup
    except AttributeError: seed = 0
    return Dual(x.value*2, M(2)*seed)
print('  except AttributeError',*gradient(t,X))
