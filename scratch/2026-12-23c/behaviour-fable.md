# behaviour review for 2.2.0 (fable, 2026-12-24) - notes
scripts: beh1.py beh2.py beh3.py (+ p3..p11.txt probe lists) beh6.py beh8.py beh9.py, all run with /usr/local/bin/python, exit 0.

## candidates
1. CHANGELOG Unreleased: 83 bullets, 37 kB, no grouping, order is by task; headline items (nested derivatives,
   solve 2-12x fewer calls, python >= 3.12.5, results changes) are buried. no code change.
2. newton on a continuum of zeros (beh9.py): `newton(lambda x: abs(x) - x, MI(-1, 1))` -> 6631 abutting Roots, 3302
   of them `unique=True` single points (bisection points where f is exactly 0), 12.6 s; f = 0: 6677 Roots, 3.8 s.
   max_steps exhaustion is silent (no warning, nothing in the result). docstring says "a continuum of zeros is
   bisected down to tol"; D-19 fixes tol/max_steps, nothing on merging or a signal.
3. warning text carries the operands, so python's once-per-location filter never dedupes: 1000 distinct x / [0] in
   a loop -> 1000 warnings printed (same x 1000 times -> 1).
4. Dual.constant(2.0) -> TypeError "expected a MultiInterval or a DecoratedInterval, got float"; Dual.variable(2)
   and derivative(f, 2) take a number. same in 2.1.1.
5. warnings name internal ops: `MI(3) // MI(0, 2)` HullWarning says "floor:"; derivative(lambda x: x.sqrt(), 0)
   IndeterminateResultWarning says "div([1], [0])" (user wrote neither).
6. from_pieces 3-tuple `(lo, hi, lo_closed)` newly documented in 2.2.0 (IV-97): (2, 3, False) is (2, 3].
7. MI(1) == 1 is False (D-40 structural ==) while `1 in MI(0,2)`, `MI(0,1) | 5`, `MI(1) < 2` coerce. 3.0 with the
   MI == OMI question.
8. MI.parse('[0.1, 0.2]') floats vs text_to_interval exact [1/10, 1/5] (D-55): by design; OMI.parse('[0.1]') is the
   double, does not hold 1/10.

## checked, fine
constructors and their errors, bool/float/int, TruthSet bool errors, set algebra, relations, mid/wid/rad (wid/rad
round up), warning stacklevel (points at the user's line, also through numpy, derivative, decorated), numpy ufuncs
and object arrays, np.float32 exact, 1788 layer (Interval, text/nums constructors, numeric ops, -0.0 inf), decorated
ops, reverse ops with hull warnings, nested derivatives (2 and 3 deep, kept Dual refused with a clear message),
newton/solve argument validation and messages, time layer basics.

## not checked
gmpy2 backend, pandas, threads/asyncio, performance, the docs site, IV-92/98 warnings in progress, exhaustive
value correctness (the line review did it), type-checker experience.
