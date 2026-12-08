# Residual-risk register

LIVING. Residual risks (FRAMEWORK P17, §7.4): each is a risk that was not reasonably practicable to
eliminate, with whom it affects, why it stays, the control that holds it and where it came from.
`task close` appends the residuals of a task's `## Design review`; edit an entry only when the
code changes. Ids are `RISK-n`, never reused.

## RISK-1: version is 2.0.0.dev0, must be bumped to the chosen rc before tagging or the tag check refuses

- **affects:** owner at tag time
- **why not eliminated:** release version is the owner's pick
- **control:** individual: publish.yml tag-vs-version check
- **from:** IV-3, session 2026-12-03c

## RISK-2: (retired 2026-12-08a: IV-45 ffe488d: rounded_pow gives up at a metered work budget with PrecisionLimitWarning, D-108) (3+2^-2M)^600 still stalls

- **affects:** callers raising near-integer bases to huge powers
- **why not eliminated:** the capped ziv and exact_pow(..., 1<<26) both give up before it finishes
- **control:** individual: tests/test_pown_huge.py pins the cases that do finish
- **from:** IV-5, session 2026-12-07a
- **retired:** session 2026-12-08a (claude-code/claude-opus-5-5): IV-45 ffe488d: rounded_pow gives up at a metered work budget with PrecisionLimitWarning, D-108; kept so its id is never reused
