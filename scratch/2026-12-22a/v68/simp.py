from common import *
p=lambda *a:K.normalize([K.piece(*a)])
A=p(F(-3,5),-0.5);d=F(1,10**20)
for A,B in((K.normalize([K.piece(-0.5,-0.5),K.piece(-1,-1)]),K.normalize([K.piece(F(1,2),F(1,2),True,True),K.piece(1,1+d,False,False)])),
 (K.normalize([K.piece(-0.5,-0.5),K.piece(0,F(1,2),True,False)]),p(1,1+d,True,False)),):
    for m in(Old,N): print(list(K.pieces(m.mod(A,B))))
