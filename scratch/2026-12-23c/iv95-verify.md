Notes IV-95 verify (scripts /tmp/claude-0/s/345733957110/scratchpad/iv95v: orc.py oracle, fz.py fuzz)
- tests plain 1232 passed, lint green
- Q exact fuzz: 0 wrong so far; O: 0 lost; decoration: inner result forgets the inner VALUE decoration / inner point's (const [0]/[1]_com where inner fn undefined)
- HIGH, FAIL: newton loses zeros: newton(lambda x: derivative(lambda y: x*y - y**3, 0.1), M(-10,10)) == () ; zero ~0.03. 248 of 320 of `x*y - g(y)` at a number. Cause: solver._value_at/_values call f on bare OutwardMultiInterval points, no Dual, so inner derivative at a NUMBER runs in nearest MultiInterval; decorated pass reruns outward (_OfNumbers), point pass does not. old raised NestedDerivativeError, 2.1.1 TypeError. num.py
- fuzz 28.9k each Q/O/D: no wrong value, no lost point except empty where an op is constant at its non-differentiable point (documented)
- sol.py: with g elementary: newton 118/144 wrong root, 26 (); solve 100% wrong "unique" roots (point beside the zero). Patched copy iv95v/fix (inner number -> Outward while the solver evaluates a bare point/box, a ContextVar) : 0 lost. SIMPLE FIX WORKS.
- O outer, inner at a number, apart from x: 360/360 not enclosed; same at 76a79ef and v2.1.1 (documented). 
- gradient fallback passes (F looks at a derivative): other variables are constants there, so an inner derivative at a number is not re-run: TypeError in decorated/solve (look.py 1,4,10); in O nearest => partial not enclosed
- 0*x or x**0 beside y at a number, decorated: TypeError mixing kinds (look.py 5,6)
- iv95v/inh: the inner number takes the kind of the running pass (+ outward in solver point calls), no re-run: 0 lost, O outer/inner number 0/360 unenclosed, look.py all right; 1053 of 1054 tests pass (one pins "2 calls")
- HIGH, un-nested REGRESSION: memoised (lru_cache) functions. g=lru_cache(None)(lambda u:u**3): derivative(g,3) twice = [27],[0] (2.1.1, 76a79ef: [27],[27]); gradient(lambda x,y:g(x)*g(y),[2,2]) = ([96],[0]) first time; second newton raises NestedDerivativeError "still running". Cause: Dual ==/hash ignore the run, and an old run's Dual is now a constant. lru.py
- un-nested: module-level c=Dual(M(4),M(0)); derivative(lambda x:c*x,3) now a Dual `[4] d [0]`, was the set [4]
- == taking unequal the Duals of different running passes fixes memoised functions (iv95v/inh), 916 of 917 tests ok
- un-nested identity fuzz: 24,675 lines new == 76a79ef (value, type, warnings, errors, newton/solve)
- nz.py newton over f',f'' at x: 291 problems, 296 zeros, 0 lost, 0 false unique. gmpy2 1054 passed, doctests 8 passed, speed within noise, x3 per level
- MEDIUM false unique: newton(lambda x: derivative(lambda y: x*y + x.sqrt(), 1) + 2, M(-9,9)) = unique [-2.0], f undefined there (inner value's trv dropped; result [1]_com)
- mut.py: 9 mutations, 6 caught; survived: _hypot_one derivative (unobservable), _part trivial of a Dual's derivative, _join_duals value of an older Dual
- VERDICT FAIL: (1) number inside newton/solve, (2) memoised functions; both have small tested fixes in iv95v/inh

# Round 2: 2fb9776 (archive iv95v/new2)
- num/num2/sol/look/lru/sem/misc on new2: round-1 failures all gone. num 0 of 320 lost; num2 0 of 360 un-enclosed; sol 7x144: 5 "LOST" all outside the box (72.137 > 60, 2t > 60); lru all right; false unique gone.
- tests new2: 1242 plain, 1242 gmpy2, 8 doctests, lint green. fuzz ~21,000 trees 0 real wrong. und.py (undefined inner, 1500 x 3): 0 lost, 0 false unique. crit.py (solve at x, 500 problems, 568 zeros) 0 lost 0 false. nz 890 problems 0 lost (BADPTundef = |.|'(0)=0 convention). idn 9267 lines == 76a79ef. slv 1500 un-nested solver problems same roots, +0.2% calls.
- leaked state: clean after 12 exceptions, async, threads, generators. BUT forked worker / asyncio task started inside f keeps the context for good: later plain derivative there is decorated.
- memo keyed by x.value / str(x): derivative 2nd time [0] silently (76a79ef, v211 [27]). same in c41ff9f
- lru_cache shared M/O: newton loses zeros, identically in v211/old/new2 (174 of 1500 after f(M(root))); inner at number, f(M(int)) first: 60/150 newton () ; lru_cache(typed=True) cures all.
- docstring newton "where f takes derivatives one call more": also without (degenerate piece, value 0): +1 call
- sabotage (und.py false-unique lines / the test): newton degenerate 14/caught, _finish 105/caught, solve degenerate 14/caught, _finish_box 66/NOT caught by the 10 selected tests. catching case: solve(lambda x,w:(derivative(lambda y:x*y+x.sqrt(),1)+2,w),[O(-9,9),O(-1,1)]) must not be unique at [-2]x[0]
