---
type: Task
id: IV-115
title: 'An unbounded set times a float 0.0 is the exact [0] outward and [0.0] to nearest: a red fuzz draw in fma'
brief: old, in 2.2.0 too; both answers right, only the types differ; can turn any fuzz run red
pri: NOW
state: closed
deps: []
source: session 2026-12-27a
created: 2026-12-27
moved: 2026-12-27b
updated: 2026-12-27b
status: deprecated
closed: 2026-12-27b
---

`master`'s fuzz x10 at `f5f6181` (2.3.0; run 52040615306, 1 failed, 38410 passed) is red in
`tests/test_outward.py::test_nearest_lies_in_the_closure_of_outward[fma]`:

    x, y, z = (-inf, -2.0), 0.0, Fraction(1, 3)
    MultiInterval:         x.fma(y, z) = [0.3333333333333333]
    OutwardMultiInterval:  x.fma(y, z) = [1/3]

Both hold a right answer: the value is 1/3, and 0.3333333333333333 is its nearest double. The two classes type the end
differently, so the nearest point is not in the closure of the outward one. The same in 2.2.0 and at `d09eff1`; the same
with `x * y + z`. It comes from the outward product: `(-inf, -2.0) * 0.0` is the exact `[0]` outward and `[0.0]` to
nearest, while with finite ends (`(-3.0, -2.0) * 0.0`) it is `[0.0]` in both. Decide which type the product with a float
zero has when the other operand is unbounded, then make the two classes agree, or let the test allow it. The fuzz can draw
it again on any branch until then.

## Traps

`@reproduce_failure('6.179.0', b'AXicc2RgdGQAQ0YGBgZHNg0GKHBkdWR2BMoBADFUAsQ=')` on that test, parameter `fma`. D-156 "Known
and left" names a close relative: `[0].fma([-inf] | [0.0], 0)`.

## Read first

D-153 item 3, D-156, D-134 item 2; multiinterval/ops.py `fma`, `mul`

## Log

- 2026-12-27b (claude-code/claude-opus-5-6): closed: Fixed in ab0c005 (D-177): a 0 taken as a limit beside a finite float is a float outward too. On ab0c005 the branch's ci 52050338757, macos 52050338789 and fuzz 52050338811 (x10) are all green. atan2 left as is on purpose (D-177 item 3). Not on master: waits for the owner's go.
  residual risk: none
