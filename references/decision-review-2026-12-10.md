# Review of the IV-46 PROVISIONAL decisions (D-114, D-115, D-117, D-118, D-119)

- reviewed: `docs/decisions/D-114`, `D-115`, `D-117`, `D-118`, `D-119` (all PROVISIONAL, task IV-46, parent D-113),
  against the code at HEAD, not only the prose
- by: fable (claude-fable-5-2), an independent read-only reviewer, at the owner's request
- date: 2026-12-10
- HEAD: `8fdcbf9d42883acc23e71bd3d3a45b814b8b6f1a` (package version 2.0.0rc2, tag `v2.0.0rc2` at `8aa5707`)
- method: each record read in full, with D-105, D-106, D-108, D-112, D-113, D-116 and the board items IV-45, IV-46;
  code read first-hand; small probes under `.scratch/decision-review-2026-12-10/` (pure-python backend unless said).
  not run: the full suite, the fuzz, `tools/coremath.py check`.
- verdicts: ACCEPT, ACCEPT WITH AMENDMENT, REJECT. sections were appended as each decision was finished.

state of the tree when reviewed: `tools/gate.py status` (exit 0) says `gate:itf`, `gate:rest`, `fuzz-x10` and
`gate:gmpy2` are PASSED on this code (2026-12-09), so a test named below as pinning something is a test that passes.

## D-114: stall sites get a speedup, then detect-first, then the metered give-up

**Verdict: ACCEPT WITH AMENDMENT.** The three-step order is right and everything the record lists is built and
pinned. Two amendments: one sentence of the record is stale, and the audit missed one site that still stalls.

Built, as claimed (all in `multiinterval/elementary.py` unless said):

| claim | code | pinned by |
|---|---|---|
| Chudnovsky pi by binary splitting inside the cached `_pi` | `::_pi`, `::_chudnovsky_split` | `tests/test_long_arguments.py::test_pi_overlaps_machin_and_arb`, `::test_pi_encloses_arb_pi_at_every_precision`, `::test_pi_ratio_bound_holds_for_every_term` |
| integer floors in `floor_over_pi` | `::floor_over_pi` | `test_long_arguments.py::test_floor_over_pi_against_arb` |
| `_ln_bracket` from the top bits | `::_ln_bracket` | `test_long_arguments.py::test_ln_bracket_holds_ln_to_the_bit_of_the_cut` |
| precision-doubling Newton and a residue prefilter | `::_iroot`, `::_not_a_power` | `test_long_arguments.py::test_iroot_of_a_long_n`, `::test_the_residue_prefilter_never_rejects_a_power` |
| asin near +-1 without retries | `::_enclose` (`asin`, the `abs(x) > 1/2` branch) | `test_long_arguments.py::test_asin_encloses_on_both_routes` |
| `_beyond` rows: tiny arguments, logs near 1, acos/acosh near 1 | `::_beyond_near` | `tests/test_detect_first.py` (rows, thresholds, mpfr and arb oracles) |
| rows near a zero, pole or extremum of the periodic functions | `::_residual`, `::_periodic_enclose` | `test_detect_first.py::test_the_residual_against_arb`, `::test_a_pole_past_the_precision_limit_is_answered` |
| `rounded_inverse_trig` with abs(k) >= 2**1026 is overflow; k = 0 and atan2's m = 0 go through `rounded` | `::rounded_inverse_trig`, `::rounded_angle` | `test_detect_first.py::test_a_huge_k_overflows_by_its_sign`, `::test_k_0_is_delegated_to_rounded`, `::test_m_0_is_delegated_to_rounded` |
| ends ordered by their rounded values, `compare` only for a tie | `multiinterval/functions.py::lower_end`, `::segment` | `tests/test_periodic_ends.py` |
| `_log_rational` from integers | `::_log_rational` (never normalised) | `test_long_arguments.py::test_a_former_stall_returns_within_a_bound` |

Sound, as far as I checked:

- every `_beyond_near` threshold re-derived by hand (tiny value under 2**-1075 at abs(x) <= 2**-1077; pole past 2**1024
  at abs(x) <= 2**-1025; the 2**-60 rows against the gaps around 1; the log rows with and without a base; acos and
  acosh at 2**-2160): each row is a true statement about which side of a double the value is on, so a row can only
  return the tight double. the comparisons are integer shifts, no float.
