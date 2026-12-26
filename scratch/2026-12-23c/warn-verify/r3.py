import warnings,itertools; from load import use; use('new')
import numpy as np
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, DecoratedInterval as D
from multiinterval.autodiff import *
def run(g):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:y=g()
        except Exception as e:y=repr(e)[:90]
    return y,[str(z.message)[:14] for z in w if str(z.message).startswith(('a derivative that','a nested der'))]
def go(n,g): y,o=run(g); print(n,'->',str(y)[:120],o)
U=lambda t:t*1e-200*1e-200
E=lambda v:(1000+v).exp()
G=lambda f,*a:(lambda:gradient(f,list(a)))
print('--- should warn')
go('x/(2+Uy)',G(lambda x,y:E(x/(2+U(y))),1.,1.)); go('(2+Uy)/x',G(lambda x,y:E((2+U(y))/x),1.,1.))
go('x**(2+Uy)',G(lambda x,y:E(x**(2+U(y))),2.,1.)); go('(2+Uy)**x',G(lambda x,y:E((2+U(y))**x),2.,1.))
go('z between',G(lambda x,z,y:E(z*x/(2+U(y))),1.,1.,1.)); go('(x+Uy)/(z+x)',G(lambda x,z,y:E((x+U(y))/(z+x)),1.,1.,1.))
go('x/(z**(2+Uy))',G(lambda x,y,z:E(x/z**(2+U(y))),1.,1.,2.)); go('y first',G(lambda y,x:E(x/(2+U(y))),1.,1.))
go('sub',G(lambda x,y:E(x-U(y)),1.,1.)); go('rsub',G(lambda x,y:E(U(y)-x),1.,1.))
go('np divide',G(lambda x,y:np.exp(np.add(1000,np.divide(x,2+U(y)))),1.,1.)); go('np power',G(lambda x,y:np.exp(1000+np.power(x,2+U(y))),2.,1.))
go('np arr',lambda:jacobian(lambda x,y:list((np.array([x,y],object)/(2+U(y))+1000)[:1]**1 if False else [E((np.array([x,x],object)/(2+U(y)))[0])]),[1.,1.]))
go('nested outer grad',lambda:derivative(lambda s:gradient(lambda x,y:E(x/(2+U(y))),[s,1.])[1],1.))
go('nested y',lambda:derivative(lambda s:derivative(lambda y:E(s/(2+U(y))),1.),1.)); go('nested pow',lambda:derivative(lambda s:derivative(lambda y:E(s**(2+U(y))),1.),2.))
go('mixed outer/inner',lambda:derivative(lambda s:derivative(lambda y:E(y/(2+U(s))),1.),1.))
go('decorated',lambda:gradient(lambda x,y:E(x/(2+U(y))),[D(M(1.)),D(M(1.))]))
print('--- known miss'); go('1e200**(2+U)',lambda:derivative(lambda t:1e200**(2+U(t)),1.)); go('2**(2000+U)',lambda:derivative(lambda t:2**(2000+U(t)),1.)); go('2.0**(2000+U)+exp',lambda:derivative(lambda t:2.0**(2000+U(t)),1.))
go('x**(2+U), x=1e200',G(lambda x,y:x**(2+U(y)),1e200,1.)); go('(2+U)**2000',lambda:derivative(lambda t:(2+U(t))**2000,1.)); go('(2+U)**2000.5',lambda:derivative(lambda t:(2+U(t))**2000.5,1.))
print('--- must be silent')
bad=n=0
B={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a/b,'**':lambda a,b:a**b}
con=[lambda x,y:x*0+2,lambda x,y:y*0+2,lambda x,y:M(2.0),lambda x,y:2.0,lambda x,y:2,lambda x,y:x*0.0+2,lambda x,y:Dual.constant(M(2.0)),lambda x,y:M(1.,2.)]
big=[E,lambda v:(v*1000).sinh(),lambda v:2000.0**(v*200),lambda v:1/(v*1e-320),lambda v:(v*1000).cosh(),lambda v:(v+3)**4000]
ff=[]
for (o,h),c,F,s in itertools.product(B.items(),con,big,(0,1)):
    f=(lambda h,c,F,s:lambda x,y:F(h(x,c(x,y)) if s==0 else h(c(x,y),x)))(h,c,F,s)
    for nm,g in (('grad',lambda:gradient(f,[1.5,1.])),('grad rev',lambda:gradient(lambda y,x,z:f(x,y),[1.,M(1.5,1.75),2.])),('jac',lambda:jacobian(lambda x,y:(f(x,y),y),[1.5,1.])),('O',lambda:gradient(f,[O(1.5),O(1.)]))):
        y,w=run(g); n+=1
        if w: bad+=1; ff.append((nm,o,s,con.index(c),big.index(F),str(y)[:80]))
print('constant sweep',n,'flags',bad); [print('  ',e) for e in ff[:12]]
