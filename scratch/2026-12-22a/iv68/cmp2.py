"""old vs new, in one process each side: 'mixed' recheck. pieces beyond exact, old subset of new, isolated diffs"""
import sys; from collections import Counter
from fractions import Fraction
from math import inf
from multiinterval import kernel; from multiinterval.cuts import Cut,Side
S='.scratch/2026-12-22a/iv68/'
def P(t):
    out=[]
    for w in t.replace(', ',',').split(' ') if t else []:
        ty,v,s=w.split(':'); v=float(v) if ty=='float' else eval(v); out.append(Cut(v,Side[s]))
    return tuple(out)
c=Counter(); ex={}; bad=[]
for a,b in zip(open(S+'mixed.old'),open(S+'mixed.new')):
    A=a.rstrip('\n').split('\t');B=b.rstrip('\n').split('\t'); assert A[:4]==B[:4]
    o='outward' if A[0]=='True' else 'nearest'; c[o,'total']+=1
    for lab,x in (('old',A),('new',B)): c[o,lab,'more pieces than exact']+=int(x[-1])>int(x[-2])
    c['divmod remainder != mod']+=B[4]!=B[6]; c['quotient changed']+=A[5]!=B[5]
    if A[4]!=B[4]:
        old,new=P(A[4]),P(B[4]); sup=kernel.is_subset(old,new)
        k='gap closed' if sup and len(new)<len(old) else 'superset, same pieces' if sup and old!=new else 'type only' if old==new else 'NOT superset'
        c[o,k]+=1; ex.setdefault(k,[]).append((A[1],A[3],A[4],B[4]))
print(*c.items(),sep='\n')
for k in ex:
    for x in ex[k][:4]: print(k,*(w.replace('0'*380,'0..') for w in x),sep='\n   ')