- `_pi`: the tail bound in its docstring checks (4934 / 640320**3 < 2**-45.5, t_0 < 2**24, N terms leave under
  2**-(p+41)). probe 1: against a Machin pi written for the probe, at 64, 128, 1000, 4096 and 30000 bits, the
  enclosure is 1 unit wide and holds it.
- `lower_end`: rounding in one direction is monotone, so the order read from two doubles rounded the same way is the
  order of the values; the mixed case (one end to nearest) still goes to `compare`.

Amendment 1 (the record's text, no code): the last paragraph lists "`compare`'s remaining corner" as *not given up
on*. D-116 (owner, the same day, OQ-2: "Closed and warn is fine") reversed that, and the code follows D-116:
`elementary.py::compare` is metered when `functions.py::lower_end` or `::segment` passes `op`, and returns 0 with a
`PrecisionLimitWarning`. Amend D-114 to say so, so the record does not contradict the code.

Amendment 2 (a missed site, found by probe): **`log` to a base within 2**-K of 1 still stalls**, on both backends
(gmpy2 does not answer `log` to a base). In `::_enclose` the quotient `_div(log x, log base)` raises `_Retry` while
the base's log straddles 0, which is every precision up to K, and each of those iterations computes `ln x` in full at
that precision first. `_ziv` charges a `_Retry` but has no enclosure to give up with, so the meter never ends it.
Measured (probe 2, pure path, this laptop, 2026-12-10, other sessions running), `rounded('log', 3, DOWN,
base=1 + 2**-K)`: K=4000 0.03 s, 8000 0.21 s, 16000 1.28 s, 32000 11.6 s (about 9 times per doubling), and the
first run of probe 1 (K = 2000, 20000, 50000, 100000 in one go) was stopped unfinished after 4 minutes. `MultiInterval(3).log(1 + Fraction(1, 2**16000))` took 4.7 s and
returned `(MAX, inf)`: the answer is an overflow that needs no computing. Past K = 2**22 the loop would end in
`ArithmeticError('... an exact case was missed')`, which is false. The results are right; only the time is wrong.
That is the defect IV-46 was opened for (its brief: `exp(2**-200000)` 9 s), at a site the audit did not list.
The fix is treatment (2), one row in `::_beyond_near` or beside it: when the lower end of `_ln_bracket(x)` over the
upper end of `_ln_bracket(base)` is past 2**1024 the value is `'overflow'` or `'-overflow'` by the two signs (the
existing row for a base already calls `_ln_bracket`); and for what is left, enclose the base's log before the
argument's, with `_tiny_bits` extra precision as `log1p` has, so a `_Retry` costs nothing. Same doubles, same flags.

Also seen, bounded, no amendment needed: a value within 2**-K of 1 with no row is given up at the budget where a row
would be tight and instant (probe 7, at a budget cut to 2**28 to see the route: `rootn(3, 2**100000)` and
`3 ** Fraction(1, 2**100000)` both end in `PrecisionLimitWarning` with `(1 - ulp, 1 + ulp)`; the tight answer is
`(1, 1 + ulp)`). That is treatment (3) working as designed; IV-48 on the board is the same kind of follow-up.

Blocks 2.0.0? The decision does not. The missed `log`-base site is the owner's call: it is the class D-113 said to
remove ("anything that might stall") and D-117 ruled blocking, but its fix leaves every double unchanged, so by
D-117's own split it may also follow in a 2.x patch. My recommendation: put it on the board now; fix it before 2.0.0
only if another rc is acceptable (it touches the scalar evaluator, so it brings the CORE-MATH question and an rc3
with it), otherwise ship and fix in 2.0.1.

## D-115: one contextvar work meter, per call, one private `_WORK_BUDGET`; give up only from an adjacent enclosure

**Verdict: ACCEPT.** Built as written, and the part that matters most, that a give-up is never a wrong bound, holds
by the code's structure and by probe.

Built:

- the meter: `elementary.py::_Work`, `::_METER` (a `contextvars.ContextVar`, default None), `::_charge`,
  `::_metered` (set, and reset by token in a `finally`). metered sites: `::rounded`, `::rounded_angle` (m != 0),
  `::rounded_inverse_trig` (k != 0), `::rounded_pow` (second stage only, the first runs under `_metered(None)`).
- charges by formula, never by real work: `::_cached` charges `charge(top)` on every call and computes under
  `_metered(None)`; `::_inverse_enclosure` replays the units its cached computation charged. pinned by
  `tests/test_precision_limit.py::test_the_charges_are_the_same_cold_and_warm`,
  `::test_a_constant_is_charged_once_whatever_it_calls`, `::test_the_meter_gives_up_at_a_pinned_place`.
- `_WORK_BUDGET = 1 << 36`, private, read at call time in `_Work.can_double` (the tests monkeypatch it); the next
  iteration predicted at `now * 181 // 32`.
- give up only from two adjacent doubles: `::_ziv` returns None only when `not work.can_double() and
  math.nextafter(a, b) == b`; `::_give_up` asserts it again. pinned by
  `test_precision_limit.py::test_no_give_up_before_the_enclosure_is_narrow`,
  `::test_a_give_up_from_absolute_enclosures_is_from_the_last_one`.
- the warning names the operation and the gmpy2 remedy only where gmpy2 answers: `::_gmpy2_answers`,
  `::_GMPY2_REMEDY`; `test_precision_limit.py::test_the_warning_names_the_operation_and_the_remedies_and_no_number`,
  `::test_the_gmpy2_names_are_the_backends`, `::test_the_reverse_ops_name_themselves`.

Numerical soundness:

- by structure: a directed give-up returns `round_rational(lo, DOWN)` or `round_rational(hi, UP)` of an enclosure
  `[lo, hi]` that holds the value, so it is a bound whatever the budget did; adjacency makes it at most one ulp
  from the tight one. the sign flips in `rounded_inverse_trig` (k = 0) and `rounded` (atan at -inf) swap the
  direction with the sign, correctly.
- by probe 3 (budget set to 0, so every metered call that is unsettled at its first adjacent enclosure gives up):
  509964 calls over all 30 names, atan2 with m != 0 and the reverse branches, random rationals, three directions.
  711 give-ups, each compared with the same call at the real budget: **0 bad**. every directed give-up was the tight
  double or its outward neighbour; every nearest one a neighbour. (exit 0, 74 s.)
- probe 4: a real hard case, `sin` of a 3000-bit dyadic just below pi/6, at a budget of 2**22: `(0.49999999999999994,
  0.5000000000000001)` with two warnings; at the real budget `(0.49999999999999994, 0.5)`, silent. the given-up
  result is the tight one widened by one ulp on the end that could not be decided.

Thread and async safety:

- every `_METER.set` is paired with a token reset in a `finally`, inside one synchronous call with no `await` or
  `yield` between, and each call makes its own `_Work`. so a ContextVar is more than enough, and nothing leaks.
- probe 4b: 8 threads, 480 calls of the hard case at the small budget: all 480 equal the serial result. probe 4: 8
  asyncio tasks interleaved at `await asyncio.sleep(0)`: all equal the serial result. `_METER.get()` is None after
  the calls, and after a call that raised (the warning turned into an error). the repo's own
  `test_precision_limit.py::test_a_meter_is_charged_by_its_own_thread_only` and
  `::test_no_meter_is_left_active_after_a_call` pin the same.
- not the meter's fault, but a user will meet it: `warnings.catch_warnings` is not thread safe, so *recording* these
  warnings from several threads is unreliable (my first thread probe counted warnings and "failed" for that reason
  alone; the doubles were identical). IV-19 on the board already says this for the numpy adapter.

API and semver exposure for 2.x:

- public and frozen: the class `PrecisionLimitWarning` (`multiinterval/__init__.py::__all__`) and its guarantee.
  private: `_WORK_BUDGET`, `_Work`, `_METER`. README (stability section) and `errors.py::PrecisionLimitWarning` both
  say the budget's value and unit are not kept and a 2.x may return the tight double where 2.0.0 gave up. that is
  the sentence that makes later improvements (the row above, IV-48) non-breaking. good.
- the warning is not ignored by default, and is attributed to the user's line (probe 4: `filename` is the probe's
  own file). under `-W error` or pytest's `filterwarnings = error` a give-up raises from inside an operation; the
  docstring says so and names it as the way to refuse.

