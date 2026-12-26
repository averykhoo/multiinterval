import pickle,glob,math
from cls_k import kinds
import cmp_lib as L
sh=lambda s:s if len(s)<330 else s[:160]+' ... '+s[-160:]
for kind in('fwd','rev'):
  for fo in sorted(glob.glob(f'old-{kind}-*.pkl')):
    for i,(a,b) in enumerate(zip(pickle.load(open(fo,'rb')),pickle.load(open(fo.replace('old-','new-'),'rb')))):
        k=[kinds(p) for p in a[3]]
        if a[5]!=b[5] and (k[0]=='mixed'): print(fo,i,a[0],k,'\n  ',sh(repr(a[3])),'\n  ',sh(a[5]),'->',sh(b[5]))
        if kind=='rev' and not a[1] and b[4] is not None and len(a[3][1])==1 and any('hull' in m for m in b[6]):
            p=a[3][1][0]
            for e,c in((p[0],p[2]),(p[1],p[3])):
                if c and not math.isinf(e) and L.inset(L.val(a[0][:-4],e),a[3][0]) and not L.member(e,b[4]): print('MISS',fo,i,a[0],a[2],a[3],'\nold',a[5],'\nnew',b[5],b[6])
