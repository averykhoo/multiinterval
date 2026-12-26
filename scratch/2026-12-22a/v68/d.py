from common import *
A=M(F(-1,10),-0.09999999999999999)
for B in (M(0,2,start_closed=False,end_closed=False),M(1,2,end_closed=False)):
    n=N.mod(A.cuts,B.cuts);o=Old.mod(A.cuts,B.cuts);print(M._wrap(n),'| old',M._wrap(o),'| exact',M._wrap(N.mod(exact_cuts(A.cuts),exact_cuts(B.cuts))))
    for x,y in((-0.09999999999999999,math.nextafter(2,0)),(-0.09999999999999999,F(2)-F(1,10**18)),(F(-1,10),math.nextafter(2,0))):
        z=x%y; print('  ',x,y,z,'new',K.contains_point(n,z),'old',K.contains_point(o,z))
    af=M(-0.1,-0.09999999999999999)%M(float(B.inf),2.0,start_closed=False,end_closed=False); print('  all float',af)
# lowest-level: add with float/exact, same accident?
