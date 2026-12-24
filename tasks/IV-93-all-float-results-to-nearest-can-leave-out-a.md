---
type: Task
id: IV-93
title: All-float results to nearest can leave out a closed end's own answer by one double (%, cos, far sin_rev)
pri: NOW
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

To nearest, a result of all-float operands can leave out by one double the answer python gives at a closed end (found while checking IV-72, IV-81 and IV-88; 2.1.1 has the first too):

- `(-0.3, -1e-20] % 0.1` is `[0.0, 0.1)`; `-1e-20 % 0.1` is 0.1.
- `cos` over `(0.0, 2 * math.pi]` is `[-1, 1.0)`; the closed end gives 1.0.
- `sin_rev((-0.9166283267264026, 0.5934365632513043), [3506925376518223.5, 3506925376525256.5])` ends at `...5255.5)`.

## Traps

Mixed operands are done (IV-81, IV-83, IV-88); exact and outward results must stay as they are. D-134 item 1 kept all-float results bit for bit: changing them is the owner's to approve, as D-158 did for gaps.

## Read first

D-134, D-157, D-161, D-162; `.scratch/2026-12-23c/iv88.md` if it still exists

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): Built (0074791, picked as c24e8e4), checked by another agent: no wrong result in 482,000 old/new cases. Beyond the letter of D-171: a float c with an exact x changes too (206 of 3229). A wider x can drop an end a narrower x keeps (old rule for mixed c). The far-hull test asked too much of an exact x a few doubles wide; corrected. Waits for ci and fuzz.
- 2026-12-23c (claude-code/claude-opus-5-6): closed: Narrow form built and verified (D-171): far sin_rev, cos_rev, tan_rev hulls and cos/sin to nearest keep a closed end's own answer; % and // documented. ci and fuzz x10 green at f33f4dd. RISK-23 still covers un-hulled reverse pieces
  residual risk: none
