import os, sys, random, warnings, math
os.environ['PROTO_B_AUTO'] = '0'
sys.path.insert(0, os.path.dirname(__file__))
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O, reverse as r, kernel
import protoB
P = M.parse
ex = ["P('(1.0, 2.0)') / 10", "P('(0.1, 1.0]') + 0.2", "P('(1.0, 2.0)') * 0.1", "P('(1.0, 3.0)') / 3", "P('(0.0, 1.0)') + 0.1",
      "P('(1.0, 2.0)') + 1.0", "P('(2.0, 3.0)').sqrt()", "P('(0.0, 1.0)').exp()", "P('(1.0, 2.0)').log()", "1 / P('(3.0, 7.0)')",
      "P('(0.1, 0.2)') * 3", "P('(0.5, 1.5)') * 2", "P('(0.1, 0.7)') - 0.3", "P('(1.5, 2.5)') ** 2", "P('(1.1, 2.2)') ** 2",
      "r.mul_rev(10.0, P('(1.0, 2.0)'))", "r.mul_rev(10.0, P('(1.0, 2.0)'), M(0, 1))", "r.mul_rev(10.0, P('(1.0, 2.0)'), M(0.1))",
      "r.sqr_rev(P('(2.0, 3.0)'))", "r.sqr_rev(P('(2.0, 3.0)'), M(0, 5))", "r.sin_rev(P('(0.5, 1.0)'), M(0, 2))"]
for e in ex:
    a = eval(e); protoB.install(); b = eval(e); protoB.uninstall()
    print(f'{e:48} {str(a):44} {"same" if a == b else str(b)}')
