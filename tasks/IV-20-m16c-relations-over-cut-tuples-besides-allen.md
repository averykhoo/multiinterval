---
type: Task
id: IV-20
title: 'M16c: relations over cut tuples besides allen_relations do not assert normalized operands'
brief: Only allen_relations asserts it, since its wrong answer would be silent and partial; the methods are unaffected
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 12 of 14. Source tag: M16c. The bullet below is verbatim.

* M16c: the other relations over cut tuples in `relations.py` (`before`, `adjoins`, ...) also read
  normalized operands and do not assert it; only `allen_relations`, whose wrong answer would be
  silent and partial, does. the methods are unaffected

## Log

- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-20: already done: D-22 (owner, Q14) rules that every cut-tuple relation asserts normalized operands; relations.py asserts _normalized in each, and allen_matrix goes through allen; pinned by tests/test_relations.py::test_every_relation_asserts_normalized_operands (24 passed, 2026-12-10)
  residual risk: none
