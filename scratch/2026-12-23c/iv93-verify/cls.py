import pickle,glob,collections,os,math,sys
from fractions import Fraction as F
import cmp_lib as L
H=os.path.dirname(os.path.abspath(__file__))
c=collections.Counter(); shown=collections.Counter()
def kinds(ps):
    s={isinstance(e,float) for p in ps for e in p[:2] if not math.isinf(e)}
    return 'none' if not s else 'mixed' if len(s)==2 else 'float' if True in s else 'exact'
for kind in('fwd','rev'):
  for fo in sorted(glob.glob(f'{H}/old-{kind}-*.pkl')):
    A=pickle.load(open(fo,'rb'));B=pickle.load(open(fo.replace('old-','new-'),'rb'))
    for a,b in zip(A,B):
        k=(kind,'out' if a[1] else 'near')+tuple(kinds(p) for p in a[3]); c[k]+=1
        if a[5]!=b[5] or a[6]!=b[6]:
            c[('CHANGED',)+k]+=1
            if shown[k]<2 and k!=('fwd','near','float') and k!=('rev','near','float','float'): shown[k]+=1; print(k,a[0],a[3],a[5][:200],'->',b[5][:200])
        if kind=='rev' and not a[1] and b[4] is not None and any('hull' in m for m in b[6]) and len(a[3][1])==1:
            for e,cl in((a[3][1][0][0],a[3][1][0][2]),(a[3][1][0][1],a[3][1][0][3])):
                if cl and not math.isinf(e) and L.inset(L.val(a[0][:-4],e),a[3][0]) and not L.member(e,b[4]): print('HULL MISSES',a[0],a[3],b[5]); c['hullmiss']+=1
for k,v in sorted(c.items(),key=str): print(k,v)
