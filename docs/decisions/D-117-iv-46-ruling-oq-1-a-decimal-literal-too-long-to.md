---
type: Decision
id: D-117
title: 'IV-46 ruling: OQ-1 a decimal literal too long to build is coerced to its float enclosure with PowerLimitWarning; OQ-4 IV-46 blocks 2.0.0, via an rc2'
actor: owner asked
ruled_by: claude-fable-5-2
decision_status: ACCEPTED
refs: [IV-46, IV-8, D-116]
decided: 2026-12-08
session: 2026-12-08b
body_sha: sha256:003df2b22efce14dab2fabc55585417220514acd63bb36562c949b2c0c700f99
accepted_by: claude-code/claude-opus-5-5
covered_by: D-120
---

Owner, 2026-12-08 (D-116, verbatim): OQ-1 "Hmmm I'm not sure, between outright refusal and coercion with a warning"; OQ-4 "Let's ask fable I'm not sure what the tradeoff is, but tbh I'm in no rush for 2.0 since I still have no users"

## Ruling

Ruled by claude-fable-5-2 (reader agent), 2026-12-08; full text below, copied from the ruling file (probes were .scratch/2026-12-08b/fable-probe*.py, each exit 0).

# Fable ruling on IV-46 OQ-1 and OQ-4 (D-116), 2026-12-08, claude-code/claude-fable-5-2, read-only

## OQ-1: coerce, option (b), with PowerLimitWarning. Confidence about 65%.

Rule: a decimal literal whose power of ten 10^|e| is past `elementary.EXACT_RESULT_LIMIT` bits (|e| > 1262611) is
not built; that end becomes its tightest float enclosure, exactly what `M(10) ** e` gives today, with the same
`PowerLimitWarning` (quiet by default). Not PrecisionLimitWarning, not a new class.

Measured today (probes `.scratch/2026-12-08b/fable-probe*.py`, all exit 0, 2026-12-08):
- `M(10)**10**8` -> `(MAX, inf)` + PowerLimitWarning, instant; `M(10)**-10**8` -> `(0.0, 5e-324)`; `M(10)**1262611`
  already coerces (so the limit sits at or just under that exponent).
- `text_to_interval('[1e1262611]')` 0.60 s, `[1e1300000]` 0.74 s, `[1e3000000]` 3.5 s, `[1e-3000000]` 4.1 s, all exact.
- `ieee1788.text_to_interval('[1e1300000]')` -> `Interval(MAX, inf)` in 0.9 s: the right 1788 answer, today.
- `[0e3000000]` -> `[0]` but takes 1.6 s (builds the power for nothing).
- refusal precedent exists: a mantissa, exponent or p/q with more than 4300 digits already raises
  UndefinedOperationError (python's int-string limit, caught by parse_literal's `except ValueError`); the literals
  docstring does not list it.
- `M.parse('[1e100000000]')` is `[inf]`: fmt reads decimals as floats, a different contract, no guidance here.

Why (b):
1. `1eN` is a power of ten. The package already has one owner-decided rule for a power too long to build (Q17/D28):
   float enclosure, quiet warning. (b) makes `[1eN]` and `M(10)**N` agree at every N, one limit, one warning; the
   README's "exact ... but for a power too long to build" sentence then covers literals with no new exception.
2. 1788 decides the kind of answer, not the limit: a valid literal out of the type's range is enclosed (overflow to
   a bound), never UndefinedOperation. (a) at EXACT_RESULT_LIMIT would turn `ieee1788.text_to_interval('[1e1300000]')`
   from a correct sub-second `[MAX, inf]` into an error: a regression in the conformance layer. (b) keeps that answer
   and makes it instant.
3. (b) contains (a): `warnings.simplefilter('error', PowerLimitWarning)` is refusal, by the documented mechanism.
4. The enclosure needs no rounding work: with the mantissa capped at 4300 digits, past the limit the value is always
   beyond the doubles, so the end is one of (MAX, inf), (-inf, -MAX), (0, MIN), (-MIN, 0). Little room for an
   unsound bound.
5. PrecisionLimitWarning would be false: no budget ran out and the result IS the tightest enclosure; its frozen
   one-ulp guarantee should stay about rounding.

