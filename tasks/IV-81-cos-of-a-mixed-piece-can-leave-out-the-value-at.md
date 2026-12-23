---
type: Task
id: IV-81
title: cos of a mixed piece can leave out the value at one of its ends by one double
brief: "tried fix works, but retires D-116's compare corner: the owner's word first"
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

To nearest, for a piece with one float and one exact end that are not exactly `[-x, x]`, `cos` (and rarely `sin`) takes its
lower end from one of the two ends only, chosen by an exact comparison, and rounds it by that end's rule. so the value at
the other end can fall outside by one double (found by IV-79's verifier, 2026-12-22; older than IV-79):

* `M(-0.3, Fraction(3, 10)).cos()` is `(0.955336489125606, 1]`, but `M(-0.3).cos()` is `[0.955336489125606]`.
* `M(-1.0, 1 - Fraction(1, 10**30)).cos()` is `[0.5403023058681398, 1]`, but the exact end's own cos starts at
  `0.5403023058681397`.
* `M(0, 2*math.pi, start_closed=False).cos()` is `[-1, 1)`, but `M(2*math.pi).cos()` is `[1.0]`.

145 of 4153 natural mixed pieces for cos, 0 for sin; 47 and 5 of 2249 adversarial ones. all-exact, all-float and outward
results do not have it (an all-float open start at 0 has the third form, which D-134 item 1 keeps). no written promise is
broken: inclusion is promised for the outward class only (D-26, README). it goes against what D-150 was checked to.

tried fix, in `functions.py` `lower_end`: where the two ends round by different rules, take the outer of the two results;
if equal, the closed one, then the exact one. the losses fell to 0, all other results were identical on 94,212 calls, and
it is faster (185 to 133 us). **but** it makes D-116's metered compare corner (the owner's "closed and warn") unreachable
for sin and cos: six tests that pin it fail. so it waits for the owner's word.

also flagged by the same check and not looked into: `hypot`, `atan2`, `2 ** x`, `%` of mixed operands. it has to be found
out whether those are by design (D-150) or the same fault.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): followed up: hypot, fma and % are IV-83; 2 ** x, atan2 and the asin/acos clip are by design (D-62, IV-74, D-32). this item is cos and sin only
- 2026-12-23b (claude-code/claude-opus-5-6): rerank: LATER to NEXT. G-1; waits for the owner: the tried fix means D-116's 'closed and warn' case no longer arises for sin and cos. Of the three examples only the second loses a true value
- 2026-12-23c (claude-code/claude-opus-5-6): closed: sin and cos of a mixed piece hold both end values (7dbbcbc, D-162); verified by a second agent
  residual risk: none
