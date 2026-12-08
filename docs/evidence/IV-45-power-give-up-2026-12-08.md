# IV-45: rounded_pow gives up with PrecisionLimitWarning instead of stalling (2026-12-08, session 2026-12-08a)

FROZEN 2026-12-08 (session 2026-12-08a): the record of IV-45's build and verification, not updated after it.

Owner words: D-105, D-107, D-109, D-111. Calls and rulings: D-106, D-108 (fable, the metered budget), D-110 (the new
warning class), D-112 (fable, the budget is not a setting). Three build rounds, each checked by a fresh verifier.

## What changed

- `elementary.py::_Work`: integer work meter, `cost(q, terms, ln2) = (terms+12)*q*isqrt(q) + (q*q//4 if ln2)`;
  `can_double()` charges the iteration just run, then checks the next (2q, terms doubled) fits `_POWER_BUDGET = 1 << 36`.
  No clock.
- `elementary.py::_ziv(work=, start=, last=)`; `rounded_pow`'s second loop resumes at 2*`_ZIV_EXACT_CAP`, metered.
  When it gives up: DOWN/UP return the outward neighbour (at most one ulp loose, a valid bound); NEAREST returns the
  even-mantissa neighbour (within one ulp, may not be the nearest), never ±inf for a finite value (±MAX instead).
  Each warns `PrecisionLimitWarning` (new, not ignored by default), naming `pow` or `pown`, no numbers, naming the
  remedies `simplefilter('error', ...)` and `MULTIINTERVAL_BACKEND=gmpy2`.
- `_log_rational` / `_exp_fix` skip ln 2 when its multiplier is 0: same enclosures as before (3000 + 3000 random
  inputs and 1200 `rounded_pow` results identical to the parent commit), and `(1+2^-300000)^600` went from 36-40 s to 0.7 s.
- `PowerLimitWarning` keeps its meaning (an exact power too long to build, tightest enclosure returned) and stays quiet.
- gmpy2 rounds exact dyadic operands up to 2**20 bits in MPFR and answers tight there without the warning; this is the
  one documented difference between the backends (`tests/test_backend.py`).

## Timings (pure path, this laptop, 2026-12-08, fresh process, DOWN / UP)

| case | budget 2**36 |
|---|---|
| (1+2^-10000)^10000 | tight 0.01 / 0.00 s (the fixed 8192-bit cap of round 1 gave up) |
| (1+2^-100000)^1000 | tight 0.08 / 0.07 s |
| (1+2^-300000)^600 | tight 0.71 / 0.64 s |
| (8+2^-30000)^(1/3) | tight 0.10 / 0.02 s |
| (2+2^-2000000)^600 | gives up DOWN 7.28 s; UP settles tight 0.47 s |
| (3+2^-2200000)^32 | gives up 10.86 / 12.53 s |

Before: both give-up cases ran the uncapped Ziv loop towards 2**22 bits (a hang). The RISK-2 example `(3+2^-2M)^600`
never stalled (3^600 is not near a double).

## Sabotage (each red, then restored)

Budget forced to 1<<20; NEAREST returning round(hi); either warning dropped; the class added to the ignore filters;
`_even_mantissa` returning the odd neighbour; `can_double` checking before charging; `_ziv` ignoring `start=`; the
±inf guard removed; the name hardcoded to `pow`. Removing the ln 2 skip makes a test hang rather than fail.

## Gate on the committed code

gate:itf 27878 passed, gate:rest 7305, gate:gmpy2 35183; `tools/gate.py status --require commit` exit 0; lint clean.
`tests/test_pown_huge.py`: 111 passed in about 37 s (about 25 s added).

## Left

IV-46: the named functions stall the same way on tiny exact arguments (exp(2^-200000) 9 s, cos 35 s, growing about
quadratically); the same meter is the backstop there, `_beyond` first (D-108).
