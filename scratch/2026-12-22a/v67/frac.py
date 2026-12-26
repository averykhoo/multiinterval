import sys,operator as op, warnings, math
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import Dual
from multiinterval.ieee1788 import Interval
from multiinterval.decorated import DecoratedInterval as D
ops={'add':op.add,'sub':op.sub,'mul':op.mul,'truediv':op.truediv,'floordiv':op.floordiv,'mod':op.mod,'divmod':divmod,'pow':op.pow,'eq':op.eq,'ne':op.ne,'lt':op.lt,'le':op.le,'gt':op.gt,'ge':op.ge}
xs={'M(2)':M(2),'M(3,4)':M(3,4),'O(2)':O(2),'O(3,4)':O(3,4),'D':D(O(2)),'D34':D(O(3,4)),'DualO':Dual(O(2),O(1)),'Dual':Dual(M(2),M(1)),'DualD':Dual(D(O(2)),D(O(1))),'DualO34':Dual(O(3,4),O(1)),'I':Interval(2)}
for qn,q in (('1/3',F(1,3)),('-22/7',F(-22,7)),('2^60+1/3',F(2**60)+F(1,3))):
    for n,x in xs.items():
        for o,fn in ops.items():
            try: r=repr(fn(q,x))
            except Exception as e: r=type(e).__name__
            print(f'{qn} {n} {o} = {r}')
# does a float ever reach a reflected method, or a Fraction coerced before it
for n,x in xs.items():
    cls=type(x)
    for o,fn in ops.items():
        o2={'lt':'gt','gt':'lt','le':'ge','ge':'le','eq':'eq','ne':'ne'}.get(o,'r'+o)
        orig=getattr(cls,'__'+o2+'__',None)
        if orig is None or orig is getattr(object,'__'+o2+'__',None): continue
        seen=[]
        def spy(s,other,*a,orig=orig): seen.append(type(other).__name__); return orig(s,other,*a)
        had=cls.__dict__.get('__'+o2+'__'); setattr(cls,'__'+o2+'__',spy)
        try: fn(F(1,3),x)
        except Exception: pass
        if had is None: delattr(cls,'__'+o2+'__')
        else: setattr(cls,'__'+o2+'__',had)
        if seen and seen[0]!='Fraction': print('NOTFRACTION',n,o,seen[0],file=sys.stderr)
