# IV-97 part C notes (branch iv97c). scratch: /tmp/tmp.dxWA4C3Yjy (oldp/ = package at 2e7aeda)
- built 1 (row in _beyond_far), 13 (EVEN at closed 0), 6 (_PastDoubles float subclass keeps the exact length), 25 (_check_limits), 22 (_times_far), 23 (_root_slope Dual branch, _with_slope).
- harness: ad.py (random old/new), ref.py (Decimal, 70 digits). found and fixed on the way: recursion at u=2**510 with a pole of acoth; du/h/h overflowed in the quotient rule (now 1/h*du*1/h).
- not in scope, seen: the FIRST derivative of a negative fractional power, (x*1e-300)**-0.2, is [-inf] (true 1e60); inf + finite Size stays inf (pinned by IV-73's test).
- AD old/new, 24000 cases (seeds 107-109, half aimed at the edges): 1974 differ, all in atan/acot/acoth/rootn/pow (22, 23) and the 0.0 ends (13). every changed outward answer encloses the Decimal reference; changed nearest answers at a point are never worse than the old beyond a few ulps. two left where the inner a*x itself overflowed to inf (nearest), so the hull lost the [0] by accident of the old one.
- third derivatives: rootn/atan improve too; pow's keep their old tangent (halving loses bits there).
- acot/acoth old/new at +-2**1068..2**3000, three directions, both backends: 608 of 608 equal (all settle on the old code), gmpy2 = python.
- values and Size sums old/new, 80000: only 1.0 -> 1 for cos/sec/sech with a closed 0.0 end, and nan -> finite Size lengths.
- newton/solve old/new with 1215 valid tol/max_steps/set combinations: equal. timing: within noise (up to ~4% on a derivative of atan, a second derivative of ** 0.2).
- tests red on 2e7aeda (36 of 42), green now; 2252 + 1049/2530 + doctests 138 green; lint green.

## follow-up on fc1ec0f (after iv97c-verify.md)

- 22: `_times_far` checks a third derivative that overflows (`checked`, `_overflows`, `_third_or`) and takes those parts from the plain product; outward the intersection of the two, to nearest the plain one, or the join where the plain one overflows too. first and second derivatives are not touched by it. not the prototype as it was: that one also replaced second-derivative parts, could take an empty plain part, and left `(t*1e202).acoth()` over `[1e-49, 1e-3]` and `[-0.0033, inf)`.
- 25: `_check_limits`: any `Real` or `Decimal`, for both; nan or negative ValueError; bool, str, None, complex, arrays, timedelta64 TypeError. the value is not converted.
- CHANGELOG 22, 23, 25 reworded.
- aimed comparison (aim.py, 9000 cases, exact references, d1-d3 of atan/acot/acoth): d3 held in 2e7aeda and lost now: 0 (fc1ec0f lost 77 of the 4000 of seed 1); outward misses 0. d1/d2 identical to fc1ec0f on the checker's grid (1058), the 9000, and 6000 general cases.
- left as in fc1ec0f: 2 sample points of 9000 cases, nearest d2 over a piece, held in 2e7aeda and not now.
- committed f5eb59e on iv97c, not pushed. tests: nested_derivatives+solver+solve 438, autodiff+gradient+doctests 855, lint green; 23 of the new or changed tests fail on fc1ec0f