What a user may find surprising (all documented, none a reason to reject):

- "per call" means per value rounded. one interval operation rounds two ends, so it can take two budgets; an
  operation on n pieces up to 2n. the alternative (a budget per operation) would make the result depend on the
  order the ends are rounded in, which is worse. accept the trade.
- the budget bounds the work only where a give-up is possible. an unsettled enclosure that is not yet two adjacent
  doubles, or an iteration that raised `_Retry`, runs on past the budget: that is what keeps the one-ulp guarantee
  "without exception", and it is the right priority. the only input I found that exploits it is the `log`-base
  site under D-114 above; the other wide-enclosure cases are closed by the `_beyond` rows and `_residual`.
- "nominally about 17 s" is a figure for one laptop on one day; the docstring says so.

Blocks 2.0.0? No.

## D-117: a decimal literal too long to build is coerced to its float enclosure with PowerLimitWarning; IV-46 blocks 2.0.0, via an rc2

**Verdict: ACCEPT WITH AMENDMENT** (the amendment is to the record's numbers, not to the code).

Independence note: D-117 was ruled by `claude-fable-5-2`, the model writing this review. I re-derived it from the
code and by probe rather than from the ruling's argument, but the owner should weigh this verdict as less
independent than the other four.

OQ-1, built:

- `multiinterval/literals.py::_scaled` returns a far `_End` (not built) when `exact_power_bits(base, abs(k))` is past
  `elementary.EXACT_RESULT_LIMIT`; `::_End.enclosure` gives the open float end; `::parse_literal` warns
  `PowerLimitWarning` once and demotes a `_com` that became unbounded to `_dac`; `::_bare` opens the coerced end.
  a zero mantissa is `[0]` before anything is built (`::_number_end`); an exponent of any length is read without
  `int()` (`::_exponent`, `::_big_int`).
- pinned by `tests/test_huge_literals.py::test_far_point`, `::test_far_ends`,
  `::test_order_is_decided_exactly_without_building`, `::test_buildable_stays_exact`,
  `::test_warning_is_power_limit_and_quiet_by_default`,
  `::test_decorated_literal_demotes_com_when_the_enclosure_is_unbounded`, `::test_ieee1788_layer`.

Probe 5 (pure path, 2026-12-10, exit 0), every line as the ruling's builder notes ask:

- `[1e1048576]` exact (0.42 s), `[1e1048577]` -> `(MAX, inf)` at once with the warning; the same at -1048576 / -1048577
  -> `(0.0, 5e-324)`. **`MultiInterval(10) ** n` and `text_to_interval('[1e<n>]')` are equal on both sides of the
  limit, for both signs**: one rule for a power of ten wherever it is written, which was the ruling's main reason.
- `[5, 1e2000000]` -> `[5, inf)`; `[1e-2000000, 1]` -> `(0.0, 1]`; `[-1e2000000, 1e2000000]` -> `(-inf, inf)`;
  `[0e999999999999]` -> `[0]`, no warning; `[1e2000000, 1e1999999]` still invalid; `[1e<5000 nines>]` coerces instead
  of hitting python's 4300-digit refusal; `[0x1p100000000000]` coerces at once (the ruling's open point on the hex
  exponent: closed, one rule for both bases); `3?5e2000000` -> `(-inf, inf)`.
