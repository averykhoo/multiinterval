---
type: Decision
id: D-122
title: IV-50 ships in 2.0.1, not before 2.0.0; 2.0.0 is Production/Stable
ruled_by: claude-code/claude-opus-5-5
actor: owner asked
decided: 2026-12-10
session: 2026-12-10b
decision_status: ACCEPTED
body_sha: sha256:8ec71553b5e6248c6b5ba973623a7f9a0e5e5e485c526983baed879268ef4ec6
narrowed_by: [D-124]
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Okay for 2.0.0 once everything is settled, I'll leave it to you or fable

## Ruling

(1) IV-50 (log to a base within 2**-K of 1 stalls) does not block 2.0.0. It costs time only and never gives a wrong bound (fable review, references/decision-review-2026-12-10.md). Its fix is a detect-first row that leaves every double unchanged, so it is semver-compatible as 2.0.1. Fixing it first would touch the scalar evaluator and force an rc3 plus another CORE-MATH full check.

(2) pyproject's classifier moves from Development Status :: 4 - Beta to 5 - Production/Stable for 2.0.0. Two release candidates, CI, the x10 fuzz, the gmpy2 runs, the CORE-MATH full check and the installed trials are all clean, and the README's stability section already states what 2.x keeps.
