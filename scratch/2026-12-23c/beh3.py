import warnings, math, time, datetime
from fractions import Fraction
import numpy as np
import multiinterval as m
from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI, derivative, gradient, jacobian, newton, solve, Dual, DecoratedInterval as DI
from multiinterval import *
from multiinterval import ieee1788
def t(src, g=globals()):
    t0=time.time()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:
            r = eval(src, g)
            out = str(r) if isinstance(r,(MI,DI)) else repr(r)
        except Exception as e:
            out = 'RAISES %s: %s' % (type(e).__name__, str(e)[:250])
    ws={}
    for x in w:
        k='%s:%s'%(x.category.__name__, str(x.message)[:110]); ws[k]=ws.get(k,0)+1
    print('%s\n    -> %s %s %s' % (src, out[:400], ws or '', '' if time.time()-t0<1 else '[%.1fs]'%(time.time()-t0)))
import sys
for s in open(sys.argv[1]).read().splitlines():
    if s.strip() and not s.startswith('#'): t(s)
