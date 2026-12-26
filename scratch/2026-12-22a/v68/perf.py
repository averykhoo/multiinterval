from common import *
import time
def t(f,n):
    b=9
    for _ in range(5):
        s=time.perf_counter()
        for _ in range(n): f()
        b=min(b,(time.perf_counter()-s)/n)
    return b*1e6
many=lambda k,m: K.normalize([K.piece(F(i*7,3) if (i%2 and m) else i*7/3, F(i*7,3)+F(1,2) if (i%3 and m) else i*7/3+.5) for i in range(k)])
C={'typical':(M(F(1,7),0.25).cuts,M(F(3,7)).cuts,3000),'box':(M(-3,5.5).cuts,M(2,3.5).cuts,1000),'float':(M(-3.0,5.5).cuts,M(2.0,3.5).cuts,1000),
'50x1':(many(50,1),M(F(17,3)).cuts,30),'30x30':(many(30,1),many(31,1)[2:],3),'300x1':(many(300,1),M(1000).cuts,5),'2000x1':(many(2000,1),M(10**6).cuts,1)}
for k,(a,b,n) in C.items():
    print(k,*(f'{t(lambda:m.mod(a,b),n):.0f}us' for m in(Old,N)), 'pieces',len(N.mod(a,b))//2)
