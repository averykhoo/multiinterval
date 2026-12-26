# IV-97c verify notes (checker)
- own reference: MPFR 4500-bit jets (orders 0-3), random sets/ends/compositions. ~11,000 cases, ~73,000 point checks on new: 0 outward misses (values, d1, d2, d3)
- 36 of the builder's 42 tests fail on old, as claimed; pure-backend 5 files green (403 + 1049)
- residual (not a regression): d2 of (t*1e-200).rootn(5) at 1e-90 still [-inf] (true -1.6e121), old too; CHANGELOG words it as fixed outright
- found: outward d2 of acoth can come out WIDER than before: (t*2.0).acoth() over [-2, 7e53) | {-4.8e180}
- acoth d2 widening minimal: outward or nearest, derivative twice of (t*2.0).acoth() over [-2,5] | {1e180}: old [-inf, -0.0356) , new [-inf, -0.00082); encloses in both; the CHANGELOG says tighter
- point 2(a): d2 of (t*1e210)**0.2 over [0,1] | {1e100}, nearest: old (-inf, 0.0] , new { (-inf, -1.6e41], [0.0] }; true at 1e100 -1.6e-139. {1e100} alone was and is [0.0]. 0 first-derivative losses in 15000 aimed cases
- tol=Decimal refused now (worked before); max_steps=1e6 and math.inf refused now (worked before)
- doctests 138 pass; gmpy2 backend test_elementary + test_functions 1049 pass
- **regression (nearest wrong, outward looser): third derivative of acoth/atan/acot at a point**, |u| >= ~2**340 and x tiny (<~1e-103): 20 of ~770 random points right on old, inf on new; e.g. (t*1e300).acoth() at 1e-110. no other order or function has a yes->no. outward encloses in all (0 misses in 10576)
- timing: first run's 1.5x was machine noise (hit untouched x**2 as well); repeats: within ~5%, d2 of ** 0.2 +9%
- lint green in own worktree (removed); point 2(b) aimed run at 0.0 ends, 900 cases/6311 checks: 0 misses, nothing lost or widened
- prototype fix for the d3 regression: /tmp/claude-0/s/345733957110/scratchpad/iv97c-check/fix.diff (diff new -> fixed autodiff.py). on the same grid: all 20 back, all 185 atan/acot/acoth d3 gains kept, 0 outward misses, test_nested_derivatives + test_autodiff 575 pass. not run: anything else on the fix
- also d3 of acoth, nearest, over [-0.0033, inf) (a=1e202): the end nearest 0 is -4.9e-192, was 0.0; true values in (-4.9e-192, 0) not covered. left by the fix
- acot/acoth around 2**1073..2**1500, 3 directions, both signs, against MPFR: 9000 of 9000 right on each backend
- verdict: 1 PASS, 6 PASS, 13 PASS, 22 FAIL (only for the third derivative), 23 PASS-WITH-NOTES, 25 PASS-WITH-NOTES

# follow-up f5eb59e
- d3: all 20 regressions gone, 185 gains kept; aimed outward soundness (pieces, inf, 0, mixed partials, gradient tangents, decorated): 13185 cases, 138149 checks, 0 misses, 3672 replaced parts, no empty meet, no wrong decoration. another 2500 cases/23427 checks: 0
- d1/d2 identical to fc1ec0f on the 8304 grid points
- d3 nearest over wide or several pieces with a pole of acoth: f5eb59e answers as 2e7aeda again, so some fc1ec0f gains are gone (240 sample points of 23427); none that 2e7aeda held
- d2 nearest over one wide piece, 6000 aimed cases: 4 sample points held in 2e7aeda, not now; ~4950 gained. (t*5.84e303).acot() over [1.1e-203,1.3e-148]: low end 6.88e137 (was 6.7e134), true span 1.56e140..2.57e305, new gap 1.99e159..inf. same gap in 2e7aeda over [1.1e-203,1e-150]
- (t*1e200).atan() d3 at 1e-60: empty to nearest in 2e7aeda, fc1ec0f, f5eb59e; also acot, acoth, asinh, acosh; outward (-inf, inf)
- tol/max_steps: 292 newton/solve results identical to 2e7aeda; only bool, nan, negative, 0-d array newly refused. M(np.array(1e-3)), rootn, `in`, newton's x refuse a 0-d array; operators take it
- cost where the new path runs (huge arguments): d2 and d3 about 1.5-1.8x of 2e7aeda, tens of ms. {1,2} with exp inside, d3: 0.03 s -> 8 s (14589 pieces) since fc1ec0f; the same at ordinary size already took 3.9 s (84755 pieces) in 2e7aeda
- tests 1155 + 591, doctests 138, lint green; 23 new or changed tests fail on fc1ec0f
- verdict: all six points PASS, 3 with notes

