---
type: Task
id: IV-88
title: A far-out hull of a periodic reverse op can miss a closed exact end's solution by one double
brief: to nearest, tan_rev past about 1e16 with several pieces; a rest of IV-87
pri: LATER
state: open
deps: []
source: session 2026-12-22a
created: 2026-12-23
moved: 2026-12-22a
updated: 2026-12-22a
---

Found by the verifier of IV-87 at `ff5ca67`. Old code too: 439 of about 38,000 closed ends were lost before IV-87, 3 after it, on one seed.

To nearest, a hull of `tan_rev` (and by its code `sin_rev`, `cos_rev`) far out can leave out the solution at a closed exact end by one double, where the operand has several pieces and an exact end of `x` lies between two doubles that are more than a period apart:

```python
c = M(F(-590000000000000000000000000000000000000001, 5*10**39), -118.0) | M(27.6)
x = M(F(-90000000000000008, 3), -2.9999999999993004e+16, start_closed=False)
tan_rev(c, x)  # starts [-3e+16; without the 27.6 piece it starts at x's own end
```

`_periodic_hull` in `multiinterval/reverse.py` takes its end from the first branch it meets. Tried: the union of the first three branches at that point; no loss left on that seed. Not checked: whether it changes flags of all-float operands. The CHANGELOG names the limit.
