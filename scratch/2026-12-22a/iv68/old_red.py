import sys, math, traceback
import multiinterval; print(multiinterval.__file__)
import tests.test_mixed_operand_ends as t
from multiinterval.cuts import Cut, Side
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, modulo
def run(lab,f,*a):
    try: f(*a); print(lab,'GREEN')
    except AssertionError: 
        tb=traceback.extract_tb(sys.exc_info()[2])[-1]; print(lab,'RED at line',tb.lineno,tb.line[:90])
inner=t.test_each_end_is_exact_or_the_exact_end_rounded.hypothesis.inner_test
u,l=Side.ABOVE,Side.BELOW; tiny=4.244776083817099e-257
T=__import__('fractions').Fraction(1,10**400)
for o in (False,True): run(f'example 10**-400 outward={o}',inner,'mod',o,(Cut(0.0,l),Cut(T,l)),(Cut(-t.F(12,11),l),Cut(1.65,u)),())
for d in (-2,-2.0):
    for o in (False,True): run(f'example div {d!r} outward={o}',inner,'mod',o,(Cut(-2,u),Cut(tiny,l)),(Cut(-math.inf,u),Cut(d,l)),())
for c in (M,O): run('pin '+c.__name__,t.test_mod_has_a_gap_only_where_the_exact_result_has_one,c)
# made-up gaps (the widened oracle accepted F3), whatever the library
a,b=(Cut(-2,u),Cut(tiny,l)),(Cut(-math.inf,u),Cut(-2,l)); real=modulo.mod
for lab,g in (('exact-end gap at -1',(-1.0,-1)),('exact both ends gap at -1',(-1,-1)),('float gap at -1.0',(-1.0,-1.0))):
    fake=(Cut(-math.inf,u),Cut(g[0],l),Cut(g[1],u),Cut(0,u))
    t.OPS['mod']=(2,lambda x,y,o=False: fake if t.ops.mixed(x,y) else real(x,y,o))
    run('fabricated '+lab,inner,'mod',False,a,b,())
