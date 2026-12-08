# IV-46 wave 3b: the periodic residual, pi's charge, two test gaps (2026-12-09, session 2026-12-08b)

FROZEN 2026-12-09 (session 2026-12-08b): the record of IV-46's wave 3b, built, verified twice and gated.

Decision D-119 (PROVISIONAL), with one correction found in verification: the residual's precision is not "pi to about
size(x) + 1100 bits" fixed in advance; it doubles from 64 bits and lands on bits(d) + 128 only when a doubling would
pass it, so its cost tracks the precision |r| actually needs (within 2x), never the denominator's length alone.

## What changed (`multiinterval/elementary.py`)

- `_residual`, `_quarter`, `_periodic_enclose`, `_Resolved`, tables `_QUARTERS`, `_RESIDUAL_BITS`, `_ROWS`: for an exact
  x where Ziv is still unsettled at p = 256, r = x - k pi/2 decides a zero, pole or extremum of sin, cos, tan, cot,
  sec, csc and answers it as the `_beyond` rows do (tight, no warning). Not limited by the work budget (D-119; owner
  D-116 OQ-5): its cost is bounded by the input's length.
- Termination: for k != 0, x = n/d, |r| = |k|/2 |pi - 2n/(dk)| with the reduced denominator Q <= d|k|; Mahler (1953,
  Mahler Selecta p. 561, Theorem 1): |pi - p/q| > q^-42 for integers p, q >= 2 (|pi - P| > 1/8 for Q = 1); so
  |r| > 2^-(42 (bits(d) + size) + 1) and the sign of r is known by that precision. The guard
  `42 (bits(d) + size) + 2` cannot fire on a real argument; k = 0 (|x| <= 3/4) has r = x exactly and is a
  `_beyond_near` row or settled by Ziv.
- `_pi_units`: the charge is multiplied by 5/2 above 2^20 bits (measured 0.24-0.28 ns per unit below, 0.47-0.62 above;
  conservative, never undercharges). No pinned give-up moved.

## Timings (pure, DOWN)

| case | HEAD (4844089) | wave 3b |
|---|---|---|
| tan, x = floor(pi 2^3000)/2^3000 + 2^-D, D = 2^20 | 0.020 s | 0.013 s |
| same, D = 2^21 | 0.041 s | 0.024 s |
| sin, same, D = 2^22 | 0.083 s | 0.047 s |
| tan pole, K = 1e6 | 8.0 s | 3.2 s |
| sin zero, K = 1e6 | 3.9 s | 3.3 s |
| tan pole, K = 4.3e6 | ArithmeticError (46 s) | 46.9 s, tight |
| sin zero, K = 4.3e6 | 14.5 s, warned give-up | 49.9 s, tight |
| sin(pi/2 -), K = 1e6 | 14.0 s | 0.00 s |

A first version jumped to pi at bits(d) + 128 at once: it was faster on the K cases (2.2 s, 32 s) but made the D rows
1.7-28 s; the verifier's F1, fixed by doubling.

## Verification (two opus verifiers): PASS WITH NITS, twice

- Against an arb oracle rounded by Fraction arithmetic: 18144 calls at K = 70-20000 (6 names, 3 directions, offsets,
  denominators 2^K, 3^j, 10^j), 2592 at K = 1e5, 10152 at continued-fraction convergents of m pi/2: 0 mismatches.
- Ordinary calls: 36054 (random doubles, decimals, rationals, known hard doubles): 0 entries into `_residual`,
  identical to HEAD, 48-62 us per call either way.
- Equivalence with HEAD: 18000 rows x 2 seeds x 2 backends, identical; at a budget of 2^22 every differing row is one
  where HEAD gave up and wave 3b is tight (equal to arb on all 72000).
- Sabotage: builder 12 rows and verifiers 9, each red, among them a flipped cot quarter, swapped cos rows, the guard
  factor 21/22, the jump restored, the landing unbounded, `_pi_units` reverted, a stale `last` in `_ziv`, the atan2
  remedy for m = ±2 (the last two are wave 3's test gaps, closed here). Nit: a guard factor of 30 stays green (the
  guard is unreachable either way).

## Gate

2026-12-09 on c:fea27d66ab5d: gate:itf 27878 passed (52 s), gate:rest 8030 passed (828 s), gate:gmpy2 35908 passed
(226 s); `tools/gate.py status --require commit` exit 0.
