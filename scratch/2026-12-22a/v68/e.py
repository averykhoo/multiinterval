import sys,os
which=sys.argv[1]; R=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,R+which)
import warnings; warnings.simplefilter('ignore')
import tests.test_mixed_operand_ends as T
assert '/'+which+'/' in T.__file__ and '/'+which+'/' in T.modulo.__file__
from multiinterval import kernel as K, modulo, ops
from multiinterval.kernel import normalize as nz, piece as p
from fractions import Fraction as F
f=T.test_each_end_is_exact_or_the_exact_end_rounded.hypothesis.inner_test
def run(l,a,b,c=()):
    try: f('mod',False,a,b,c); print(l,'pass')
    except AssertionError as e: print(l,'FAIL',str(e)[:700])
a=nz([p(-5,-2.5,False,False)])
d=F(1,10**20)
# x=-2.5 with y up to 3+d gives sup 1/2+d (float-computed), y=1/2 gives an exact 1/2
run('tie type small', nz([p(F(-46,9),-2.5,True,False)]), nz([p(0.49999999999999994,F(1,2),True,False),p(3,3+d,False,False)]))
run('tie type smaller', nz([p(-1,-0.5)]), nz([p(F(1,2),F(1,2)),p(1,1+d)]))
run('tie type smaller2', nz([p(F(-3,5),-0.5)]), nz([p(F(1,2),F(1,2)),p(1,1+d)]))
A=nz([p(F(-1,10),-0.09999999999999999)]);B=nz([p(0,2,False,False)])
run('flag loss',A,B)
for A_,B_ in((nz([p(F(-46,9),-2.5,True,False)]), nz([p(0.49999999999999994,F(1,2),True,False),p(3,3+d,False,False)])),(nz([p(F(-3,5),-0.5)]), nz([p(F(1,2),F(1,2)),p(1,1+d)]))):
    print(list(K.pieces(modulo.mod(A_,B_))),list(K.pieces(modulo.mod(T.exact_cuts(A_),T.exact_cuts(B_)))))
if which=='new':
    # sabotage: fake results through OPS
    good=modulo.mod
    def fake(fn):
        T.OPS['mod']=(2,lambda x,y,o=False:(fn(good(x,y,o)) if ops.mixed(x,y) and not o else good(x,y,o)))
    X=nz([p(F(1,7),2.5)]);Y=nz([p(3,3)])  # result [1/7,2.5]
    from multiinterval.cuts import Cut,Side
    fake(lambda c:c); run('control',X,Y)
    fake(lambda c:K.intersection(c,K.complement(nz([p(1,1)])))); run('SAB exact point hole',X,Y)
    fake(lambda c:K.intersection(c,K.complement(nz([p(1.0,1.5,False,False)])))); run('SAB float gap',X,Y)
    fake(lambda c:K.union(c,nz([p(2.7,2.7)]))); run('SAB extra piece',X,Y)
    fake(lambda c:nz([p(F(1,7)+F(1,10**20),2.5)])); run('SAB shifted exact lo',X,Y)
    fake(lambda c:nz([p(F(1,7),F(5,2)-F(1,10**20))])); run('SAB shifted exact hi',X,Y)
    fake(lambda c:nz([p(F(1,7),2.4999999999999996)])); run('SAB shifted float hi',X,Y)
    fake(lambda c:nz([p(F(1,7),2.5,False,False)])); run('SAB flags opened',X,Y)
    X=nz([p(2,4.0)]) # [0,1.0] | [2,3)
    fake(lambda c:c); run('control2',X,Y)
    fake(lambda c:nz([p(0.0,1.5),p(2,3,True,False)])); run('SAB interior float end moved',X,Y)
    fake(lambda c:nz([p(0.0,3,True,False)])); run('SAB gap filled',X,Y)
