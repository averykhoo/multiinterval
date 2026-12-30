# IV-124: what was kept from the cloud archive branch (2026-12-30)

FROZEN 2026-12-30 (session 2026-12-30a): the branch `archive/cloud-2026-12-26` became the tag `archive-cloud-2026-12-26`
(`2028f1a`): read a file with `git show archive-cloud-2026-12-26:scratch/<path>`. Older records that name the branch mean
the tag. Of the 11323 lines its 48 draft commits add, 11113 were on `master` at some time after 2.1.1; most others are
reworded changelog lines and a first attempt at IV-72. About 50 agent reports there are in no tracked file; about ten were
read. Nothing below was re-run.

## Two limits recorded nowhere else
- The far hull of a periodic reverse op, after IV-94 (`2026-12-26a/IV-94-verify.md`): "not sped up: x = (MAX, inf) open,
  521 ms new, 518 ms old (no hint: next double is inf)".
- Nested derivatives, IV-95 (`2026-12-23c/iv95-verify.md`, round 2): "forked worker / asyncio task started inside f keeps
  the context for good: later plain derivative there is decorated".

## IV-92: why the cheap fix fails (`2026-12-23c/fable2.md` section 4, whole; 2026-12-23, before D-172's warning)

### 4. D-154 item 3, an underflowed zero times an overflowed factor: REAL. RAN (f2/r4.py; current | v2.1.1):
- derivative(lambda x: (1000 + x*1e-200*1e-200).exp(), M(1.0)):  [0.0], no warning | {} + IndeterminateResultWarning. true ~2e34.
  decorated: [0.0] dac | {} trv.  OutwardMultiInterval: (0, inf) in both (right).
- the same silent zero WITHOUT any overflow, in BOTH versions: derivative(lambda x: x*1e-200*1e-200*1e300, M(1.0)) = [0.0]
  (true 1e-100); (700 + x*1e-200*1e-200).exp() = [0.0] (true ~1e-96). The nearest class underflows silently, as floats do.
- what item 3 bought (pinned by test_a_zero_derivative_stays_zero_where_the_factor_overflows): gradient(lambda x, y: x.exp() + y,
  [1000, 2])[1] = [1]; in 2.1.1 a term constant in y took the y partial to {}. (1000 + x*0).exp(): [0.0] | {} + warning.
- TRIED the cheap fix "only an exact (int/Fraction) zero stays zero" in the prototype: it fails. (1000 + x*0).exp() at 1.0 goes
  back to {} and the pinned test fails ((x * 1e-320).rootn(-1) + y): a zero that is zero by structure becomes the float 0.0 as
  soon as a float value multiplies it (product rule: 1.0 * [0] = [0.0]). The type cannot tell a true zero from an underflow.
VERDICT 4: real; AGREE WITH CHANGES, 70%: do not hold 2.2.0 for a code fix. The right answer for the case is 2.1.1's:
{} with IndeterminateResultWarning (the factor is not known and the zero is not known). But getting it needs the derivative to
remember "zero because this term does not contain the variable" apart from "zero by arithmetic", through every chain rule and
the one-pass tangents: a design change in code that was just checked against 600,000 oracle points, for a case that needs an
underflow below 5e-324 and an overflow in one expression, in the class that promises no enclosure. The case with the real
traffic (a term constant in one variable) is the one item 3 fixed. Do now: one CHANGELOG/README line ("to nearest, a derivative
that underflowed to 0 counts as 0, even against an overflowed factor; use OutwardMultiInterval"), and a low-priority board item.
Risk of fixing now: moderate (touches every rule); risk of leaving: low, but it is a 2.1.1 warning that became a silent 0.
