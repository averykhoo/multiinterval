---
type: Question
id: ASK-23
title: Build the full newton cleanup into 2.4.0?
pri: NEXT
state: closed
deps: []
source: session 2026-12-27d
created: 2026-12-28
moved: 2026-12-27d
updated: 2026-12-27d
last_asked: 2026-12-27d
status: deprecated
closed: 2026-12-27d
answered: {on: 2026-12-28, session: 2026-12-27d, decision: D-181}
---

The design after D-180, from a Fable opinion, a survey of other libraries and a prototype. `newton` stays interval
Newton with bisection and returns a tuple subclass of `Root`s with `.proved`, `.unproved`, `.enclosure` (the united set)
and `.stopped_early`; `solve` gets the same without `.enclosure` and does not unite boxes.

Before returning: (1) in a group of abutting results with a proved zero, where f is C1 and 0 is not in f' over the
hull, only the proved one stays; (2) abutting unproved pieces are united; several proved single points inside a
continuum go into the one unproved piece; (3) a piece is not split further where f at its middle and both ends is
unbounded both ways; (4) an unproved piece over which f is C1 and strictly monotone, with f of one strict sign at both
ends (in exact arithmetic where possible), holds no zero and goes; (5) an exact double zero (f and f' exactly 0 at the
simplest fraction of the piece, 0 not in f'' over it) is proved. Pieces with a gap between are not united. No
`proved_only` option: an empty result means "no zero".

## Options

- Build all of it into 2.4.0.
- Build only the uniting of abutting pieces.

## Recommendation

All of it: on `x**2 - 2*x + 1` nine results become one, proved, and no zero can be lost where the proofs hold.

## Log

- 2026-12-27d (claude-code/claude-opus-5-6): answered by the owner: D-181
