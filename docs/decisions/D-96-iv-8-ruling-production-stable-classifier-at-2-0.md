---
type: Decision
id: D-96
title: 'IV-8 ruling: Production/Stable classifier at 2.0.0, landing with the version bump'
actor: owner asked
ruled_by: claude-fable-5-2
decision_status: ACCEPTED
refs: [IV-8, D-94]
decided: 2026-12-06
session: 2026-12-06d
body_sha: sha256:096e903401c05335b36e1eeebfde5b536bf1b2d1b6194d6af6ee5ac0de8b5c45
accepted_by: claude-code/claude-opus-5-5
covered_by: D-105
---

Owner, 2026-12-06, verbatim (D-94, item 3, on IV-8's trove classifier for 2.0.0):

> 3 also check with fable

## Ruling

Ruled by claude-fable-5-2 (reader agent a49a017e400aead1a), 2026-12-06; full text `.scratch/fable-rulings-2026-12-06d/rulings.md` Call 2.

**`Development Status :: 5 - Production/Stable` at 2.0.0**, changed in `pyproject.toml` in the same commit as the 2.0.0 version bump (IV-8), not before; IV-29's stability paragraph must be in the tagged tree (if it were not, stay at Beta). The rc stays Beta as published.

Reasoning: Beta buys no freedom, since a break to the declared public surface is a 3.0 whatever the classifier says; the provisional parts are labelled where they live (IV-29); the evidence for the core (fuzz x10, gmpy2 backend, CI, ITF1788 vectors, CORE-MATH, the rc installed trial) is strong; metadata is per release, so 2.0.1 can change it at no cost.

Confidence: about 75%; the owner disagreeing would be taste, and the fallback (Beta at 2.0.0) costs nothing.