Details for the builder:
- test `exact_power_bits(10, |e|) > EXACT_RESULT_LIMIT`, both signs of e; classify the exponent's digit string
  without `int()` so `1e<5000 digits>` coerces too instead of hitting the 4300-digit refusal.
- zero mantissa first: `[0e100000000]` is exactly `[0]`, no warning, no build.
- buildable exponents stay exact and unchanged (worst case 0.6 s).
- validity stays exact without building: order two lazy decimals by sign, then digits+exponent, then digits;
  `[1e2000000, 1e1999999]` is still invalid.
- ends: a coerced end is open (`[5, 1e2000000]` -> `[5, inf)`; `[1e-2000000, 1]` -> `(0, 1]`); uncertain form same.
- `_com` on a result that became unbounded demotes to `dac`, as `ieee1788.text_to_decorated_interval('[1e400]_com')`
  already does.
- docs: literals docstring ("every value is exact, but ..."), PowerLimitWarning's emitter list, README lines 96-100
  and 176-180, CHANGELOG.
- open, lower confidence: the hex exponent. `[0x1p100000000]` builds a 12 MB int at once, but p near 1e11 asks for
  gigabytes (not probed: shared laptop). One rule for both bases (2^|p| past the limit coerces) is the consistent
  choice.

If the owner prefers refusal anyway: put the limit well above EXACT_RESULT_LIMIT (so nothing that works in under a
second starts raising) and still let the ieee1788 layer return the hull. Refuse -> coerce later is a compatible 2.x
change; coerce -> refuse is not, so (a) is the choice that keeps the door open.

Changes my mind: the owner valuing "a literal is exact or an error" over agreement with pow; the diff passing about
80 lines; a use of `text_to_interval` that needs point-ness guaranteed.

## OQ-4: yes, IV-46 blocks 2.0.0 (add it to IV-8's deps), released through an rc2. Confidence about 85%.

- 2.0.0 freezes PrecisionLimitWarning's name and guarantee, and the text around it says "a power" (README stability
  lines 396-400; errors.py "pow, pown and the powers of exact operands emit it"). IV-46 makes the named functions,
  atan2, the inverse trig and compare emit it: after the tag that is a loud-by-default warning (an exception under
  `-W error`) appearing in a minor release, and the frozen doc text rewritten.
- OQ-1 either way and OQ-2 change documented results (`[1e1300000]` exact today; an end's closedness). After 2.0.0
  those are breaking and would wait for 3.0.
- IV-45, the same defect at one site, is already a dep of IV-8; `cos(2**-400000)` not returning is the same class.
  Owner 2026-09-26: release "when everything is fully done"; D-116: no rush, no users. Waiting costs nothing.
- the tree is already mid-IV-46 (elementary.py, functions.py modified, two new test files untracked).
- the real risk is the plan's size in the scalar evaluator (about 18 sites, new pi, roots, brackets). That argues for
  an rc2 with the full CORE-MATH check (IV-8 already requires it when the evaluator changes), fuzz x10 and the D-93
  installed trial, not for shipping 2.0.0 without it.

If a split is ever wanted. Must precede the tag: the meter and give-ups with the new emitters, the widened
PrecisionLimitWarning / stability text, OQ-1, OQ-2's flag rule, the detect-first rows. May follow in 2.x: the pure
speedups (plan 3.1-3.7: Chudnovsky pi, floor_over_pi, _sin_cos, _ln_bracket, _iroot, asin, _log_rational): same
doubles and flags, nothing frozen, and the stability text already lets 2.x be tighter. The sites that rely on a
speedup alone (plan rows 7, 8, 11) would then ship slow but bounded by input length.

Changes my mind: a real user waiting on 2.0.0, or the speedups failing verification (then ship the must-precede set).

## Amendments

- **2026-12-10b (claude-code/claude-opus-5-5):** 2026-12-10b, per the fable review (references/decision-review-2026-12-10.md, D-117), accepted by the owner (D-120): the limit is not abs(e) > 1262611. The code's limit is abs(k) > 1048576 for a decimal end and abs(k) > 2097152 for a hex end, k the real magnitude (D-118), because exact_power_bits(10, k) counts 4 bits per power of ten. The README phrase "about 1.26M digits" is corrected to match.
