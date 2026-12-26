import math, struct, sys
from fractions import Fraction as F
from math import isqrt, inf, nextafter
MAX=sys.float_info.max
def f(h): return struct.unpack('>d',bytes.fromhex(h))[0]
def rnd(q):  # exact nonzero Fraction -> (rd,ru,rne)
    s = 1 if q>0 else -1; a=abs(q)
    e = a.numerator.bit_length()-a.denominator.bit_length()
    if F(2)**e > a: e-=1
    k = max(e-52,-1074); m = a/F(2)**k; lo=m.numerator//m.denominator; rem=m-lo
    def mk(n):
        if n==1<<53: n,kk=1<<52,k+1
        else: kk=k
        return inf if n and n.bit_length()+kk>1024 else math.ldexp(n,kk)
    if a>=F(2)**1024: down,up,near=MAX,inf,inf
    else:
        down=mk(lo); up=mk(lo+1) if rem else down
        if down==inf: down=MAX
        near = mk(lo+1) if (rem>F(1,2) or (rem==F(1,2) and lo&1)) else mk(lo)
    if s>0: return down,up,near
    return -up,-down,-near
def sq(a):
    a=F(a); n,d=a.numerator,a.denominator
    sh=300+d.bit_length(); sh+=sh&1
    v=(n<<(2*sh))//d if True else 0; r=isqrt(v)
    exact = r*r==v and (n<<(2*sh))%d==0
    q=F(r,1<<sh)
    return rnd(q if exact else q+F(1,1<<(sh+4)))
def oracle(op,x):
    if op=='sqrt':
        a=x[0]
        if a==0: return (0.,0.,0.)
        if a<0: return None
        return (inf,)*3 if a==inf else sq(a)
    a,b=x[0],x[1]
    if op=='sub': b=-b; op='add'
    if not all(map(math.isfinite,x)):
        if op=='add': v=a+b
        elif op=='mul': v=a*b
        elif op=='div': v=a/b if b!=0 else (a/1.0)*math.copysign(1,b)
        else:
            c=x[2]
            v = (a*b+c) if not (math.isfinite(a) and math.isfinite(b)) else c
        return (v,)*3
    if op=='div' and b==0: return (math.copysign(inf,a)*math.copysign(1,b),)*3
    A,B=F(a),F(b)
    q = A+B if op=='add' else A*B if op=='mul' else A/B if op=='div' else A*B+F(x[2])
    return (0.,0.,0.) if q==0 else rnd(q)
ar={'add':2,'sub':2,'mul':2,'div':2,'sqrt':1,'mulAdd':3}
for op,n in ar.items():
    bad=[];rows=[l.rstrip('\n').split('\t') for l in open(f'tests/ieee754/testfloat_{op}.tsv') if l[0]!='#']
    for r in rows:
        x=[f(w) for w in r[1:1+n]]; got=tuple(f(w) for w in r[1+n:]); w=oracle(op,x)
        if w is None or tuple(w)!=got: bad.append((r,w))
    print(op,len(rows),'distinct',len({tuple(r[1:1+n]) for r in rows}),'bad',len(bad),bad[:2])
