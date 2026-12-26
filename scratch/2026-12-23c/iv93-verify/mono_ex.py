import sys
from lib2 import *
c=M(0.5,0.7,start_closed=False,end_closed=False)
a=math.asin(0.5)
for k in range(400):
    e=a+2*math.pi*k; 
    if math.sin(e)!=0.5: continue
    p,q=mi.sin_rev(c,M(e,9000.0)),mi.sin_rev(c,M(math.nextafter(e,-9),9000.0))
    if not p.issubset(q): print(which,e,p,'|',math.nextafter(e,-9),q); break
else: print(which,'none')
