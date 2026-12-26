import math
from fractions import Fraction
from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI, derivative, gradient, newton, solve, sin_rev, DecoratedInterval as DI
a = MI(1)/MI(0)                       # L4
b = sin_rev(MI(0.5))                  # L5
c = derivative(lambda x: x.sqrt(), 0) # L6
d = derivative(lambda x: x.exp()*0, MI(1000.0))  # L7
e = MI(0)*MI(math.inf)  # L8
f = DI(MI(1))/DI(MI(0)) # L9
g = newton(lambda x: 1/x - 1, MI(-2,2))  # L10
h = gradient(lambda x, y: 2 * x.exp() + y, [MI(1000.0), MI(2)]) # L11
print(a,b,c,d,e,f,g,h, sep='\n')
import numpy as np
k = np.array([1.0, 0.0]) / MI(0)  # L14
print(k)
for i in range(3): MI(i)/MI(0)   # L16 repeated: shown once?
print(derivative(lambda x: (x*1e200)*(x*1e200), MI(1e200)), derivative(lambda x: (x*1e200)*(x*1e200), OMI(1e200)))
