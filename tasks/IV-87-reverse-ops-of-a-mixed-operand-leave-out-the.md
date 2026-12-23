---
type: Task
id: IV-87
title: Reverse ops of a mixed operand leave out the solution at a closed exact end by one double
brief: to nearest, sqr_rev, cosh_rev, pown_rev, sin_rev, cos_rev, tan_rev; the mirror of IV-85
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-23
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

Found while building IV-85 at `5f70f7c`; confirmed by a second agent. Old code (also in 2.1.1).

To nearest, with one float and one exact end, the reverse ops leave out the solution at a closed exact end by one double:

```python
sqr_rev(M(Fraction(4, 5), 0.8))  # {[-0.8944271909999159], [0.8944271909999159]}: without the root of 4/5
```

Hit: every op through `branch_preimage` in `multiinterval/reverse.py` with an irrational inverse: `sqr_rev`, `cosh_rev`, `pown_rev` (2, 3, -2, -3), `sin_rev`, `cos_rev`, `tan_rev`; 15 to 95% of mixed calls. Not hit: `abs_rev`, `pown_rev` -1, `mul_rev` with one mixed operand and a point. By design: `pow_rev1`, `pow_rev2` (D-62).

The docstring of `reverse.py` promises "an exact operand never loses a true point". D-152 covers only solutions beside an end of x and false gaps.

A tried fix, the mirror of `functions._Function.reaching`: `.scratch/2026-12-22a/reverse-mixed-ends.patch` (10 lines; every loss on the default x gone; unmixed and outward identical; near ends 14 to 35% slower). It has no tests yet. With another x, 132 of 3,398 calls still differ from the lone point's result (771 before): read as D-26 and D-152 item 3, not each checked.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: merged ff5ca67; the verifier's notes in 616a6d6 (linear walk, the test's oracle); D-157; the rest is IV-88
  residual risk: none
