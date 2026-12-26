import pickle,collections
a=pickle.load(open('a.pkl','rb')); b=pickle.load(open('b.pkl','rb'))
assert len(a)==len(b)
res=[x for x,y in zip(a,b) if x[1]!=y[1]]; print('result diffs',len(res),res[:3])
new=collections.defaultdict(list)
for x,y in zip(a,b):
    extra=collections.Counter(y[2])-collections.Counter(x[2]); gone=collections.Counter(x[2])-collections.Counter(y[2])
    assert not gone,(x,y)
    for (c,msg),n in extra.items(): new[msg[:40]].append((y[0],y[1]))
for k,v in new.items():
    print(k,len(v),len({t[0] if isinstance(t,tuple) else t for t,_ in v}))
    for r in v[:60]: print('   ',r)
