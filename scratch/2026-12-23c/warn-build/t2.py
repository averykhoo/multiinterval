import sys,timeit; sys.path.insert(0,sys.argv[1])
from multiinterval import MultiInterval as M, derivative
x=M(1.3,1.4)
print(min(timeit.repeat(lambda:derivative(lambda t:t*t*t-2*t+1,x),number=200,repeat=15))/200*1e6)
