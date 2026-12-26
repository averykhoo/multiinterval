import sys,warnings,random,pickle,multiinterval
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, derivative
print(multiinterval.__file__,file=sys.stderr)
R=random.Random(4);out=[]
F=[lambda x:x.rootn(-2),lambda x:x.rootn(-3),lambda x:1/x,lambda x:x.reciprocal(),lambda x:x/(x+1),lambda x:3/(x*x),lambda x:(x+2)/x]
V=[0,0.0,1,-1,2.5,-3,1e-200,-1e-200,1e200,float('inf'),float('-inf'),4]
for i in range(6000):
    c=R.choice((M,O));s=c()
    for _ in range(R.randint(1,3)):
        a,b=sorted((R.choice(V),R.choice(V)))
        if R.random()<.4:b=a
        try:s=s|c(a,b)
        except Exception:pass
    k=R.randrange(len(F))
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:r=repr(derivative(F[k],s))
        except Exception as e:r=repr(e)
    out.append((k,repr(s),r,frozenset(x.category.__name__ for x in w)))
pickle.dump(out,open(sys.argv[1],'wb'))
