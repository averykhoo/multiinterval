import re
s=open('r2.py').read()
s=s[:s.index("for n,g in {")]+s[s.index("import mpmath"):s.index("print(dict(c))")]
s=s.replace("Random(77)","Random(903)").replace("ex.append((e,","""ex.append((max([abs(float(app(n1,M(x.inf+(x.sup-x.inf)*j/400)*k).sup)) for j in range(401) if not (x.inf==0 and j==0)] or [0]),e,""")
exec(s); print(dict(c)); lim={'2t':1000,'exp2':1000,'exp10':300}
print('flags',len(ex),'not explained by |inner| past the limit:',[e for e in ex if not e[0]>lim.get(e[3],690)])
