---
type: Decision
id: D-150
title: mixed + - * / to nearest fill the gaps the exact result does not have
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-72]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:7d87ff03ff0b38978ca77c7d5d2316de091deb72d72d7dd2849b4ecb82fce24a
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

`+ - * /` of a `MultiInterval` with floats and exact numbers mixed leave a gap to nearest only where the exact result has one, as D-144 has it for `%`. The calls made in building it (IV-72):

1. The repair is local: the result pieces beside a false gap become one, with their outer ends as they were, and any piece between them goes into it. Every other piece keeps its value, type and flag. A first build that re-rounded whole results moved ends inward and lost exact members, and was dropped.
2. Where the exact result has an isolated point that exact operands give as an exact number and floats as its double, the exact point stays alone (D-31, as in `%`). So python's own float answer can be missing: `0.5 / -3.0` is not in `({-1/2} | {0.5}) / ({-3.0} | {3})`.
3. All-float results keep their false gaps (D-134 item 1): the owner's to change. All-exact and outward results are unchanged.
4. Cost: up to about 2.7x on a call that has such a gap or shares doubles between exact and float ends; other calls are unchanged within noise.

Checked by a second agent with its own exact oracle: about 243,000 mixed cases, no false gap left, no exact member lost; 131,000 other calls identical to before. The agent's call.

## Amendments

- 2026-12-22 (claude-code/claude-opus-5-6): the same now holds for `**` with an even or a set exponent and for `expand`. A set exponent fills a gap only between rational powers. Where the two sides of a gap both round to inf or both to 0, the values between them are past the doubles' reach and the pieces are joined although the exact result has the gap; `*` does so as well. An end of `%` that is an exact number of the exact result is exact, one that only rounds to it is a float (item 4 of D-134 as `%` applied it is narrowed). Checked by a second agent: about 99,000 even powers, 178,000 set powers, 258,000 `expand` calls.

- **2026-12-23c (claude-code/claude-opus-5-6):** item 3 is overtaken by D-158: all-float results lose their false gaps too (IV-72, D-161). Items 1 and 2 as one rule (D-153, D-156 follow it too): a lone exact point stays that number alone, so python's double of it can be missing; at the end of a longer piece the outermost value wins, each value typed by its own operands. For lone points this departs from the reason D-138 gives (keep python's own float answer).
