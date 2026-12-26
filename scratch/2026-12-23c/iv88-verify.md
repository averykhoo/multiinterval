# IV-88/91 verify notes (independent agent)
- scripts and trees in /tmp/claude-0/s/345733957110/scratchpad/iv88verify
- lint green. seed mix1 (3000 far mixed calls): 0 bad vs own arb oracle; a closed end that solves is still lost where the x piece is narrow (<~6300, no hull)
- FINDING (cost): bin/slow.py: sin_rev(0.5|[3/5,4/5], (-1e300,1e300)) 3.7 ms -> 790 ms (~200x; 1e50: 3 -> 59 ms). the all-float group is walked alone, its leap is the
  slow all-float one. CHANGELOG "about 70% longer, a millisecond at most" false. 
- item 5 REPRODUCED (pre-existing, same in parent), bin/it5.py: default budget, x starts 2**-60000 past asin(0.3): sin_rev(0.3,x)=[0.3046926540153975], silent; exact answer {} (at 30000 bits {} correct)
- IV-91: warning correct op/once per comparison; x of two mirrored pieces gives two. errors.py PrecisionLimitWarning docstring not updated
- six test files: 484 passed. new tests on parent library: 18 fail (all new examples, budget tests), as wanted
- mix2 6000: one "outside outward wide" near MAX to look at (likely my checker)
- other reverse ops: 20000 x3 calls beside solutions, new vs parent 0 diffs, 0 warnings (others.py)
- totals: 27000 far calls (seeds 1-5) + 2500 near + 1500 pure: 0 closed solving ends lost in hulls, 0 results smaller, 0 outward/pure/warning changes, ref (up to 70 branches + jump windows) ~15300 equal
- near x DOES change where the answer is a hull (bin/near.py; near mode 27/2500), correctly, by up to a period; claim and CHANGELOG "far x past 1e14" wrong
- "outside outward" = x wholly past MAX -> [inf], same as parent, documented
- fuzz test_far_hull_ends 9 passed; gmpy2 backend six files 484 passed; long background run stopped by its limit after mix5, near/pure rerun smaller

## follow-up d5cd32f (rebased on 3a5618d)
- rebase: diff 3a5618d..d5cd32f touches only CHANGELOG(4) README(2) errors(+5) reverse.py, 3 tests; functions.py untouched: base side whole
- d5cd32f vs dcbad66: mix 1500, tie 2000 (x ends equal to doubles in other types): 0 diffs, cost back; vs 3a5618d others 12000 identical; oracle mix/tie/near no BAD; c3.py warnings/threads/exceptions/error filter ok
