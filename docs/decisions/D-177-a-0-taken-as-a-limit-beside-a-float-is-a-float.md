---
type: Decision
id: D-177
title: A 0 taken as a limit beside a float is a float outward too
tasks: [IV-115]
actor: claude-code/claude-opus-5-6
decided: 2026-12-27
session: 2026-12-27b
decision_status: PROVISIONAL
body_sha: sha256:6e75497c5169018058076b4a581a2af4f1d12c5e877af0fa9b25abef3a4cfda2
---

A 0 that `*` or `/` takes as a limit at `0 * inf` or `0 / 0` beside a finite float is a float, outward too (IV-115).
To nearest it was already; outward left it exact, so the two classes disagreed and `fma` could give `[1/3]` outward where
it gives `[0.3333333333333333]` to nearest.

1. The library changes, not the test: at every other corner a float operand's result is a float (D-31, D-32), also
   outward with finite ends.
2. What follows from it is accepted: `//` and `divmod` type a 0 or -1 as a float in both classes where the dividend's end
   is a float 0 (`[0.0] // [0, 3]` is `[0.0]`), and `derivative` and `newton` of an f with a float 0 in it can give the
   enclosure of an exact slope over an unbounded set, as they did over a bounded one. `newton` can then return a second,
   not unique piece one double wide beside a root. Sound, a little looser.
3. `atan2` outward still types a 0 by the ends of its own box, as its docstring says: a choice made earlier, left.

Checked by a second agent with its own oracle: every pair of a grid of 116 pieces and 20,000 random pairs per op; in `*`
and `/` only the type of a 0 changed; outward `fma` sound and tight in 9000 calls. The agent's call.
