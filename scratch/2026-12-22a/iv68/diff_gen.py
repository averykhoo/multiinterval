"""stream results of % and divmod for seeded random operands; run once per copy, compared line by line"""
import sys, time, random, warnings, math
from fractions import Fraction as F
import multiinterval; from multiinterval import modulo, ops, kernel
from multiinterval.cuts import Cut, Side
from multiinterval.kernel import pieces
from multiinterval.rounding import exact_cuts
print(multiinterval.__file__, file=sys.stderr)
warnings.simplefilter('ignore')
pool, n, out = sys.argv[1], int(sys.argv[2]), open(sys.argv[3],'w')
r=random.Random(int(sys.argv[4]))
T=[4.244776083817099e-257,5e-324,1e-20,2**-53,1.7976931348623157e308]
def fl():
    k=r.random()
    if k<.3: return float(r.randint(-6,6))
    if k<.5: return r.choice(T)*r.choice((1,-1))
    if k<.6: return math.nextafter(float(r.randint(-5,5)),r.choice((-9,9)))
    if k<.7: return r.choice((math.inf,-math.inf))
    if k<.75: return r.uniform(-1,1)*10.0**r.randint(-300,300)
    return round(r.uniform(-9,9),r.randint(0,17))
def ex():
    k=r.random()
    if k<.5: return r.randint(-6,6)
    if k<.6: return F(r.choice((1,-1)),10**r.choice((20,400)))
    if k<.65: return r.choice((1,-1))*10**400
    return F(r.randint(-30,30),r.randint(1,12))
def val(): return fl() if pool=='float' or r.random()<.5 else ex()
def cuts():
    ps=[]
    for _ in range(r.choice((1,1,2,3))):
        a,b=val(),val()
        if r.random()<.15: b=a
        if a>b: a,b=b,a
        c=r.random()<.5,r.random()<.5
        if a==b: c=(True,True)
        ps.append(kernel.piece(a,b,*c))
    return kernel.normalize(ps)
def t(c): return ' '.join('%s:%r:%s'%(type(x.value).__name__,x.value,x.side.name) for x in c)
for i in range(n):
    a,b=cuts(),cuts()
    if pool=='mixed' and not ops.mixed(a,b): continue
    for o in (False,True):
        m=modulo.mod(a,b,o); q,m2=modulo.divmod_(a,b,o)
        e=''
        if pool=='mixed':
            E=modulo.mod(exact_cuts(a),exact_cuts(b)); e='%d\t%d'%(len(E)//2,len(m)//2)
        print(o,t(a),'%',t(b),t(m),t(q),t(m2),e,sep='\t',file=out)
