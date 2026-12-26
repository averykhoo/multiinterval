import pickle,sys,glob,collections,math,os
from fractions import Fraction as F
import gmpy2
H=os.path.dirname(os.path.abspath(__file__))
kind=sys.argv[1]
def val(name,t):
    with gmpy2.context(precision=4000):
        return getattr(gmpy2,name)(gmpy2.mpfr(gmpy2.mpq(F(t))))
def inset(v,ps):
    if gmpy2.is_infinite(v): return False
    q=gmpy2.mpq(v)
    c=lambda e:q-gmpy2.mpq(F(e)) if not math.isinf(e) else (-1 if e>0 else 1)
    return any((c(a)>0 or c(a)==0 and ca) and (c(b)<0 or c(b)==0 and cb) for a,b,ca,cb in ps)
def member(e,ps): return any((a<e or a==e and ca) and (e<b or e==b and cb) for _,_,a,ca,b,cb in ps)
def round_eq(name,e,r):
    return float(val(name,e))==r if e!=0 else True
cnt=collections.Counter(); bad=0; shown=0
for fo in sorted(glob.glob(f'{H}/old-{kind}-*.pkl')):
    A=pickle.load(open(fo,'rb')); B=pickle.load(open(fo.replace('old-','new-'),'rb')); assert len(A)==len(B)
    for a,b in zip(A,B):
        assert repr(a[:4])==repr(b[:4])
        name,outw,style,args,ro,oo,wo=a; rn,on,wn=b[4:]
        lab=(name,'outward' if outw else 'near',style); cnt['cases']+=1; cnt[('n','out' if outw else 'near',style)]+=1
        if ro is None or rn is None: cnt['errors']+=1; print('ERR',lab,oo,on) if bad<5 else 0; bad+=1
        if wo!=wn: print('WARN DIFF',lab,args,wo,wn); bad+=1
        why=[]
        if kind=='rev' and rn is not None and not outw:
            # missing solving closed ends in new, and in hull
            base=name[:-4]; hull=any('hull' in m for m in wn)
            for p in args[1]:
                for e,c in ((p[0],p[2]),(p[1],p[3])):
                    if c and not math.isinf(e) and inset(val(base,e),args[0]):
                        cnt['solving ends']+=1
                        if not member(e,rn): cnt[('missing','hulled' if hull else 'enumerated',style)]+=1
        if oo==on: continue
        cnt[('CHANGED','out' if outw else 'near',style,name)]+=1
        if kind=='fwd':
            if len(ro)!=len(rn): why.append('pieces')
            else:
                for p,q in zip(ro,rn):
                    if (p[0],p[1],p[2],p[4])!=(q[0],q[1],q[2],q[4]): why.append('ends/types')
                    for i,j in((2,3),(4,5)):
                        if p[j] and not q[j]: why.append('opened')
                        if q[j] and not p[j]:
                            if not any(c and round_eq(name,e,q[i]) for a_,b_,ca,cb in args[0] for e,c in((a_,ca),(b_,cb))): why.append('closed w/o reason')
        else:
            base=name[:-4]
            # every new end not in old must be a solving closed end of x; and new = hull growth only
            xe=[e for p in args[1] for e,c in((p[0],p[2]),(p[1],p[3])) if c]
            for p in rn:
                for i,j in((2,3),(4,5)):
                    if not any((q[i],q[j],type(q[i]))==(p[i],p[j],type(p[i])) for q in ro):
                        if not(p[j] and any(p[i]==e and (isinstance(e,float)==isinstance(p[i],float)) for e in xe) and inset(val(base,p[i]),args[0])): why.append(('end unjustified',p[i]))
            for q in ro:
                if not any((p[2]<q[2] or p[2]==q[2] and p[3]>=q[3]) and (p[4]>q[4] or p[4]==q[4] and p[5]>=q[5]) for p in rn): why.append('shrank')
            if len(rn)>len(ro): why.append('more pieces')
        if why: bad+=1; print('BAD',lab,why,args,oo,on)
        elif shown<6: shown+=1; print('ok change',lab,args,oo,'->',on)
print('bad',bad)
for k,v in sorted(cnt.items(),key=str): print(k,v)