- `[1e2000000]_com` -> `(MAX, inf)` `_dac`; `ieee1788.text_to_interval('[1e2000000]')` -> `Interval(MAX, inf)`.

Sound: a far end has `10**abs(k)` with abs(k) > 1048576, so it is beyond every double; the four enclosures in
`_End.enclosure` (`(MAX, inf)`, `(-inf, -MAX)`, `(0, MIN)`, `(-MIN, 0)`) each hold the value whatever the mantissa is.
There is no rounding to get wrong.

Semver, the thing the owner is actually accepting: **this is the one-way door of the five.** The owner's words were
"between outright refusal and coercion with a warning". Refuse-now, coerce-later is a compatible 2.x change;
coerce-now, refuse-later is not (it would wait for 3.0). Accepting D-117 before the tag chooses coercion for all of
2.x. I still think it is the right side: 1788 wants a valid literal past the type's range enclosed, not refused, so
refusal would break `ieee1788.text_to_interval`; it matches the owner-decided rule for powers (Q17); and
`warnings.simplefilter('error', PowerLimitWarning)` gives refusal to whoever wants it. The cost to know about: by
default `text_to_interval('[1e2000000]')` silently returns a set that is not a point.

Amendment (the record, and one README phrase):

- the ruling says the limit is "abs(e) > 1262611". The code's limit, and the literals docstring's, is
  **abs(k) > 1048576** for a decimal end and abs(k) > 2097152 for a hex end, because `exact_power_bits(10, k)` counts
  4 bits per power of ten; and D-118 changed the test from the written exponent e to the real magnitude k. Amend
  D-117 so nobody reads the old number as the contract.
