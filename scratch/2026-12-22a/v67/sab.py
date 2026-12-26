import sys, math, shutil, pathlib, warnings
sys.path[:0]=['/home/user/multiinterval','/home/user/multiinterval/tests']
import test_ieee754_testfloat as T
src=T.DATA; V=pathlib.Path(__file__).parent/'sabdata'; 
def run(op):
    try: T.test_testfloat_vectors(op); return 'GREEN'
    except AssertionError as e: return 'red '+str(e).split(',')[0][:70]
def mutate(op,fn):
    shutil.rmtree(V,ignore_errors=True); V.mkdir(parents=True)
    lines=(src/f'testfloat_{op}.tsv').read_text().splitlines()
    (V/f'testfloat_{op}.tsv').write_text(''.join(l+'\n' for l in fn(lines)))
    T.DATA=V; r=run(op); T.DATA=src; return r
def bump(col,row):
    def fn(ls):
        p=ls[row].split('\t'); h=int(p[col],16); p[col]='%016x'%(h^1); ls[row]='\t'.join(p); return ls
    return fn
import random
for op,n in T.ARITY.items():
    print(op,'base',run(op))
    ls=(src/f'testfloat_{op}.tsv').read_text().splitlines()
    fin=[i for i,l in enumerate(ls) if i and l.startswith('random') and math.isfinite(T._f(l.split('\t')[1+n])) and math.isfinite(T._f(l.split('\t')[2+n]))]
    for name,off in (('rd',0),('ru',1),('rne',2)):
        res=[mutate(op,bump(1+n+off,i))[:5] for i in random.Random(1).sample(fin,5)]
        print(' ulp',name,res.count('red w')+sum(r.startswith('red') and r!='red w' for r in res),'/5 red')
    print(' drop',mutate(op,lambda l:l[:-1])); print(' empty',mutate(op,lambda l:[])); print(' header only',mutate(op,lambda l:l[:1]))
    print(' dup-over-other-same-category',mutate(op,lambda l:(lambda c:[*l[:c[0]],l[c[1]],*l[c[0]+1:]])([i for i,x in enumerate(l) if x.startswith('random')][:2])))
# closed flags flipped in the outward result
O=T.O
orig=T._apply
class P:
    def __init__(s,p,fl): s.inf,s.sup=p.inf,p.sup; s.inf_closed,s.sup_closed=p.inf_closed,p.sup_closed; setattr(s,fl,not getattr(s,fl))
class R:
    def __init__(s,r,fl): s.pieces=[P(q,fl) for q in r.pieces]
    def __bool__(s): return bool(s.pieces)
for fl in ('inf_closed','sup_closed'):
    T._apply=lambda op,cls,xs,fl=fl:(lambda r,w:(R(r,fl) if cls is O and r else r,w))(*orig(op,cls,xs))
    for op in T.ARITY: print(fl,'flip',op,run(op))
T._apply=orig
# double rounded fma
for name,cls in (('M',T.M),('O',T.O)):
    keep=cls.__dict__.get('fma'); cls.fma=lambda s,b,c: s*b+c
    print('double fma',name,run('mulAdd')); 
    rows=T.load('mulAdd'); 
    print(' rows red',sum(bool(T.check('mulAdd',v[:3],*v[3:])[1]) for _,*v in rows))
    if keep: cls.fma=keep
    else: del cls.fma
