---
type: Decision
id: D-108
title: 'IV-45 give-up rule: a deterministic metered work budget of 2**35 units; NEAREST returns the even neighbour'
actor: claude-code/claude-opus-5-5
ruled_by: claude-fable-5-2
decision_status: ACCEPTED
refs: [IV-45, IV-46, D-105, D-106, D-107]
decided: 2026-12-08
session: 2026-12-08a
body_sha: sha256:89113b9c7c115445bf94e1fcd7beda2538baa08b7d41ef7448f3a0f1eb3e85b8
accepted_by: claude-code/claude-opus-5-5
covered_by: D-113
---

Owner, 2026-12-08 (D-107, verbatim): "ask fable for opinions too, if we go with a work budget lets give it a bigger one budget"

## Ruling

Ruled by claude-fable-5-2 (reader agent), 2026-12-08. Full text below, copied from the ruling file; probe scripts were in .scratch/2026-12-08a/fable/.

# Fable ruling on IV-45's give-up rule (D-107), 2026-12-08

Advisory, for the owner and the coordinator. Nothing tracked was changed. Probes: `.scratch/2026-12-08a/fable/`
(`probe.py`, `mb.py`, `sim.py`; outputs `probe1..4.out`, `mb.out`, `sim.out`). Pure path, Python 3.13.15, this laptop,
2026-12-08, other sessions possibly running.

## Ruling

**(b), a deterministic metered work budget, checked before each doubling. Budget 2**35 units, about 8.6 s nominal.**
Not (a): at one precision the cost differs by about 90x between inputs (p=32768: `(3+2^-2.2M)**32` 10.5 s,
`(1+2^-30000)**3000` 0.12 s), so any fixed cap is either too slow for the first or needlessly loose for the second
(F1). Not (c): a clock makes the double depend on the machine and its load; hypothesis would report flaky tests and
no test could pin a result. D-106's reasoning stands; only its constant-precision form is replaced.

## The work estimate