# the two oracle fixes after the x10 fuzz on 38a92e0 (uncommitted)
- 1 PASS. 6472 calls with a closed 0.0 end, cos to nearest: UP never differs from the old rule; DOWN differs only where the other end's value also rounds to 1. so the skip is wider than needed
- lower_end DOWN with an end 0 never happens from public cos (0 of 4728 recorded calls; between 0 and an even k pi lies an odd one); segment and between do not call it. (1, True) is not visible
- its docstring's "exact beside rounded" bullet does not cover two nearest ends with cos 0.0 = 1: needs a line
- the new test fails with the old `end` (mutant)
- 2 the dropped corners are right: a box with a one-point {inf} factor has image {inf}, {-inf}, both, or nothing (0 closed, 0 open, 0 inside, {0}, infinite c). 0 of 9899 such boxes disagree, and 0 of 12017 without
- but ops._product_corners has the same false corner: {inf} times an end 0 gives an exact 0 beside another piece. 352 of 12074 mixed sets differ from the corrected oracle; leaving that corner out in ops: 0 of 9992. in master (b617cc7) too
- to nearest, in master and now: {[1.0], [inf]}.fma(0, 1/10) is [1/10]; [1.0].fma(0, 1/10) is [0.1], and so is x*y+z: python's 0.1 is lost
- [0, 2].fma({[-inf], [0.0]}, [-1, 1/3]) is {[-inf], [-1, 1/3]}; with [0.0] alone [-1.0, 0.3333333333333333]. outward these are right
- against the patched library: 923 of 48850 mixed sets differ, 125 of them lose a value (the looked-at ones are points)
- the corrected test itself: 12000 examples green, so rare in fuzz, but it can go red on this
- sum, hypot, _finite_ends oracles skip infinite ends and never form 0*inf

# 198c6c1: the fma fix and the narrower skip
- PASS. corrected oracle against the new fma, mixed to nearest: 0 of 18717 differ (6222 no infinite point, 6256 only it, 6239 beside another piece)
- old (38a92e0) against new: 135 of 6239 changed, all mixed, to nearest, beside; none of the 18717 outward ones, none of 12513 all-float or all-exact ones in either direction. every changed result is the old fma without the infinite point, joined with that point's own
- 134 of 135: each changed end was an exact number, now its double. the other: an end 10**309 is now inf, as [0.1].fma(0, 10**309) and x*y+z are
- 41836 more, 2201 changed: fma at closed operand ends outside the new result 0 times, outside the old one 1448
- skip: 160 of 116400 pairs, all two float ends to nearest, all (1, True); elsewhere 0 differences
- same fault elsewhere: none. mul, div, add, hypot, mul_rev, both classes, 8009 sets each: with an infinite point beside = without it, joined with the point's own. {inf} alone in mul, div, mul_rev against the definition: 18362, 0 wrong. dot raises for 0 * inf. _product_corners has one caller, fma; gmpy2 is not used there
- 72 selected tests pass on python and on gmpy2
