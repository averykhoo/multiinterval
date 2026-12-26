from common import *
import fix
import tight
import time, collections
seed=int(sys.argv[1]); T=float(sys.argv[2]); r=random.Random(seed)
st=collections.Counter(); ex=collections.defaultdict(list)
def show(c): return [(a,b,c_,d) for a,b,c_,d in K.pieces(c)]
def rec(k,a,b,*x):
    st[k]+=1
    if len(ex[k])<4: ex[k].append((show(a),show(b))+tuple(x))
    else:
        i=max(range(4),key=lambda j:len(str(ex[k][j]))); new=(show(a),show(b))+tuple(x)
        if len(str(new))<len(str(ex[k][i])): ex[k][i]=new
def oracle(a,b,n):
    E=list(K.pieces(N.mod(exact_cuts(a),exact_cuts(b)))); P=list(K.pieces(n)); bad=[]
    if len(P)>len(E): bad.append('EXTRA_PIECES')
    if not E: 
        return bad+(['NONEMPTY'] if P else [])
    ends={e for p in E for e in(p[0],p[2]) if abs(e)!=INF}
    for lo,lc,hi,hc in P:
        for v in (lo,hi):
            if abs(v)!=INF and not isf(v) and v not in ends: bad.append('EXACT_END_NOT_AN_END')
            if abs(v)!=INF and isf(v) and v not in [fl(e) for e in ends] : bad.append('FLOAT_END_NOT_ROUNDED_END')
    # expected closure of each exact piece widened / narrowed by rounding
    wide=K.normalize([K.piece(min(p[0],fl(p[0])),max(p[2],fl(p[2]))) for p in E])
    nn=exact_cuts(n)
    if not K.is_subset(exact_cuts(n),exact_cuts(wide)): bad.append('FAR_POINT')
    for lo,lc,hi,hc in E:
        if (abs(lo)!=INF and abs(fl(lo))==INF) or (abs(hi)!=INF and abs(fl(hi))==INF): continue
        l=max(F(lo),F(fl(lo))) if abs(lo)!=INF and abs(fl(lo))!=INF else lo; h=min(F(hi),F(fl(hi))) if abs(hi)!=INF and abs(fl(hi))!=INF else hi
        if l<h and not K.is_subset(K.normalize([K.piece(l,h,False,False)]),nn): bad.append('LOST_INTERIOR')
        if lo==hi:
            if not any(K.contains_point(n,z) for z in(lo,fl(lo))): bad.append('LOST_POINT')
    return bad
t=time.time()
while time.time()-t<T:
    ka,kb=r.choice(['mm','ef','fe','mf','me','em','fm','ff','ee','ff'])
    a,b=gen(r,ka),gen(r,kb)
    if not a or not b: continue
    if not (typed(N.mod(a,b,True))==typed(Old.mod(a,b,True))): rec('OUTWARD_CHANGED',a,b)
    st['n']+=1
    with warnings.catch_warnings(record=True) as w1:
        warnings.simplefilter('always'); q,n=N.divmod_(a,b)
    with warnings.catch_warnings(record=True) as w2:
        warnings.simplefilter('always'); qo,o=Old.divmod_(a,b)
    if typed(q)!=typed(qo): rec('QUOTIENT',a,b)
    if [(x.category,str(x.message)) for x in w1]!=[(x.category,str(x.message)) for x in w2]: rec('WARN',a,b)
    mixed=ops.mixed(a,b)
    if not mixed:
        st['unmixed']+=1
        if typed(n)!=typed(o): rec('UNMIXED_CHANGED',a,b)
        continue
    st['mixed']+=1
    if not K.is_valid(n): rec('INVALID',a,b,show(n))
    for k in set(oracle(a,b,n)): rec('NEW_'+k,a,b,show(n),show(o),show(N.mod(exact_cuts(a),exact_cuts(b))))
    for k in set(oracle(a,b,o)): st['old_'+k]+=1
    if typed(n)!=typed(o):
        ne,oe=exact_cuts(n),exact_cuts(o)
        kind='types only' if ne==oe else 'grew' if K.is_subset(oe,ne) else 'shrank' if K.is_subset(ne,oe) else 'both'
        rec(f'chg {kind} pieces {(len(n)>len(o))-(len(n)<len(o)):+d}',a,b,show(n),show(o))
        if kind in('shrank','both'):
            for (tx,x) in pts(r,a):
                for (ty,y) in pts(r,b):
                    try: z=x%y
                    except Exception: continue
                    if z!=z: continue
                    for nm,zz in (('PY',z),)+((('ROUND',fl(F(x)%F(y))),) if (isf(x) or isf(y)) and abs(x)!=INF and abs(y)!=INF else ()):
                        if K.contains_point(o,zz) and not K.contains_point(n,zz): rec(f'LOST_{nm}_{"float" if isf(zz) else "exact"}',a,b,'x',x,'y',y,'z',zz,'new',show(n),'old',show(o))
for k in sorted(st): print(k,st[k])
for k,v in ex.items():
    print('==',k)
    for e in v: print('   ',str(e)[:900])
