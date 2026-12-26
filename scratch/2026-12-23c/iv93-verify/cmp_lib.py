import math
from fractions import Fraction as F
import gmpy2
def val(name,t):
    with gmpy2.context(precision=4000):
        return getattr(gmpy2,name)(gmpy2.mpfr(gmpy2.mpq(F(t))))
def inset(v,ps):
    if gmpy2.is_infinite(v): return False
    q=gmpy2.mpq(v)
    c=lambda e:q-gmpy2.mpq(F(e)) if not math.isinf(e) else (-1 if e>0 else 1)
    return any((c(a)>0 or c(a)==0 and ca) and (c(b)<0 or c(b)==0 and cb) for a,b,ca,cb in ps)
def member(e,ps): return any((a<e or a==e and ca) and (e<b or e==b and cb) for _,_,a,ca,b,cb in ps)
