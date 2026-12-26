import timeit,sys,multiinterval
from fractions import Fraction as F
from multiinterval import MultiInterval as M
a=M(F(1,3),2.5);b=M(1.5,F(7,2));c=M(F(1,7),0.9)
four=M.parse('[1/3, 0.7] | [1.1, 3/2] | [2.2, 5/2] | [3.1, 7/2]')
near=M(-3.1,F(-31,10)); nb=M(F(-9,2),F(-23,50))
def t(f): n=1000; return round(min(timeit.repeat(f,number=n,repeat=7))/n*1e6)
print(multiinterval.__file__.split('/')[-3], dict(fma1=t(lambda:a.fma(b,c)),fma4=t(lambda:four.fma(b,c)),fma44=t(lambda:four.fma(four,c)),fmanear=t(lambda:near.fma(nb,F(1,10))),hyp=t(lambda:a.hypot(b)),hyp4=t(lambda:four.hypot(b))))
