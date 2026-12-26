import subprocess,shutil,os
H=os.path.dirname(os.path.abspath(__file__))
A,F,U='applicator','functions','autodiff'
m=[('BASE',A,'watch = WATCH.get()','watch = WATCH.get()'),('pole',A,'if poles and any(','if False and any('),
('finite operands',A,'        if is_infinite(cuts[0].value) or is_infinite(cuts[-1].value):\n            return\n        if poles','        if poles'),
('apply hook',A,'    note_overflow(desc.pole is not None, operands, union)\n',''),
('func hook',F,'        note_overflow(False, (a,), result)','        pass'),
('func names',F,'    if name in _OVERFLOWING:','    if True:'),
('varies',U,'if varies and notes is not None','if notes is not None'),
('exact0',U,' and any(is_float(cut.value) for cut in _set(du).cuts):\n            notes.zeroed',':\n            notes.zeroed'),
('overflowed',U,'    if notes.overflowed:','    if True:'),
('outward',U,'if not isinstance(s, OutwardMultiInterval)]','if True]'),
('nested',U,'if notes.nested and any(','if any('),
('isinf',U,'if notes.nested and any(is_infinite(c.value) for s in nearest for c in s.cuts)','if notes.nested'),
('live or',U,'self.live | other.live if isinstance(other, _Tangent) else self.live','self.live'),
('live seeds',U,', run, sum(1 << i for i, s in enumerate(seed) if s))',', run)'),
('varies in product',U,'_new(_times(f, d, *of, varies=varies)','_new(_times(f, d, *of)'),
('done',U,'        notes.done = True\n',''),
('outermost',U,'if notes is not None and not notes.done:','if False:'),
('zeroed and nearest',U,'if notes.zeroed and nearest','if notes.zeroed')]
for n,f,a,b in m:
    d=H+'/mut/w'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d); shutil.copytree(H+'/new/multiinterval',d+'/multiinterval',ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(H+'/new/tests',d+'/tests',ignore=shutil.ignore_patterns('__pycache__')); shutil.copy(H+'/new/pyproject.toml',d)
    p=f'{d}/multiinterval/{f}.py'; s=open(p).read(); assert s.count(a)==1,(n,s.count(a)); open(p,'w').write(s.replace(a,b))
    o=subprocess.run(['/usr/local/bin/python','-m','pytest','-q','-p','no:cacheprovider','tests/test_autodiff_warnings.py'],cwd=d,env={**os.environ,'PYTHONPATH':d},capture_output=True,text=True).stdout
    print(n,'->',o.strip().splitlines()[-1],flush=True)
