# IV-94 verify: PASS-WITH-NOTES
scripts: verify/cmp.py (diff|mono|forced), verify/giveup.py, verify/speed.py; sabotage in the copy verify/tree only
- diff, repr + warnings (text, order): 5640 cases (3716 python seeds 1-3, 1924 gmpy2 seeds 1,4), 0 differ
- mono: 3001 cases, 8592 _leap calls, 49560 checks that both() holds before the returned threshold and not after: 0 fail
- genuine give-ups (exact c end within about 2**-3000 of f(double or midpoint), _WORK_BUDGET 2**18): 23815 cases, 1773 with
  PrecisionLimitWarning (python seed 31, gmpy2 seed 32), 0 differ
- artificial (budget 0, branch enclosures widened by 0.01..1.5): 2176 cases, 629 with the warning: results 0 differ,
  warnings 1 differs (new 4, old 6; cos_rev(0.41981..), width 1.5). the branches probed differ, so the warnings can,
  once a give-up reaches a probe. not reproduced with genuine give-ups; not proven impossible
- first forced attempts hung in my own harness (start precision <= 0; constant widening near 0), not the library
- speed, 5 runs: 1e19 4.7 -> 2 ms; 1e50 60 -> 2.5 ms; 1e300 980 -> 4-5 ms; open MAX 1033 -> 4 ms
- not sped up: x = (MAX, inf) open, 521 ms new, 518 ms old (no hint: next double is inf)
- sabotage: unchecked hint, no hints, doubled hint, wrong ray end: each fails a new test. returning 38 branches too far: the
  new guard passes, the older test_trig_rev_far_end_of_x fails (15)
- test_reverse + test_mixed_reverse_ends 369 passed; test_reverse on gmpy2 261 passed; README doctest 1 passed; lint 0
- not run: whole gate, fuzz profile
