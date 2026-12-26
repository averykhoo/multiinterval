# iv93 verify notes
- run.py/cmp.py seed 11 fwd 60000: 82 changed, all flags justified; rev seed 21 4000: changes also with float c and EXACT/mixed x (reported as scope question); 1 'BAD' was my own int/Fraction type check
- mono.py: new nonmonotone in x for all-float c (0 on old): ordinary 0/3000, c end = float f(end) 393/1500, far 4/1000; mixed c had it already 232/700 both. fwd ties old 5/56476 new 0
- float c with exact/mixed x changes too (cls.py)
- 22000 rev, 460000 fwd cases: no unjustified change, no warning change. exact-c & outward identical. float c + exact/mixed x: 206 changed of 3229. one hull MISS (exact x inside one double gap; empty hull path, unchanged)
- tests 13 fail on old; 633 + functions files pass on new; speed: far hull ~+15-20%, near hull +8-10%, cos/sin par, tie faster. stale docstring tests/test_periodic_ends.py lines 7-8. trees clean
