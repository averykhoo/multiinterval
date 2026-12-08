# IV-46 wave 2: detect-first, and literals too long to build (2026-12-08, session 2026-12-08b)

FROZEN 2026-12-08 (session 2026-12-08b): the record of IV-46's second wave and the OQ-1 literal change, built, verified and gated.

Owner D-113, D-116; rulings and calls D-114, D-115, D-117 (fable, OQ-1 and OQ-4), D-118 (the literal fix round's calls).

## Detect-first (`multiinterval/elementary.py`)

- `_beyond` = `_beyond_far` (the old rows) then `_beyond_near` / `_within`: sin, tan and kin at |x| <= 2^-1077; the
  pole-at-zero functions at 2^-1025; cosh, sec, cos, sech, exp, exp2, exp10 at 2^-60; logs within 2^-1080 of 1 (a
  base checked against `_ln_bracket(b)` exactly, a base below 1 flips the side); acos/acosh within 2^-2160 of 1. Every
  threshold is an integer shift compared exactly. x == 0 still goes to `exact`.
- `rounded_inverse_trig`: |k| >= 2^1026 overflows by the sign of k; k == 0 is `sign * rounded(name, v, d * sign)`.
  `rounded_angle`: m == 0 is `rounded('atan', ...)`.
- Plan 2.2 (a residual for near-pole / near-zero periodic arguments) was built, measured and dropped: after wave 1's
  Chudnovsky pi the existing path is as fast (tan within 2^-2e5 of a pole 0.71 s either way) and the residual cost
  every tan/cot call about 30 us.
- Equivalence: 134538 cases (builder; both backends; thresholds' both sides) and 5052 x 3 directions (verifier; HEAD
  vs new on both backends and against MPFR directly): 0 differ, sign of zero included.
- `tests/test_detect_first.py` checks every row against arb (>= 4096 bits) and MPFR (3600 bits, directed), both sides
  of each threshold, both signs, three directions, including 2^-200 and 2^-1000 for exp/cos/cosh/sech, whose
  `tests/test_backend.py` hard points moved to 2^-58 and 2^-59 (the nearest that still reach a backend).

| probe (pure) | before | after |
|---|---|---|
| asin, k = 10^100000 | > 60 s | 0.005 s |
| sin_rev(M(.5, 1), M(0, 10^100000)) | > 60 s | 0.46 s |
| atan2, m = 0, q = 2^-1e6 | 5.3 s | 8e-5 s |
| asin, k = 10^8000 | 5.1 s | 1e-4 s |
| log2(1 + 2^-2e5), gmpy2 | 0.97 s | 0.01 s |

## Literals too long to build (`multiinterval/literals.py`, D-117, D-118)

- An end whose real magnitude k (base^k <= |end| < base^(k+1), mantissa zeros and point counted) puts it past
  `EXACT_RESULT_LIMIT` bits is not built: it becomes the open float enclosure `M(10) ** e` gives, with
  `PowerLimitWarning`. The buildable limit is |e| <= 1048576 for decimal (`exact_power_bits(10, n)` is 4n), not the
  ruling's 1262611; hex past |p| > 2097152. `[0e3000000]` is `[0]` at once. `_com` on an unbounded result is `_dac`.
- Ordering far ends: one base exactly; a decimal end against a hex end by log enclosures (doubling from 64 bits,
  metered, `_ORDER_BUDGET = 1 << 32`), then exactly by integers (`An*Bd*5^e` against `Bn*Ad*2^(p-e)`) whenever
  232 |e| <= 100 (EXACT_RESULT_LIMIT + hex mantissa bits). An exact tie needs 5^(e - 4300) to divide the hex
  mantissa (so a mantissa of at least log2(5) (e - 4300) bits, inside that allowance); a tie with e < 0 forces
  |e| < 6200. So the remaining refusal (`UndefinedOperationError`, too close to order) hits only a near tie, never an
  equal pair: `[H, 1e1900000]`, H the top 9000 bits of 10^1900000. The constant was 233 until the last verifier found
  it refused a real tie past e = 519617673 (a 300 MB literal); 232 < log2 5 does not.
- Exponents with leading zeros are read (HEAD refused `[1e000...05]`); long hex mantissas stay accepted as at HEAD.
- Two verifier rounds failed it first: F1 (a hex end judged by its written exponent: `[0x1<524288 zeros>p-2097153]`,
  exactly 1/2, became `(0, 5e-324)`), F2 (a 200-bit log key mis-ordered a decimal and a 300-bit hex end), then C2
  (equal far ends of the two bases refused where HEAD accepted them). All fixed and pinned.
- Checks: buildable literals against HEAD (900, 1500, 700 random: 0 differ); coerced ends sound and tightest (487);
  18983 exact comparisons against Fractions, 5288 of them ties: 0 wrong; 264 sign/order/spelling cases: 0 wrong.

| literal | before | after |
|---|---|---|
| [1e100000000] | never ended | instant, (MAX, inf) |
| [1e3000000], [0e3000000] | 0.99 s | instant |
| [1e-3000000] | 1.69 s | instant |

## Sabotage

Detect-first: 9 (builder) + 5 (verifier) + 6 (oracle tests), each red. Literals: 11 + 9 + 4 + 8 across the rounds,
each red, including the earlier survivors (the hex fraction shift, the upward normalise, the sign in `_compare`, `>`
in `_at_least`, the upper-end warning, the `+1` of `_ln_enclosure` pinned by `n=0xf14cfb4253ca0e37000dffffffffff,
e=-40, q=64`). All in copies of the package run from their own directory.

## Gate

On the committed code (after the 233 -> 232 change): gate:itf 27878, gate:rest 7963, gate:gmpy2 35841, all passed;
`tools/gate.py status --require commit` exit 0.
