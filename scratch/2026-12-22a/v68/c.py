from common import *
import random
# examples
a=M.from_cuts((Cut(F(-99999999999999997,300000000000000000),Side.BELOW),Cut(-0.3333333333333333,Side.ABOVE))); b=M(0,40,start_closed=False,end_closed=False)
print((a%b), O.from_cuts(a.cuts)%O.from_cuts(b.cuts))
af=M(-0.33333333333333337,-0.3333333333333333); bf=M(0.0,40.0,start_closed=False,end_closed=False)
print('all-float', af%bf, 'python', -0.3333333333333333%39.99999999999999999, 39.666666666666664 in af%bf)
