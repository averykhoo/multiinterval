import subprocess, shutil, os
W='/home/user/multiinterval/.claude/worktrees/agent-a3c7f63943cb4f1d9'
muts={
 'live-seed':('autodiff.py','sum(1 << i for i, s in enumerate(seed) if s)','-1'),
 'live-binary':('autodiff.py','self.live | other.live if','self.live if'),
 'varies':('autodiff.py','if varies and notes is not None','if notes is not None'),
 'float':('autodiff.py','and any(is_float(cut.value) for cut in _set(du).cuts):',':'),
 'dual-rule-varies':('autodiff.py','return _new(_times(f, d, *of, varies=varies), by_factor','return _new(_times(f, d, *of), by_factor'),
 'outward':('autodiff.py','if not isinstance(s, OutwardMultiInterval)]',']'),
 'overflow-gate':('autodiff.py','if notes.overflowed:  #','if True:  #'),
 'nested':('autodiff.py','if notes.nested and any(','if any('),
 'poles':('applicator.py','if poles and any(','if False and any('),
 'finite-operands':('applicator.py','        if is_infinite(cuts[0].value) or is_infinite(cuts[-1].value):\n            return\n','        pass\n'),
 'every-function':('functions.py','if name in _OVERFLOWING:','if True:'),
 'function-hook':('functions.py','note_overflow(False, (a,), result)','pass'),
 'applicator-hook':('applicator.py','    note_overflow(desc.pole is not None, operands, union)\n',''),
}
import sys
for k,(f,a,b) in [(k,v) for k,v in muts.items() if not sys.argv[1:] or k in sys.argv[1:]]:
    shutil.rmtree('sab',ignore_errors=True); os.makedirs('sab/tests')
    shutil.copytree(W+'/multiinterval','sab/multiinterval'); shutil.copy(W+'/tests/test_autodiff_warnings.py','sab/tests/')
    p='sab/multiinterval/'+f; s=open(p).read(); assert s.count(a)==1,k; open(p,'w').write(s.replace(a,b))
    r=subprocess.run('python -m pytest -q -p no:cacheprovider -c ../pytest.ini --rootdir=. tests',shell=True,cwd='sab',capture_output=True,text=True,env={**os.environ,'PYTHONPATH':os.getcwd()+'/sab'})
    print(k, r.stdout.strip().splitlines()[-1])
