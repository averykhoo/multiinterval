# IV-46 wave 1: speedups that change no result (2026-12-08, session 2026-12-08b)

FROZEN 2026-12-08 (session 2026-12-08b): the record of IV-46's first wave, built, verified and gated; later waves have their own.

Owner D-113 ("use this pattern for anything that might stall"); D-114, D-115 (plan calls, PROVISIONAL); D-116 (owner
answers OQ-2, OQ-5); D-117 (fable: OQ-1, OQ-4). The audit found about 18 sites; wave 1 removes the cost of the ones a
speedup can, changing no double and no flag. Waves 2-4 (detect-first, the metered give-up everywhere, docs) follow.

## What changed

- `elementary.py::_pi`: Chudnovsky binary splitting (`_chudnovsky_split`); every term ratio < 4934/C^3 < 2^-45.5, so
  the first omitted term is below 2^-(p+86).
- `floor_over_pi`: integer floors; `_sin_cos`: no pi for |x| <= 3/4, `_round_half_even` for k.
- `_ln_bracket` (1/2 <= x <= 2): from the top 64 bits, rounded outward where bits are cut.
- `_iroot`: Newton seeded from the root of the top bits; `_exact_root` first asks `_not_a_power` (24 residue primes,
  only ever says "not a power": for p not dividing m, (m^k)^((p-1)/g) = 1).
- `_enclose('asin')` for |x| > 1/2: ±(pi/2 - acos|x|). `_log_rational` from integers, no Fraction normalisation.
- `functions.py::_Function.lower_end` / `segment`: order the ends by their rounded doubles (monotone within one
  rounding direction); `elementary.compare` only when one end is rounded to nearest and the other is not, or on a tie
  of equal doubles with different flags (the OQ-2 corner, metered in wave 3).

## Timings (pure path, this laptop, 2026-12-08, one subprocess each; "before" with other load)

| probe | before | after |
|---|---|---|
| floor_over_pi(10**100000) | 8.1 s (13.5 s busy) | 0.37 s |
| sin(Fraction(10**100000)) | 7.7 s | 0.37 s |
| cbrt(10**10**6) | 31.8 s | 0.17 s |
| rootn(7**10**6, 1000) | > 60 s | 0.71 s |
| _ln_bracket(2 - 2**-2000000) | 18.7 s | 0.007 s |
| asin(1 - 2**-400000) | 31.6 s | 0.003 s |
| _pi(332256) | 7.4 s | 0.32 s |
| _log_rational(10**10**6, 64) | 26.4 s | 0.17 s |
| cos over [-1/3, 1/3 + 2**-64000] | 59.5 s (62 s busy) | 0.001 s |

## Verification (an opus verifier that built nothing): PASS WITH NITS

- Equivalence against the parent commit: 69314 cases (scalar functions in three directions, pow, roots,
  floor_over_pi, 30000 interval cases over 12 functions, both classes, exact/float, open/closed): 0 mismatches;
  20000 targeted ordering ties: 0 mismatches (compare calls 8323 -> 2116).
- pi enclosure against arb at every p in 0..11999; floor_over_pi against arb on 16000 cases; `_iroot` against
  gmpy2.iroot on 30000; no false rejection on 20000 planted powers plus every m^k < 2^60.
- Its two test gaps closed: `test_pi_encloses_arb_pi_at_every_precision` (an upper end off by one fails at 137 p in
  0..7999, all off the multiples of 64 `_cached` computes at) and `test_cos_even_shortcut_keeps_either_ends_flag`.

## Sabotage

A1's 20 rows (ratio constant, term count, signs, floors, bracket cuts, seed, residue filter, asin route, each revert to
the old algorithm against its stall test), B's 10 rows (order, exact-end rule, tie shortcuts, mixed-mode guards, the
time bound), the verifier's 4 red and the 2 gaps above: each red, then restored. Two leaks the first gate found and
fixed in the new tests: python's int-str limit and flint's global precision, both now restored per test.

## Gate on the committed code

gate:itf 27878 passed, gate:rest 7762, gate:gmpy2 35640; `tools/gate.py status --require commit` exit 0.

## For the owner (D-116 OQ-2)

The mixed corner's end is open when the chosen input end is open, or when it is an exact end whose value is
irrational (directed rounding moves it past the value). A give-up there takes the outer double closed: no extra ulp when
the two doubles are equal, one ulp when they differ by one (sin over [0.6, pi~ - 0.6 ± 2^-3992] gives ...353 open or
...354 closed by the perturbation's sign). It still stalls (K=16000: 4.6 s) until wave 3's meter.
