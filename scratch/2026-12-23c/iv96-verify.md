# IV-96 verify: 1a2d3aa vs 1f8303f, scripts /tmp/claude-0/s/345733957110/scratchpad/iv96v
- left.py: ~43,000 uses of leftovers (22 sources x 90 ops x 6-9 contexts x M/O/D): only s**0 passes (constant 1, right)
- memo2.py (lru_cache on everything): 21,000 trees x4: no new error, no changed value (few 1 vs 1.0 key hits, fewer than old)
- FOUND: lru_cache'd own chain rule at a CONSTANT Dual: sq=lru_cache(None)(lambda u: Dual(u.value**2, 2*u.value*u.derivative)); derivative(lambda x: x*sq(Dual.constant(M(3))),2) twice: [9], then NestedDerivativeError; 1f8303f and v211 [9],[9]. same at 0*x+3, x**0
- lazily kept x/x, x-x: raises (constants in v211)
- un-nested 8,000 expressions + 700 newton/solve systems: 1a2d3aa == 1f8303f byte for byte; lru_cached F: same results (700)
- tests 1256 plain, 1256 gmpy2, doctests 8, lint green; speed no change
- v211 vs new: rc.py/rcc.py, 50,112 subexpressions, 3,374 differ, 2,197 root causes, all at one op; by cause: quotients/reciprocal/rootn(-n) IV-76; pow, asinh.., tanh.., roots, log bases, 0 stays 0, outside the domain IV-82; 5 value changes not autodiff (exp overflow end, exact-vs-float tie)
- newton with that own rule at 0*x+3: v211 finds [3.0]; 1f8303f and 1a2d3aa both raise (IV-95 already)
- v211 vs new, 700 newton/solve problems: 679 same, 18 other boxes, 3 other unique counts (IV-15 splits; not each traced)
- value-keyed cache in one solve: [g(x)+y-10, g(y)-x-6], g a square cached per call, on [0,3]^2: no root returned (true one near (2.657, 2.942)), v211 the same; with a kept cache some problems raise, some still answer ()
- pickled in one run, loaded in another: [27] silent, as v211 [27]
- async task started inside a derivative, computing with a leftover after it is over: raises (v211, 1f8303f: value)
- fuzz fz.py 5,000 nested + und/leak/sem/lru old vs new: only leftovers changed
VERDICT: PASS-WITH-NOTES

## loose ends against v2.1.1 (1f8303f; 44 archive copies of the library commits, scripts bs.py, cov2.py in iv96v)
1. the 5 value changes ARE covered (correction: the first report said no entry matched). all right.
- f0ab568 (IV-85, CHANGELOG line 61): M(1.152921504606847e18, 10**30): exp, exp10 [inf] -> (1.7976931348623157e+308, inf]; coth [1.0] -> [1.0, 1.0000000000000002). M(10**30).exp() was (1.79e308, inf) already, so the end is the exact end's own value
- 5df0d88 (IV-84, line 50): M(10**30, 1e300) - M(-2, 2.128) starts at 10**30+2, was 1e+30 (which is 10**30 + 1.99e13, so it left out 10**30+2); the other is the same at 10**60
2. 21 solver problems, first commit that changes each: e6bdf17 (IV-15) 18, 5eecb91 (IV-82, last digits) 83, 96; ff973ce (IV-76) 267. ff973ce changes 7 of the 18 again.
- 371: v211 proved the point [0]x[0] on a LINE of zeros x=-y (F exactly 0 at a split point); new splits elsewhere, 0 proved. 407: line x=y, reverse case (0 -> 1, [-1]x[-1])
- 564: about 2578 zeros, max_steps=40 ends both; 1 -> 3 proved, each holds exactly one true zero (closed form)
- no true zero outside the boxes, either version: 2578 closed-form zeros of 564, sampled zeros of the others; 78, 224, 278, 643 gave no zero to sample
3. fuzz F seed 77 OFF: 1/(c/x), c=8.095e-320: derivative 1/c = 1.235e319 is past the largest double, [inf] is right; the oracle has no overflow. O gives (1.79e308, inf)

## c456702 (follow-up)
- tnt.py/tnt2.py: random programs (reads, copies, pickles, nested, gradients, exceptions, threads, contexts, hand Duals), same program at 4 points; a kept Dual accepted later must be the same at all: 15,000 programs, 255,000 kept: leaks only those 1a2d3aa has too (Dual made in a helper thread from x.value; x.value through an inner gradient)
- fu1.py: claim ok, sq(x)*sq(C) raises as stated
- un-nested 6,000 expressions + 700 solver problems == 1f8303f; lint green; 1104 tests+doctests pass; speed (10 interleaved processes, CPU time, minimum) 0.96-1.01 of 1f8303f
- FOUND gr.py: memoised own rule, sq(x)*sq(C): ONE gradient/jacobian/newton/solve raises, not only a later derivative (gradient(lambda x, y: sq(x)*y*sq(Dual.constant(M(3))), [2, 5])); docs/CHANGELOG say "later derivative"
- cx.py: context of a finished inner derivative run by hand inside newton's F at a point: leftover used silently (1a2d3aa raised); contrived
VERDICT: PASS-WITH-NOTES
