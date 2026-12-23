---
type: Task
id: IV-84
title: +, - and expand of mixed operands can leave out the value at a closed end by one double
brief: the fault of IV-83 in + and -; two tried fixes
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

`+`, `-` and `expand` of a `MultiInterval` with floats and exact numbers mixed have the fault of IV-83: only the two
monotone corners of a box are rounded (`applicator.evaluate_box`), so a closed exact corner a hair inside a float one,
or a float one inside an exact one, can be left out by one double.

* `[2, 8.3] + [1.2, 6/5]` is `[3.2, 9.5]`, without `2 + 6/5 = 16/5`.
* `[7, 7.8] - [1.4, 7/5]` starts at `28/5`, without `7 - 1.4`.
* `[1/10, 0.1].expand(1/5)` is `[-1/10, 0.3]`, without `3/10` (reported; neither patch below fixes it).

rates: 58 of 94,046 calls on random ends of 1 or 2 decimals, 7307 of 91,442 with an operand `[v, float(v)]` or mirrored,
2026 of 67,380 near ties. `*` and `/` lose none.

tried: counting the closed corners as well, 4 lines in `evaluate_box`: no loss left, 54,000 all-float, all-exact and
outward calls identical, 1784 tests pass; mixed calls take about 50% longer (39 to 60 us). all corners, in `ops.add` and
`ops.sub`: 20 to 30% longer, but an open float corner then moves an exact open end (a pinned test goes red). a third way
is `ops.outer_ends`, as `fma` has it: `a + b` is `fma(a, 1, b)`.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: merged 2a91581 and 76572fb with the verifier's notes (a pin, CHANGELOG wording); D-156
  residual risk: none
