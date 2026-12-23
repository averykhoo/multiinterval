---
type: Task
id: IV-89
title: test_isotone misses a rounded end that the union swallowed
pri: LATER
state: closed
deps: []
source: session 2026-12-23a
created: 2026-12-23
moved: 2026-12-23a
updated: 2026-12-23a
status: deprecated
closed: 2026-12-23a
---

The x10 fuzz on `master` (`b8524f2`, run 51239156524) was red: `test_isotone[exp10]`, A = `(-inf, -2) ∪ (-2 + 1/10**30, -1)`,
B = `(-inf, -2) ∪ (-2, -1)`. Test oracle, not the library: the second piece's image is `(0.009999999999999998, 1/10)`, whose
rounded end is swallowed by the union with `(0, 1/100)`, and the test asked the union whether an end was rounded. 2.1.1
returns the same. Fix: ask per piece, pin the case, and say in the documented promise that a swallowed rounded end counts.

## Traps

## Read first

- `tests/test_functions.py::test_isotone`, D-29's 2026-12-22 amendment, IV-77

## Log

- 2026-12-23a (claude-code/claude-opus-5-6): closed: test oracle asks per piece, case pinned, promise reworded; verified by a separate agent (57,959 random nested inputs, 0 failures of the new condition)
