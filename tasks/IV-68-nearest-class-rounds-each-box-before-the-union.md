---
type: Task
id: IV-68
title: 'Nearest class: % rounds each box before the union and can drop a point of the exact result'
brief: predates IV-62; outward unaffected; all-float values stay bit for bit unless the owner agrees (D-134)
pri: LATER
state: open
deps: []
source: session 2026-12-12b
created: 2026-12-12
moved: 2026-12-12b
updated: 2026-12-12b
---

Found by CI fuzz on 4206414 (run 48965999176): MultiInterval(-2, 4.244776083817099e-257) open both ends % (-inf, -2) open gives (-inf,-2.0) | (-2,0], exact (-inf,0]; the pre-IV-62 code gives (-inf,-2.0) | (-2.0,0.0]. modulo.py::mod splits the dividend at 0 and rounds each box's piece (_round_tagged / round_piece) before kernel.normalize; to nearest the box end -2+tiny becomes -2.0 open and the pieces no longer touch. The nearest class promises no enclosure (charter, README rounding row), but a hole inside the exact result is a needless defect. Fix idea: union the exact box pieces first, then round, as + - * / do. The test oracle was widened to accept this (tests/test_mixed_operand_ends.py), and that widening also lets a made-up exact-end gap pass; tighten it back when this is fixed. Evidence: docs/evidence/IV-62-fuzzfail-2026-12-12.md.

## Traps
- all-float results must stay bit for bit unless the owner agrees (D-134 item 1)

## Read first
- multiinterval/modulo.py::mod, _round_tagged

## Log
