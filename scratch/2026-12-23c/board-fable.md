# board review (fable reading agent, 2026-12-24), at 3837a23. scripts: board_*.py beside this file. prototype copy: scratchpad board/ (tracked files untouched)

## IV-98 (third derivative empty to nearest)
- reproduced (board_iv98.py): d3 of (t*1e200).atan() at M(1e-60) = {}; acot, asinh, acosh, acoth too; outward (-inf, inf). true 6e40.
- the {} is NOT silent: IndeterminateResultWarning `add([-inf], [inf]) has no value` (+ EmptySetPropagationWarning) (board_iv98_warn.py). plain nearest arithmetic does the same: M(1e200)*M(1e200) - same = {} with the warning.
- it is one face of a wider class (board_iv98_truth.py, 3000-bit gmpy2 truth, k = 1e-300..1e300 step 1e20, t likewise, 17217 values, orders 1-3):
  order 1: no wrong value at all. order 2 and 3 only, for atan acot acoth asinh acosh log sqrt (tanh order 3):
  * SILENT [-inf]/[inf] where the truth is an ordinary double: atan'' k=1e200 t=1e-60 gives [-inf], true -2e-20, no warning. 20 cells per op (atan), smallest k 1e180 on the grid (needs k**2 past 1.8e308, k > ~1e154); log'' at k=1e-40 t=1e-140 [-inf], true -1e280.
  * wrong-sign inf where the truth overflows (atan''' k=1e220 t=1e-140 [-inf], true +6e420), 1-3 cells per op
  * [0.0] or 1e-5 relative error where the truth is below ~1e-270 (subnormal intermediates)
  all need an intermediate past 1e308 or below 1e-308: |k| >= 1e140 or results beyond 1e+-270. not inputs a real user has.
- prototype (one line, `_times_far`: `(_is_lost(f, large=False) or _overflows(f))`): atan'' silent infs 20 -> 10, atan''' empties with finite truth 13 -> 3, BUT the task's own case turns from {} + warning into a silent [inf] (true 6e40): worse. asinh unchanged. no cheap fix; a real one is IV-97-sized per op and order.
- workaround that works today: exact inputs. d3 of (t*10**200).atan() at M(Fraction(1, 10**60)) is the exact rational 6e40 (board_iv98_exact.py).
- view: document only (README: nested derivatives to nearest overflow/underflow in intermediates like any nearest result; {} comes with IndeterminateResultWarning; use exact inputs or OutwardMultiInterval). no code. after or with 2.2.0, no blocker.

## IV-75 (board_iv75.py, board_iv75b.py, board_iv75_hull.py)
- items 2, 3, 4 are ALREADY FIXED (D-152; the task text is stale):
  2: sqr_rev(2.0, x), x = exact ends sqrt2 +- 1e-20 / 1e-30 / 2**-60: [1.4142135623730951], not {}; pown_rev, abs_rev, mul_rev likewise. not a bug today.
  3: pinned gapless, tests/test_functions.py:844 `(-1.5707963267948968, 1.5707963267948966]`.
  4: sin_rev(0.5, M(0, 10**10000)) 0.27 s (was > 20 s); 10**3000 0.25 s (was 2.7).
- item 1 reproduces: sin_rev(0.5, M(10**20+1, 10**20+16383)) = {[1e+20], [1.0000000000000002e+20]}; M(10**20, ...) = [10**20] only. needs an x narrower than one double spacing with exact ends at 1e20: not a real input. fix changes D-26 and 5 pins, adds `inf` points. leave.
- hull note (over the branch limit): 270 random calls per run (sin/cos/tan_rev x float/mixed/zero-ended c, x 6400 wide, ends incl. pi multiples), whole-x hull against the hull over two halves below the limit: 0 mismatches on the tracked code, 0 with IV-93 fix B. the far case of my IV-93 notes (hull 34 doubles short at 1e15) is the same note and B fixed it there. so: re-check after IV-93 lands, expect nothing left; no separate build.

## IV-94 (board_iv75.py 94, board_iv94_prof.py, board_iv94_cmp.py; prototype board_iv94_reverse_prototype.py, +30 -3 lines in reverse.py)
- measured: all-float c, x = (-1e300, 1e300): sin/cos/tan_rev 1147 / 1145 / 1043 ms; 1e50: 70 ms; mixed c 3-5 ms. sin_rev(0.5, M(0, 10**300)) 517 ms.
- cause: `_leap` gallops and bisects over the ~5e283 branches that round onto the excluded end double: 6642 branch preimages (profile).
- prototype: `_hints` gives `_leap` a start from `floor_over_pi` of the midpoint of the first two doubles inside the ray; `_leap` checks `both(hint)` before using it, so the answer cannot change (the predicate is monotone, its boundary unique).
  1147 -> 5.1 ms (1e300), 70 -> 2.9 ms (1e50), 517 -> 4 ms (exact 10**300). 650 random far calls (2 seeds, nearest and outward, float/mixed c, open/closed/exact/infinite ends): 0 result diffs, 37.2 s -> 3.4 s total.
  tests on the prototype: test_far_hull_ends, test_periodic_early_exit, test_periodic_ends, test_mixed_reverse_ends 202 passed; test_reverse 248 passed. whole gate and fuzz NOT run. x past the doubles (10**1000) still 0.25 s (other branch of `_leap`).
- touches the same function IV-93 is changing: build after IV-93 merges.

## IV-92 (board_iv92.py)
- reproduced: derivative of (1000 + x*1e-200*1e-200).exp() at M(1.0) = [0.0], no warning (true ~2e34); outward (0, inf). needs a derivative below 5e-324 AND an overflowed factor.
- no cheap sound fix: "exact zero only" fails (fable2.md s4: a structural zero becomes 0.0 after a float factor); replacing an underflowed product by a subnormal gives [inf] (true 2e34) and changes x*1e-400*1e300 from [0.0] to 5e-24 (true 1e-100): wrong in another way. a flag on the set dies at the next + or *.

## IV-21, IV-66, IV-15 (read only)
- IV-21: stale in part. CI's gate-gmpy2 runs the whole suite on ubuntu x86 and aarch64 wheels; this box has gmpy2 2.3.2, the task says 2.3.1 only. PyPI's newest gmpy2 is 2.3.2: no gmpy2 3 to test. README quotes no speed number ("a few times"). left: free-threaded (documented untested in backend.py).
- IV-66: measured 2026-12-12, solvers never hit the path (0 of 304). the IV-94 prototype removes most of the declined-path calls in the far sin_rev workload it named.
- IV-15: n = 3 done (D-149, 12 s), output form settled (D-158); the rest has no natural case.
