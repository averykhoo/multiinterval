---
type: Decision
id: D-155
title: To nearest, a function's piece with one float and one exact end holds the value at both
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-85]
decided: 2026-12-23
session: 2026-12-22a
body_sha: sha256:bd3985c0b981b68361fcd5f4db9f13d5555e24ac1ee288613a5edf69e7c75fa7
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

To nearest, a `MultiInterval` piece with one float and one exact end holds f at each closed end, for every one-argument function, `rootn` and `log` to a base (IV-85). The calls made in building it:

1. Only a closed exact end whose value is irrational makes the piece grow, and only where the float end's double passes that value: the piece reaches on to the value's enclosure, `sqrt([49/5, 9.8])` = `[3.1304951684997055, 3.130495168499706)`. An open end gets nothing of its own.
2. Such an end may be sharper or wider than f of its own operand end alone: it is what f at the other closed end gives. The pinned sharpness check accepts that for mixed pieces to nearest only.
3. `sec`, `csc` and `cot` order the ends by their doubles and compare exactly only where those do not decide; where the compare gives up, the outer doubles are returned, closed, with a warning, as before (D-116).
4. A gap of one double between two pieces can still show, or show anew, over a pole of `sec` (D-152 item 2). Unchanged as a class.
5. Left as they are: `sin` and `cos` of a piece with one extremum inside (IV-81), and `asin` and `acos` of a piece past ±1 (D-32).
6. Cost: a piece whose ends have results within a few doubles takes 15 to 45% longer; other pieces the same, `sec` half the time.

All-float, all-exact and outward results are unchanged. Checked by a second agent against its own MPFR oracle: 233,636 calls, no value at a closed end lost, none wider than the rule. The agent's call.

## Amendments

- **2026-12-23c (claude-code/claude-opus-5-6):** the `sin` and `cos` part of item 5 is overtaken by D-158: they hold both end values too (IV-81, D-162).

- **2026-12-23c (claude-code/claude-opus-5-6):** IV-104: item 1's 'An open end gets nothing of its own' has one exception. Where the values at both ends of the piece round to nearest onto one double, the piece holds that double whatever its flags, as a piece with two float ends does (D-26): sqrt([49/5, 9.8)) is [3.1304951684997055, 3.130495168499706). An infinite end counts as exact here: atan and acot of a piece from a large float to an infinity hold the double too.