- README "what it does" says "past 2**22 bits, about 1.26M digits". For a power of ten the limit is at 1048576
  digits (probed above); "about 1.26M digits" is the length of a 2**22-bit number, not where `[1eN]` stops being
  exact. A prose fix, no gate needed.
- `literals.Literal` can now hold an instance of the private `_OpenEnd` in `lo` or `hi`. README's stability section
  lists `literals.Literal` among the internals that are not promised, so nothing is frozen; no change needed.

OQ-4 (IV-46 blocks 2.0.0, released through an rc2): carried out. IV-8's deps list IV-45 and IV-46 (`task list`),
`v2.0.0rc2` is published from `8aa5707`, with the CORE-MATH check (`0771426`) and the installed trial (`959532b`).
Accept as done.

Blocks 2.0.0? No. Accepting it is itself the pre-release decision (see the one-way door).

## D-118: far ends judged by their real magnitude; far ends of different kinds ordered by log bounds under a work budget, refused when it runs out; exponents with leading zeros read

**Verdict: ACCEPT WITH AMENDMENT** (to the record only: the code does more than the record says, in the safe
direction).

Built:

- real magnitude: `literals.py::_End.k`, `::_floor_log`, `::_scaled` (k = written exponent + the mantissa's own
  exponent, exactly, by integer comparisons). pinned by `tests/test_huge_literals.py::test_far_is_decided_by_the_real_magnitude`,
  `::test_a_short_exponent_can_still_be_far`, `::test_the_hex_fraction_shifts_a_far_end`.
- one base: ordered exactly by k, then by the mantissas (`::_compare_magnitudes`, first branch);
  `::test_far_ends_of_one_base_are_ordered_by_their_real_magnitude`.
- two kinds: `::_ln_enclosure` (enclosures of the two logs, doubling from 64 bits), metered with
  `elementary._Work.cost` against `literals._ORDER_BUDGET = 1 << 32`, raising `UndefinedOperationError` ("two ends
  too close to order without building them") when it runs out. `::test_the_log_enclosure_holds_the_log`,
  `::test_far_ends_of_two_bases_that_differ_in_the_300th_bit_are_ordered`,
  `::test_a_convergent_of_log2_10_is_ordered_or_refused_never_misordered`,
  `::test_a_near_tie_too_costly_for_the_integers_is_refused_not_ordered`.
- leading zeros in an exponent: `::_exponent`; `::test_an_exponent_with_leading_zeros_is_read`. long hex mantissas
  as before: `::test_a_long_hex_mantissa_is_read_as_before`.

Sound:

- `_ln_enclosure` keeps every bit of a long mantissa inside the enclosure (the cut numerator and denominator are
  widened by one unit before the log), and `ln 2`, `ln 10` are scaled as enclosures. so a pair is ordered only when
  the two enclosures are disjoint: it can refuse, it cannot misorder.
- a refusal changes nothing numeric: the order of two far ends only decides whether the literal is valid (a valid
  one is the same enclosure either way). so the budget cannot produce a wrong set, only an error for a literal
  that may have been valid.
- I checked `::_exact_affordable`'s argument that what is refused is never an exact tie (5-adic valuations: a tie
  with e > 0 needs a hex mantissa of at least 2.32 (e - 4300) bits, inside the allowance; with e < 0 the decimal
  end is not far): it holds. a `p/q` end is at most 4300 digits, so it is never far and its log parts from a far
  end's at 64 bits; only decimal against hex can reach the budget.
