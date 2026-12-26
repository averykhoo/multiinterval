IV-100 verify: started on d80a61a
- differential old/new (607 lines newton/solve n=1/n=2, max_steps 0..150) identical; default-limit abs(x)-x, 0 on [-1,1], abs(x)-x on [0,1], tol=1e-2: same md5, one warning at user line
- 434 touched/neighbour tests pass, lint green, 8 sabotages all red, restored
- FAIL finding: newton docstring says of a continuum "most unproved"; every finished run gives n+1 unique points and n unproved (tol 1e-2 on [0,1]: 257 roots, 129 unique, 128 unproved)

## round 2 on ae62513
- old/new differential: 1697 cases identical (incl. default-limit abs(x)-x); docstring counts confirmed: 33/17, 257/129, 2049/1025, default 6677/3326; sin^2+cos^2-1: 1 unique
- solve n=1 and n=2 at default: one warning each at the user's line; 9999 and 1 silent
- 564 tests (solver, errors, applicator, autodiff), solver doctests 3, README doctest, lint green; 6 sabotages red, restored, tree clean
- verdict: PASS
