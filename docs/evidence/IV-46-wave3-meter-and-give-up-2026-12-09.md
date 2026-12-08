# IV-46 wave 3: one work meter and the give-up at every metered site (2026-12-09, session 2026-12-08b)

FROZEN 2026-12-09 (session 2026-12-08b): the record of IV-46's third wave, built, verified and gated; the docs are wave 4.

Decisions D-105..D-118, esp. D-108 (the metered budget), D-110 (`PrecisionLimitWarning`), D-112 (not a setting),
D-115 (one ContextVar meter per value rounded, `_WORK_BUDGET = 1 << 36`), D-116 (OQ-2: the compare corner gives up to
the outer double, closed).

## What changed

- `elementary.py`: `_Work` (`now`, `last`; `can_double` charges the iteration run and predicts the next as
  `now*181//32`); `_METER` ContextVar, `_charge`, `_units`, `_metered`; `_cached` charges on every call (a hit costs
  what a miss does, so no result depends on call history) and computes with no meter active; the kernels (`_exp_fix`,
  `_log_rational`, `_atan_rational`, `_series_sin_cos`, `_sqrt_fix`, `_sqrt_fractions`) charge; `_ziv` reads the
  active meter and gives up only from an enclosure whose ends round to neighbouring doubles; `_give_up` (IV-45's
  texts); `rounded(op=)`, `rounded_angle` (m != 0), `rounded_inverse_trig(op=)` (k != 0) and `compare(op=)` metered.
- `functions.py::lower_end` / `segment`: `compare` metered only where the two doubles are equal or neighbours; on a
  give-up the outer double, closed. `reverse.py::_trig_branch` passes `sin_rev` / `cos_rev` / `tan_rev` down.

## Timings (pure, DOWN, exact argument 64000 bits from a breakpoint, budget 2^36; HEAD -> now)

| case | HEAD | now |
|---|---|---|
| sin_rev | 74.1 s | 10.4 s, warns |
| log | 69.4 s | 9.1 s, warns |
| atan | 39.9 s | 4.3 s, warns |
| atan2 | 37.3 s | 3.8 s, warns |
| compare corner | 33.0 s | 4.3 s, warns |
| sin | 27.3 s | 2.7 s, warns |
| sinh | 12.2 s | 12.3 s, settles tight, silent |

At 16000 bits every case settles, silent and identical to HEAD.

## Verification (opus verifier, built nothing): PASS WITH NITS

- Soundness against arb: 984 give-up rows at 6000 bits over 44 site labels (29 named functions, log base 7, rootn,
  atan2 with m = 0, ±1, ±2, inverse trig k = -2..3, pow) and 120 at 20000 bits: 0 bad. 12 compare-corner give-ups
  return the outer double closed and contain arb's value.
- Meter: identical check sequences cold, warm and in 4 shuffled orders; 21 threads and asyncio tasks reproduce the same
  traces; worst actual/predicted next charge 0.966.
- Equivalence with HEAD: builder 25000 + 5331 ties; verifier 5648 per backend: 0 differ, no warning.
- Sabotage: builder 17 red; verifier 5 red, 1 equivalent, 2 test gaps (a stale `last` in `_ziv`; the atan2 remedy
  for m = ±2), closed in wave 3b.
- Near a zero or pole of the periodic functions the value is tiny or huge and pi dominates: sin/tan/cos at 2^-K from
  a zero 0.29 s (K=2e5), 0.83 s (5e5), 3.6 s (1e6), 16.5 s (2e6); a tan pole 7.5 s at 1e6. About K^2, bounded by the
  input's length (D-116 OQ-5: no give-up to the whole range). Beyond that a sin zero at K = 4.3e6 gives up (DOWN
  -5e-324, UP 5e-324, warned, sound), where HEAD raised `ArithmeticError`; a tan pole at K = 4.3e6 still raises
  `ArithmeticError` (`_div` retries to `_MAX_PRECISION`): wave 3b.
- Nits: a directed give-up next to overflow returns ±inf for a value a hair below MAX (as pow did in IV-45; a valid
  bound; NEAREST gives MAX); unmetered entry points (`floor_over_pi`, interval sin) charge an active meter, harmless.

## Gate

gate:itf 27878, gate:rest 8009, gate:gmpy2 35887, all passed on this code; `tools/gate.py status --require commit` exit 0.