- probe 5: a hex end built to agree with `1e3000000` to about 20000 bits is refused in both orders in 0.43 s, with
  that message. `[1e2000000, 0x1p9999999]` valid, `[0x1p9999999, 1e2000000]` "the lower bound exceeds the upper",
  both at once.

Reach and surprise: the refusal needs a decimal end past about 1.8M digits of exponent and a hex end written to
agree with it to more than about 8000 bits. Nobody meets it by accident. The message starts "invalid 1788 interval
literal" for a literal that may be valid; the rest of the sentence says why, and the literals docstring lists the
case. Acceptable.

Amendment (record text):

- the record says the pair is "refused when it runs out". The code first tries harder: when the logs do not part at
  the first try and the pair is a decimal end against a hex end within `_exact_affordable`'s allowance, it orders
  them exactly by integers (`::_compare_exact`), so equal ends written in two bases are a valid point and near ties
  up to that size are ordered (`::test_equal_far_ends_of_two_bases_are_a_point`,
  `::test_near_ties_of_two_bases_past_the_log_budget_are_ordered`). Add that step to the record; it is the part of
  the rule a reader would otherwise not expect.
- D-115 says "one private constant"; `_ORDER_BUDGET` is a second one, for a different question, with its own count
  (never the active meter). Say so in one of the two records, so "one budget" is not read as covering literals.
- for the record, the option not taken: the package already exports `PossiblyUndefinedOperationWarning` (1788's
  signal for input that may be invalid, with the result returned), and `errors.py` says the parsers "do not emit it
  today". Returning the enclosure with that warning is the 1788-shaped answer for this corner. Refusing now and
  returning later is a compatible 2.x change and the reverse is not, so the built choice keeps both open. Keep it.

Blocks 2.0.0? No.

## D-119: the periodic residual runs to a precision bounded by the input's length, never budget-limited; pi's charge is recalibrated

**Verdict: ACCEPT.**

Built:

- `elementary.py::_residual`, called once from `::_periodic_enclose` when ziv reaches `_RESIDUAL_AT` = 256 bits; it
  raises `::_Resolved` with a `_round_outside` row, or returns when r is not tiny. it charges each pi to
  `work.spent` by formula and never tests the budget; its only stop is the Mahler guard
  `limit = 42 * (bits(d) + size) + 2`, which raises `ArithmeticError` (recorded as RISK-3 in `docs/invariants.md`).
- `::_pi_units`, with the 5/2 step past 2**20 bits.
- pinned by `tests/test_precision_limit.py::test_a_zero_or_a_pole_past_the_budget_is_tight`,
  `::test_the_residual_stops_at_its_bound`, `::test_pi_is_charged_what_it_costs`;
  `tests/test_detect_first.py::test_the_residual_against_arb`, `::test_a_pole_past_the_precision_limit_is_answered`,
  `::test_an_ordinary_call_never_looks_at_the_residual`, `::test_a_long_denominator_near_a_zero_costs_what_r_needs`.

Sound:

- the table `_QUARTERS` checked by hand, all 24 entries (what each of sin, cos, tan, cot, sec, csc is at
  k pi/2 + r, with its sign), and the three thresholds: a zero at abs(r) <= 2**-1076 is under half the least
  subnormal; a pole there is past 2**1024; an extremum at r**2 <= 2**-118 is inside half the gap beside 1. a row is
  raised only when the enclosure of r is wholly inside the threshold and, for a zero or a pole, has one sign
  (`least > 0`); the one exception, a zero to nearest, is 0.0 from either side. so a row is always the tight double.
- why "never given up" is the only sound choice here, not just a preference: a give-up needs two adjacent doubles.
  near a pole there is no enclosure at all, and near a zero whose side is unknown the candidates are -MIN and +MIN,
  which are not adjacent. so the one-ulp guarantee D-115 freezes cannot be kept by giving up; the alternatives are
  the whole line or an error, and both are worse than paying for pi at the input's length. this agrees with the
  owner's OQ-5 ("No give up is good"; the budget "if it applies": here it does not).
