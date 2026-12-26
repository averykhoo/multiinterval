# warn-verify notes, 75a781a vs parent 2118987 
old/ new/ are git archives
- cmp.py/diff.py seed 1: 2493 cases, 0 result diffs, 0 changes in other warnings
- FAULT: tan'' over [1.5,1.6], [4,5]; cot'' [2,4]; sec'', csc'': new BLOWN warning with no overflow (pole pi/2 not in {-1,0,1}) (fa.py)
- pytest (12 files + module doctests + README) in new/: see pytest_new.txt, exit 0
- state.py: threads, asyncio, generators, exceptions, -W error, saved contexts, attribution, solver under -W error: all ok
- FAULT 2: hand-made Dual ops warn ZERO at a singularity with no overflow: (Dual.variable(M(0.0))**2 + M(0.0,1.0)).sqrt() (hand.py); undocumented
- lint green; new tests on old code: 13 failed, 42 passed
- truth.py (jets in mpmath; t300.txt,t100.txt): nested wrong infinities 15/15 warn; FIRST-derivative wrong infinities 0/16 warn (value overflowed), undocumented
- FAULT 3 (docs): (1/t).atan() 2nd at 1e-200 is {} with NO warning (true 2e-200); same old code. README/docstring say an empty one warns (emp.py)
- misc.py sweep: 530 of 5367 interval draws (tan/cot/sec/csc compositions) newly warn; 0 of point draws for trig; others are real overflows past doubles
- cmp seeds 1,11,12: 5286 cases, 0 diffs. solver 39 lines identical. speed minima equal (noisy box)
- outer `zeroed or nested` clause redundant. VERDICT FAIL
## round 2: 9522eef vs base 71b10a708122efecb30e143d56174697d6e84c1e
- round 2 VERDICT FAIL: gradient x/(2+U(y)), x**(2+U(y)), 1e200**(2+U) lost their ZERO warning (r1 warned; q.py). _quotient_rule and _pow's _made drop dv's live bits; pow hook dropped.
- old faults gone; r2.py/real.py flags 63 and 75, all 75 real overflows; nested wrong inf 19/19 warn; cmp 1698 same; solver same; tests 2937 pass; lints green
- mutants: 15 of 17 caught; `done` and `and nearest` not (see z.py)
## round 3: 4f60cea
- round 3 VERDICT PASS (r3.py, real.py seed 903, cmp seed 57, mut.py 17/17)
