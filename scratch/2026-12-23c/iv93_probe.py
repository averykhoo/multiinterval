import math, warnings
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
def I(C,a,b,sc,ec): return C(a,b,start_closed=sc,end_closed=ec)
pi=math.pi
cases = {
 'cos (0,1e-9]': lambda C: (I(C,0.0,1e-9,False,True).cos(), math.cos(1e-9)),
 'cos (0,2pi]': lambda C: (I(C,0.0,2*pi,False,True).cos(), math.cos(2*pi)),
 'cos [-1e-9,1e-10)': lambda C: (I(C,-1e-9,1e-10,True,False).cos(), math.cos(-1e-9)),
 'cos (1,2pi-1]': lambda C: (I(C,1.0,2*pi-1,False,True).cos(), math.cos(2*pi-1)),
 'cos (pi,3pi]': lambda C: (I(C,pi,3*pi,False,True).cos(), math.cos(3*pi)),
 'sin (pi/2,5pi/2]': lambda C: (I(C,pi/2,5*pi/2,False,True).sin(), math.sin(5*pi/2)),
 'sin (pi/2,pi/2+1e-9]': lambda C: (I(C,pi/2,pi/2+1e-9,False,True).sin(), math.sin(pi/2+1e-9)),
 'cosh (-1,1]': lambda C: (I(C,-1.0,1.0,False,True).cosh(), math.cosh(1.0)),
 'sqr (-1,1]': lambda C: (I(C,-1.0,1.0,False,True)**2, 1.0),
 'mul (-1,1]*[-1,1]': lambda C: (I(C,-1.0,1.0,False,True)*I(C,-1.0,1.0,True,True), 1.0),
 'mul (0.1,0.3]*[3,(1))': lambda C: (I(C,-0.3,0.1,False,True)*I(C,-1.0,3.0,False,True), 0.1*3.0),
 '% (-0.3,-1e-20]%0.1': lambda C: (I(C,-0.3,-1e-20,False,True)%0.1, -1e-20%0.1),
 '% [-1e-20]%0.1': lambda C: (C(-1e-20)%0.1, -1e-20%0.1),
 '% [-1e-20,0)%0.1': lambda C: (I(C,-1e-20,0.0,True,False)%0.1, -1e-20%0.1),
 '% (-0.3,-1e-19)%0.1 interior -1e-19': lambda C: (I(C,-0.3,-1e-20,False,False)%0.1, -1e-19%0.1),
 '% [-5,-0.3]%0.1 pt -0.3': lambda C: (I(C,-5.0,-0.3,True,True)%0.1, -0.3%0.1),
 '% [0.5,0.7]%[0.1,0.2]': lambda C: (I(C,0.5,0.7,True,True)%I(C,0.1,0.2,True,True), 0.7%0.1),
}
for k,f in cases.items():
    for C in (M,O):
        r,v=f(C); print(f'{k:38s} {C.__name__[:3]} {str(r):45s} pt={v!r} in={v in r}')
