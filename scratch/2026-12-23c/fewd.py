import random,sys,time
sys.path.insert(0,'.')
from fractions import Fraction as F
from tests import test_far_hull_ends as T
M=T.M; rnd=random.Random(int(sys.argv[1])); t=time.time(); n=0
while time.time()-t<50:
    e=rnd.randint(54,90); u=2**(e-52); b=rnd.choice((1,-1))*rnd.randint(2**e,2**(e+1)-1)
    w=rnd.randint(max(6900,u//8),max(7000,3*u)); 
    a,c=sorted((rnd.uniform(-1,1),rnd.uniform(-1,1)))
    if rnd.random()<.4: a=F(rnd.randint(-99,0),100); c=rnd.random()
    if a>=c: continue
    T._check(rnd.choice(('sin','cos','tan')),T._piece(a,c,rnd.random()<.5,rnd.random()<.5),M(b,b+w)); n+=1
print(n,'ok')
