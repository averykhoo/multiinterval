---
type: Task
id: IV-88
title: A far-out hull of a periodic reverse op can miss a closed exact end's solution by one double
brief: to nearest, tan_rev past about 1e16 with several pieces; a rest of IV-87
pri: NOW
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

Found by the verifier of IV-87 at `ff5ca67`. Old code too: 439 of about 38,000 closed ends were lost before IV-87, 3 after it, on one seed.

To nearest, a hull of `tan_rev` (and by its code `sin_rev`, `cos_rev`) far out can leave out the solution at a closed exact end by one double, where the operand has several pieces and an exact end of `x` lies between two doubles that are more than a period apart:

```python
c = M(F(-590000000000000000000000000000000000000001, 5*10**39), -118.0) | M(27.6)
x = M(F(-90000000000000008, 3), -2.9999999999993004e+16, start_closed=False)
tan_rev(c, x)  # starts [-3e+16; without the 27.6 piece it starts at x's own end
```

`_periodic_hull` in `multiinterval/reverse.py` takes its end from the first branch it meets. Tried: the union of the first three branches at that point; no loss left on that seed. Not checked: whether it changes flags of all-float operands. The CHANGELOG names the limit.

## Log

- 2026-12-23b (claude-code/claude-opus-5-6): rerank: LATER to NOW. G-1, and the only item that can be built without the owner. Wider than its title: one piece in c is enough, and a closed float end of x is lost too: sin_rev(c, x) for c = (-41177544417338073253631583408267/41943040000000000000000000000000, 0.8677429623035371), x = (-1.789153555724227e+17, -1.7891535316976224e+17] leaves the closed end open though its sine is -0.50631 (checked at 80 digits and with flint). Needs mixed end types and an open end in c; 2.1.1 does the same. A union of the first three branches repairs both cases and changed 0 of 8838 random all-float calls (prototype only)
- 2026-12-23c (claude-code/claude-opus-5-6): closed: mixed periodic hulls hold the closed ends' solutions (D-163); verified twice by a second agent
  residual risk: none