- probe 6 (pure path, 2026-12-10, exit 0): x a dyadic within 2**-K of pi/2. `tan` `(MAX, inf)`, `cos` `(0.0, 5e-324)`,
  `sin` `(1 - ulp, 1.0)`, `sec` DOWN `MAX`, `cot` UP `5e-324`, all silent, at K = 5000 (0.00 s), 100000 (0.13 s) and
  1000000 (9.8 s for the eight values, pi computed once). with the budget set to 0 the zero and pole answers are
  the same and silent. `cos` at 2**-500 from pi/2 (not tiny): two adjacent positive doubles, silent.
  `MultiInterval(10**300000).sin()` 3.9 s, tight, silent.

Cost, said plainly: this path has no cap. it is quasi-linear in the argument's length since the Chudnovsky pi
(D-114), about 10 s at a million bits here (probe 6; the code's own note has pi alone at 29 s at 2**22 bits), and it keeps growing with the input. A
caller who passes a 100-million-bit Fraction waits minutes. That is the class the owner accepted in D-116; the
docstring of `PrecisionLimitWarning` and the README should not be read as "every call returns within the budget",
and as far as I read them they do not claim it.

Notes, no amendment:

- RISK-3 is correctly recorded: the guard cannot be exercised by a test. If Mahler's exponent were wrong the
  failure is an `ArithmeticError`, never a wrong bound, so the risk is to availability only.
- the residual's charges go into `spent`, so a ziv that continues after a costly residual may give up at its next
  unsettled adjacent enclosure. I could not construct a case: a residual is costly only when r is tiny, and then it
  resolves instead of returning.
- the recalibrated pi charge moves pinned give-up places; the stability text already says those are not kept.

Blocks 2.0.0? No.

## Summary

| id | verdict | one-line reason | blocks 2.0.0? |
|---|---|---|---|
| D-114 | ACCEPT WITH AMENDMENT | all listed treatments are built and pinned; amend the stale line on `compare` (D-116 reversed it), and record the missed site: `log` to a base within 2**-K of 1 still stalls (11.6 s per end at K=32000, about 9x per doubling, no give-up possible) | no for the decision; the missed site is the owner's call (fix leaves every double unchanged, so 2.0.1 is compatible; fixing first means an rc3) |
| D-115 | ACCEPT | the ContextVar meter is isolated per thread and task (probed), charges are deterministic, and 711 forced give-ups in 509964 calls were all the tight double or its outward neighbour | no |
| D-117 | ACCEPT WITH AMENDMENT | coercion is built, agrees with `M(10) ** n` on both sides of the limit and keeps the 1788 layer right; amend the record's limit (1048576 by real magnitude, not 1262611) and README's "1.26M digits"; note it is the one-way door (coerce now cannot become refuse in 2.x) | no |
| D-118 | ACCEPT WITH AMENDMENT | sound (it can refuse, never misorder; a refusal only affects validity); the record omits the exact integer step the code takes before refusing, and `_ORDER_BUDGET` is a second private budget | no |
| D-119 | ACCEPT | not giving up is forced by the one-ulp guarantee (no adjacent pair exists at a pole or an unsigned zero); rows re-derived, probes tight and silent to a million bits | no |

Nothing here makes 2.0.0 wrong: no capped or given-up path returned anything but a valid, outward bound. The open
item is time, not correctness: the `log`-base site above.

Probes (all under `.scratch/decision-review-2026-12-10/`, gitignored, pure backend): `probe1_pi_logbase.py`,
`probe2_logbase.py`, `probe3_giveup_sound.py`, `probe4_threads_async.py`, `probe4b_threads.py`, `probe5_literals.py`,
`probe6_residual.py`, `probe7_rootn_pow.py`. Each run ended with exit 0, except the first run of probe 1, which I
stopped unfinished after 4 minutes in its `log`-base cases up to K=100000 (its output was buffered, so which K it had reached is not known; probe 2 has the timings). Not run: the full suite,
the fuzz, `tools/coremath.py check`. Nothing tracked was changed but this file.
