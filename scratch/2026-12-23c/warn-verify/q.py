import sys,warnings; from load import use; use(sys.argv[1])
from multiinterval.autodiff import *
import mpmath as mp; mp.mp.prec=3000
U=lambda t:t*1e-200*1e-200
for n,f,a in [('x/(2+U(y))',lambda x,y:(1000+x/(2+U(y))).exp(),[1.0,1.0]),('(2+U(y))/x',lambda x,y:(1000+(2+U(y))/x).exp(),[1.0,1.0]),('x**(2+U(y))',lambda x,y:(1000+x**(2+U(y))).exp(),[2.0,1.0]),('1e200**(2+U(y))',lambda x,y:1e200**(2+U(y))+x,[1.,1.])]:
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); y=gradient(f,a)
    print(n,y[1],len(w))
e=mp.mpf(1e-200)**2
print('true', mp.nstr(-e/4*mp.exp(1000.5),5), mp.nstr(4*mp.log(2)*e*mp.exp(1004),5), mp.nstr(mp.mpf(1e200)**2*mp.log(1e200)*e,5))
