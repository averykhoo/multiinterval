---
type: Question
id: ASK-1
title: Past the 2**22-bit power limit, should MultiInterval give the open enclosure (as the code does) or the rounded-to-nearest value (as D-28 says)?
pri: NEXT
state: closed
deps: []
source: session 2026-11-30d
created: 2026-11-30
moved: 2026-11-30d
updated: 2026-12-02b
last_asked: 2026-12-02b
status: deprecated
closed: 2026-12-02b
answered: {on: 2026-12-02, session: 2026-12-02b, decision: D-90}
---

**Context:**

Past the exact-result limit of about 2**22 bits, `pown`, `pow`, `exp2` and `exp10` of exact operands stop computing exactly and warn with `PowerLimitWarning`. The records and the code disagree on what the nearest class (`MultiInterval`) returns there:

- D-28:13 (`actor: owner`) and D-78:30-32 say the nearest class gives the value rounded to nearest.
- README.md:124-129 and the code (`multiinterval/functions.py:178`, `:684`) give the tightest open float enclosure in BOTH classes. Seen first-hand 2026-11-30: `MI(F(1000001,1000000))**300000` is `(1.349858605097332, 1.3498586050973322)` with the warning; `OMI` gives the same.

Found while filling the criteria (IV-25, verified by an independent agent). AC-9 claims the outward class only until this is settled.

**Options:**

- (a) Keep the code: amend D-28 so both classes give the open enclosure past the limit. Consistent with how `MI` already treats an irrational value of exact operands (`MI(3)**MI(F(5,2))` is an open enclosure, not a rounded point). Then AC-9 is widened to both classes.
- (b) Change the code to match D-28: the nearest class returns the rounded-to-nearest point past the limit. Needs a code change, tests, the gate and the gmpy2 gate.

**Recommendation:**

(a). The code and README agree with each other and with the rest of the nearest class's handling of irrational results of exact operands; the record looks out of step, not the code, and (a) costs only a record amendment.

## Log

- 2026-12-02a (claude-code/claude-opus-5-5): Fable's opinion (2026-12-02, .scratch/ask1-fable/opinion.md): (a), ~90%. MI's rule is type-driven: an exact operand's non-exact result is the open enclosure in both classes (functions.py:234, :729; ops.py:417-421; 23 exact-operand probes, MI and OMI cuts identical). A closed rounded point would assert attainment (G-1/G-3). D-28's nearest-class clause came from a self-contradictory recommendation (references/owner-questions-2026-10-03/pown.md:120-122 vs :22-27, :79-84, :158-164); merge 87e6ea3 moved the code to the enclosure on 2026-10-04 and D-28 was never amended. (b) would also need pow and exp2/exp10 changed.
- 2026-12-02b (claude-code/claude-opus-5-5): answered by the owner: D-90
