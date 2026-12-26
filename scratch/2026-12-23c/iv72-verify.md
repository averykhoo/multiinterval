# IV-72 verifier notes
- dir /tmp/claude-0/s/345733957110/scratchpad/iv72verify_b : par (1a33d82), new (f7a122e), v211, tip (af6a8ed) archives. Code read: no hole found by reading; now running own membership oracle
- arithmetic oracle seeds 11-13 (120k), mod 21 (60k), fns 3,4 (100k), unch 5,6 (180k): 0 bad. fuzz + normal tests pass, lint green. next: algebra, wrappers, perf, v211 %
- verdict PASS-WITH-NOTES. code: 0 mismatches. Notes: mutant ops.py fill_false_gaps range(min(at), len(result)//2-1) (fills later real gaps) survives the whole suite: pin (-1e-20,1.0)+{0.0,1.0,5.0} == {(-1e-20,2.0),(5.0,6.0)}; cost up to 3.6x also for REAL one-double gaps; % bug in v2.1.1 too; pow leaves gaps only with irrational powers (documented)
