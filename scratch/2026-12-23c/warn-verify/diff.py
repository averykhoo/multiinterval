import sys,json,collections
o=[json.loads(l) for l in open(sys.argv[1])];n=[json.loads(l) for l in open(sys.argv[2])]
assert len(o)==len(n); c=collections.Counter(); k=0
Z='a derivative that is 0.0 met';B='a nested derivative came'
for a,b in zip(o,n):
    assert a[3:]==b[3:] and a[0]==b[0]
    if 'TIMEOUT' in (a[1],b[1]): c['timeout']+=1; continue
    c['n']+=1; c['exc']+=a[1][:3]=='EXC'
    if a[1]!=b[1]: c['RESULT']+=1; print('RES',a[0],a[1:2],b[1:]) if c['RESULT']<4 else 0
    new=[w for w in b[2] if w[1].startswith((Z,B))]; rest=[w for w in b[2] if w not in new]
    if rest!=a[2]: c['OTHERWARN']+=1; print('W',a,b) if c['OTHERWARN']<4 else 0
    c['mode '+a[0]]+=1
    if new:
        c['newwarn '+a[0]]+=1
        for w in new: c[w[1][:12]+' '+w[2]]+=1
        if len(new)>1:c['multi']+=1
        if 'Outward' in b[1]: c['outward warned']+=1
print(dict(c))
