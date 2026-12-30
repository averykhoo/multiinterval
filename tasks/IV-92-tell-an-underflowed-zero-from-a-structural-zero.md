---
type: Task
id: IV-92
title: Tell an underflowed zero from a structural zero in derivatives
pri: SOMEDAY
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-23
moved: 2026-12-23c
updated: 2026-12-30a
---

A derivative term that underflowed to zero times an overflowed factor silently gives [0.0] (D-154): derivative(lambda x: (1000 + x*1e-200*1e-200).exp(), 1.0). 2.1.1 gave {} with IndeterminateResultWarning. Documented as a limit for now.

## Traps

The cheap fix (only an exact zero stays zero) breaks (1000 + x*0).exp(), which is rightly 0 now. A real fix tracks structural zeros through every chain rule.

## Read first

.scratch/2026-12-23c/fable2.md section 4; D-154

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): D-172: the wrong 0 now warns (939be3c, 9522eef, 4f60cea; ci and fuzz x10 green at 4f60cea). The 0 itself is still wrong: a real fix stays here.
- 2026-12-26d (claude-code/claude-opus-5-6): fable2.md is on the branch archive/cloud-2026-12-26: scratch/2026-12-23c/fable2.md (section 4).
- 2026-12-30a (claude-code/claude-opus-5-6): fable2.md section 4 is now tracked: docs/evidence/IV-124-cloud-archive-2026-12-30.md. The branch archive/cloud-2026-12-26 is now the tag archive-cloud-2026-12-26.