Per ziv iteration at working precision q (the `q` of `rounded_pow`'s `enclose`):

    M(q) = q * isqrt(q)                                  # one fixed-point multiply, integer only
    w    = (k_log + k_exp + 12) * M(q) + q*q // 4        # series terms actually summed, 12 squarings, ln 2

`k_log`, `k_exp` are the term counts `_log_rational` and `_exp_fix` already hold in their loops (`k`, `n`); hand them
out through an optional meter argument. Rule: after an unsettled iteration, with W the sum of w so far, give up if
`W + w_next > BUDGET`, where `w_next` is the same formula at 2q with both term counts doubled. So an iteration that
would break the budget is never started.

Traps:
- charge ln 2 by the formula on every iteration, never "when it was computed": `_ln2` is `lru_cache`d, so real work
  depends on what the process ran before, and a meter of real work would not be deterministic.
- integers only (no float pow), so the answer is the same on every platform and Python version.
- operand length is left out on purpose: its cost is per iteration and does not grow with p (5 ms per iteration at
  2.2M bits), and there are at most 17 iterations.

Calibration: one unit is about 0.25 ns here (`_mul` = 105 ps * q^1.585 from 2048 to 262144 bits; `_ln2` = 0.065 ns
* q^2). The estimate was within 2x of the measured time on every case probed.

## The budget: 2**35 units

| case (DOWN) | before IV-45 | cap 8192 (built) | budget 2**35 | budget 2**36 |
|---|---|---|---|---|
| `(3+2^-2.2M)**32` | stalls | loose, 0.27 s | loose, 1.2 s | loose, 11.7 s |
| `(7+2^-20000)**18` (dense series, needs p=32768) | tight, 10.2 s | loose | loose, 1.1 s | tight, 10.2 s |
| `(1+2^-10000)**10000` | tight | loose | tight, 0.10 s | same |
| `(1+2^-30000)**3000` | tight | loose | tight, 0.12 s | same |
| `(1+2^-100000)**1000` | tight | loose | tight, 1.7 s | same |
| `(8+2^-30000)**(1/3)` | tight | loose | tight, 0.01 s | same |
| `(1+2^-300000)**600` | tight, 40 s | loose | loose, 8.6 s | loose, 8.6 s |

(times here include the first 64..4096 pass and an uncached ln 2.) Because p doubles, cost moves in steps of 6-10x,
so budgets are really a choice of step: 2**33 (2 s nominal) already restores every F1 case under 2 s; 2**35 adds one
more step for the sparse class and stays just under the dense class's 10 s step; 2**36 (17 s nominal) buys that step,
worst observed about 12 s. I recommend 2**35: bigger than 1 s as the owner asked, worst observed 8.6 s, and every
case the verifier found cheap is tight again. 2**36 is the defensible alternative if the owner wants "bigger" still.

## NEAREST (F2)

At give-up under NEAREST the enclosure straddles a midpoint, and it is narrower than 2^-16000 relative. Either
neighbour is therefore within half an ulp plus that width: faithful, and practically as near as the correct one.
- return the neighbour with the even mantissa (what the midpoint itself rounds to), not `round(hi)` as built: it is
  symmetric and does not depend on which side the enclosure happened to lean;
- warn with its own text: the nearest double could not be decided; the result is one of the two nearest, off by half
  an ulp plus less than 2^-16000 of it. The built text ("the bound given is the neighbouring double") is wrong here;
- document in `PowerLimitWarning`: directed results stay valid bounds, at most 1 ulp loose; a nearest result stays
  within 1 ulp of the value and may not be the nearest. Add the verifier's `3.0 ** (34 - 2^-2M)` case as a test.

## IV-46 (named functions)

Yes, the same rule and the same budget constant: put the budget and the give-up in `_ziv`, so `rounded` gets it too.
The named kernels are many, so there the meter is better a thread-local or contextvar accumulator than an argument
(never a plain module global: threads would add into each other's meter). But the budget is only the backstop for
IV-46. The survey's stalls are all tiny arguments, where the tight answer is known without computing anything
(exp(x) just above 1, cos(x) just below 1, sin(x) just inside x): extend `_beyond` first.

## Also seen (not part of the ruling)

- ln 2 dominates the sparse class: `_log_rational` and `_exp_fix` compute `_ln2(q)` even when its multiplier is 0.
  Skipping it then (and charging it only then: that depends on the inputs, so it stays deterministic) would make
  `(1+2^-300000)**600` tight inside the budget. 40 s of its 40 s is ln 2.
- backends: gmpy2 gives the tight double where the pure path gives up (dyadic operands up to 2^20 bits). That holds
  under any give-up rule. The comparison oracle should be: equal, or the pure path warned and its double is the
  outward neighbour (or, for NEAREST, a neighbour) of gmpy2's. `backend.py`'s "both give the same doubles" needs
  the same exception (verifier's finding).
- the verifier's `(2-2^-2M)**600` at 18-20 s is spent before any ziv (my reading: `_ln_bracket`'s Fraction
  arithmetic on 4M-bit operands; not measured). No give-up rule in the loop bounds it.
- the second `_ziv` restarts at p=64; it should resume past `_ZIV_EXACT_CAP` and keep metering.

## Confidence, and what would change it

- work budget over fixed cap or clock: high.
- the formula: medium-high. Probed on 9 inputs, one machine, pure path only; within 2x everywhere.
- 2**35 against 2**36: medium; it is a taste call on whether 12 s for one more tight class is worth it.

I would change my mind if: (1) the fuzz profile or a user workload turns out to hit give-up cases often enough that
8 s each hurts, then 2**33; (2) the ln 2 skip and a relative-error treatment of `x = d + tiny` (the sign of
`y*ln(x/d)` decides the side cheaply) land, which make nearly all structured cases tight and the budget a rare
backstop, then a smaller budget costs nothing; (3) the estimate is found off by more than about 4x on some input
class, then meter inside `_mul` instead.

## Open calls

- the budget step: 2**35 (recommended) or 2**36. Cost of 2**36: worst case about 12 s instead of 8.6 s; gain: dense
  cases within 2^-16384..2^-32768 of a breakpoint come back tight.
- the warning's name once named functions emit it (IV-46): keep `PowerLimitWarning` for all, or a general parent
  class with `PowerLimitWarning` under it. Cheaper to settle before 2.0.0 freezes the name.

## Coordinator's choice of the open calls

Budget 2**35 (Fable's recommendation; already far bigger than the ~1 s the owner called too small; 2**36 is the alternative, flagged to the owner). The warning keeps the name PowerLimitWarning for pow; its name for the named functions is decided with IV-46.
