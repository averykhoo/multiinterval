---
type: Task
id: IV-47
title: 'Periodic functions on a multi-interval: reduce pieces mod 2pi and merge before evaluating (owner idea, measure first)'
brief: owner 2026-12-08; measure the saving before building; not an IV-46 blocker
pri: LATER
state: closed
deps: []
source: session 2026-12-08b
created: 2026-12-08
moved: 2026-12-10b
updated: 2026-12-10b
closed: 2026-12-10b
status: deprecated
---

Periodic functions on a multi-interval: reduce every piece mod 2pi, merge, then evaluate (owner idea, measure first)

Owner, 2026-12-08, verbatim (clarifying D-116 OQ-5):

> By the modulo 2pi thing I meant for multi intervals with several intervals, it probably makes sense to get the whole thing modulo 2pi and squashed into that range and merged, then take the trig function, since that lets us potentially skip endpoints. But maybe that is slower if since it's possible for every interval to just map to another interval and no merges so it's all wasted compute

Coordinator's note (2026-12-08): the reduction of each end mod 2pi (`floor_over_pi`, pi to about the end's length) is
the same work either way; what merging saves is the evaluation and rounding of ends that land inside another piece's
reduced image, plus the final normalize. Measure on many-piece inputs (dense pieces near the same phase, and pieces
that never overlap) before building; a cheap pre-check (the reduced pieces' union already covers a period) may be the
useful part.

## Traps

- none yet

## Read first

- multiinterval/functions.py periodic, lower_end; elementary.floor_over_pi

## Log

- 2026-12-08b (claude-code/claude-opus-5-5): Owner, 2026-12-08, verbatim: "Maybe do the modulo 2pi starting with the longest intervals, or the simplest intervals? Because if an endpoint is known to end up within some other interval we can just skip it, but tbh I'm not sure how to efficiently simplify the modulo, that's not something we planned for when implementing the modulo function. Maybe just file this as an idea". Coordinator note: order the reduction by piece (longest first, or cheapest ends first: shortest exact/float ends), and skip reducing an end once a cheap enclosure of its reduced position (a low-precision floor_over_pi) already lies inside a reduced piece; the open question is how cheaply that enclosure can be had (floor_over_pi has no low-precision entry point today).
- 2026-12-08b (claude-code/claude-opus-5-5): Owner, 2026-12-08, verbatim: "Hmm maybe we should have a modulo single scalar special case function that approximates every contained interval in the modulo output, representing the output interval endpoints using intervals, then recalculates the output interval by mapping each endpoint back to the original and just doing the minimal high precision math needed? Is that feasible? There seems to be a lot of bookkeeping needed but it might save some hard math with a lot of approximations". Coordinator answer: feasible, and it is the right shape (coarse enclosures of every reduced end, decide coverage/merges on them, refine only the ends whose fate is ambiguous), but the coarse step is not cheap for a huge end: the reduced position x - k pi is only known to about 2^-(p - len(k)) with pi at p bits, so even a coarse position needs pi to about len(x) bits, the same cost as today. The saving is then the per-end evaluation and refinement past that, which is small (today: len(x) + 64 bits, doubling only near a boundary). Worth it only for many-piece inputs with moderate ends; measure first.
- 2026-12-08b (claude-code/claude-opus-5-5): Owner, 2026-12-08, verbatim: "We could round the input interval endpoints down to a few decimal places, maybe even 2dp, both ways, then take that as the upper and lower bound for that endpoint". Coordinator answer: that is the cheap coarse step, and it works for ends of moderate size with long representations (a Fraction with a huge denominator near 0.37: round outward to a few bits, reduce the short bracket, decide coverage). It does not help for an end of huge magnitude (10**100000): rounding to absolute places leaves it just as long, and its position mod 2pi depends on every digit of x and pi; rounding to a few significant digits makes the bracket wider than 2pi. Split the cost model by magnitude vs length when this is measured.
- 2026-12-08b (claude-code/claude-opus-5-5): Owner, 2026-12-08, verbatim: "Oh so it's because we're taking modulo an irrational? Hmm is there any efficient way to take a big number mod an irrational?" Coordinator answer: yes, an information bound: x mod 2pi to absolute accuracy eps needs pi to about log2|x| + log2(1/eps) bits, for any method. Payne-Hanek (libm) makes it cheap when x = m * 2^e has a SHORT mantissa m: only the bits of 1/pi in a window at position e matter, so the cost is about len(m) plus having those bits; libms precompute them for e <= 1024. For a huge e the window still has to be computed (no known digit-extraction formula for binary digits of 1/pi; BBP gives hex digits of pi itself), but once cached it serves every end with a short mantissa. Gains here: ends like 3 * 2**5000000 (today: pi to 5e6 bits each time it is not cached); none for 10**100000 (its odd part 5**100000 is 232k bits long).
- 2026-12-08b (claude-code/claude-opus-5-5): Owner, 2026-12-08, verbatim: "Fingers crossed anything with a large number as an endpoint is also large, larger than 2pi, in who h case we can exit early, but I guess that means we need to sort the intervals within each multiinterval and work on adding them to the mod output based on effort (I guess this is closeness to zero) and likelihood to minimize future effort (size). Any ideas how to do that?" Coordinator sketch: (1) the exit is on the OUTPUT, not the circle: sin/cos are done at [-1, 1] once the pieces processed so far hit both a maximum and a minimum, often long before the reduced pieces cover 2pi; (2) order pieces by a cheap key: any piece of width >= 2pi first (answer at once, no reduction), then ascending cost, where cost is the ends' bit lengths (numerator and denominator, read without arithmetic), ties broken by width descending; (3) process in that order, stop when the output is the full range, so the costly ends (huge magnitude) are the ones most often never reduced; (4) a big end is NOT always a wide piece ([10**100000, 10**100000 + 1] is narrow and costly); for those nothing is skipped. The same order serves tan/cot (exit at the whole line once a pole is inside).
- 2026-12-10b (claude-code/claude-sonnet-5-5): Measured 2026-12-10 (script .scratch/backlog-2026-12-10/iv47/measure.py, single process, best of 3): sin/cos/tan on 100-200 narrow pieces cost 13-64 ms in all (0.1-0.3 ms a piece); floor_over_pi, the reduction merging cannot skip, is only 5-9 percent of that, so the other ~92 percent (end evaluation, rounding, normalize) is all merging could save. That saving exists only when many pieces share a phase mod 2pi (dense same-phase: up to ~90 percent in principle); for pieces that never overlap mod 2pi (spread, fractions, huge 1e200 ends) it is 0 and the merge bookkeeping is pure added cost. A merge needs reduced positions compared at pi precision, i.e. a low-precision floor_over_pi entry in elementary.py (CORE-MATH closure) and rounding-correct coverage logic, for a gain of a few ms on a contrived input. Not built: not worth the risk or the evaluator change; the owner's own worry (every piece maps elsewhere, all wasted) is the common case.
- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-47: measured, not built (owner: measure first). Merging pieces mod 2pi saves time only when many pieces share a phase; floor_over_pi is 5-9 percent of the cost; pieces that never overlap mod 2pi (the common case, as the owner feared) gain nothing and pay the bookkeeping; a merge needs a new low-precision entry in the scalar evaluator. Script .scratch/backlog-2026-12-10/iv47/measure.py; numbers in the task log. Reopen if a real workload has many same-phase pieces.
  residual risk: none
- 2026-12-10b (claude-code/claude-opus-5-5): reopened: 2026-12-10b: owner, verbatim: "Okay let's just build it and then measure it, lmk when done and I'll try to turn off fast mode somehow, might need to kill and restart the session". Reopened for the sorted early exit (owner's 2026-12-08 idea): process pieces cheapest first, stop once sin/cos output is [-1, 1] (tan/cot: once a pole is inside). The merge-mod-2pi variant stays not built (measured).
- 2026-12-10b (claude-code/claude-opus-5-5): 2026-12-10b: owner, verbatim: "Why wider than 7? Shouldn't it be 2pi? Maybe plus an ulp or two, but 7 is a bit big right? And in cases where we don't manage to exit early we may still be able to skip precision limit warningsnwhich is great"
- 2026-12-10b (claude-code/claude-opus-5-5): 2026-12-11: owner, verbatim: "Hmm just fold it in, the code is ready and we might as well do it since I can't think of anything else that's periodic that we support aside from trig and mod things. Maybe divmod so do that too" (in answer to: generalise the early exit to one helper used by sin/cos/tan/cot and % / divmod, apply the warning filter to every piece-by-piece op, measure %).
- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-47: done: 47f27c8 (sorted early exit for sin/cos/tan/cot and scalar mod/divmod; covered precision warnings dropped); verified independently in three rounds
  residual risk: RISK-8
