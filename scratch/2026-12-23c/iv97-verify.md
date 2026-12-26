# IV-97 verification (work dir /tmp/tmp.fqIlDER2Br: old/, new/, s/ scripts)

## 1 finding 18 (_surely_more): FAILS "same results"
27000 random trig cases, cap patched: the decision (hull or list) and warnings always agree, 15 hull ENDS differ; also at
the real cap, public API. cause: old = kernel.hull(union of all branches cut to x), new = _periodic_hull, whose walk stops at
the first branch met; a neighbouring branch (or normalize's exact 0) can hold a further/closed/other-typed end.
- tan_rev(P('[-inf, -1e17] | [1.0, inf]'), M(0, 3210)): sup 3209.136895641974 open -> 3209.1368956419738 closed
- cos_rev(P('(0.9999999999999999, 1.0] | [0.0, 0.1]'), M(536867029, 536871029)): sup 536871028.571598 closed -> open
- cos_rev(O{(-1,-0.9999999999999999), [1/2,1e17]}, O[-6000, 0.0]): end 0.0 -> int 0
- simplest: cos_rev(P('[-1, -0.9] | [0.5, 2]'), M(0.0, 5000)): low end 0.0 -> int 0
- third case: the new hull no longer holds 536871028.571598, which cos_rev(same c, M(536871020, 536871029)) does hold
- candidate fix, tried by monkeypatch in s/trigfix.py: in the shortcut, take
  hull(union(branch_preimage of first..first+4 and last-4..last) & part). all 20562 cases of the 3 seeds then equal old
  (_periodic_hull past _BRANCH_LIMIT keeps its own, older, behaviour)

## the rest: no difference beyond the claim
- 12, 17: 7500 piece-heavy cases (sin..csc, %, 8 reverse ops; cuts, types, flags, warnings) same
- 7: fma 16000 cases: same results, 2246 warn, each once, named fma; still raises under an "error" filter
- 3,4,5: rounded and rounded_inverse_trig, 12000 cases on gmpy2 and 8000 on python: same. 24, 26: 800 newton/solve same
- 28, 29: ops, methods, pickles (bytes), copies, subclasses same but from_pieces' texts; import time same; 29 stubs = the attached names
- 43, 45: new tests fail on the old tools (6), pass on the new. prepush PREPUSH_DRY with the real gate.py right; no fuzz run
- changelog: every example run; all true but the sin_rev line's "Same results"
- 16 changed test files + test_solver*: 3465 passed; lint green
