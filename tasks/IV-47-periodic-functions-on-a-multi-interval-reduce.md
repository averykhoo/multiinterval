---
type: Task
id: IV-47
title: 'Periodic functions on a multi-interval: reduce pieces mod 2pi and merge before evaluating (owner idea, measure first)'
brief: owner 2026-12-08; measure the saving before building; not an IV-46 blocker
pri: LATER
state: open
deps: []
source: session 2026-12-08b
created: 2026-12-08
moved: 2026-12-08b
updated: 2026-12-08b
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
