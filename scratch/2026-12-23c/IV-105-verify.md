# IV-105 independent verify (NEW b6ecb68, OLD 0c8bcc9): PASS
- oracle (exact Fraction jets; mpfr 3000 bits for **), every op with an outward operand, derivative 1-3 levels, gradient, jacobian, plain/decorated: NEW 0 misses of 41698 (13703 + 4827 + 23168) + 28063 on two more seeds, 0 misses; OLD 56/12572, 127/22082, 7/5151 misses.
- one-class old/new (M, O, subclasses): 20000 random less 30 timed out + 2000 overflow cases, 0 differences (repr, class, decoration, live, warnings, exceptions).
- mixed old/new: 20000 + 2000 cases: 139 + 63 results differ, no warning or exception differs (296 NestedDerivativeError cases; 23 timed out).
- solver: a mixed quotient is reached only with an inner derivative at a point named as MultiInterval beside an outward constant, in an f that takes decorated and bare x alike. there OLD newton lost the zero 97/400, solve 32/150; NEW 0, 0.
- tests 486 + 72 passed, doctests ok, lint green; sabotages (in a copy) all red: quotient line 2, Dual conversion 4, hypot name 1, literal op/operands/repr 1 each.
- speed: one-class unchanged within noise; mixed c/x about 1.35x (outward square).
