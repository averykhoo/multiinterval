---
type: Task
id: IV-67
title: Adopt IEEE 754 binary64 test vectors as degenerate-interval tests (TestFloat f64 directed, UCBTest eq rows)
brief: correctly-rounded rows only (UCBTest eq); directed modes give the two ends; vendor a sample, licence noted
pri: LATER
state: closed
deps: []
source: session 2026-12-12b
created: 2026-12-12
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

From the owner (D-133): treat 754 test vectors as degenerate intervals and use them as tests. Sources surveyed 2026-09-29 in references/test-vector-sources.md § 4 and its pull-in order item (5): Berkeley TestFloat 3e (BSD-style; a generator, build in WSL, f64 add/sub/mul/mulAdd/div/sqrt under -rmin/-rmax), UCBTest (netlib, Sun permissive licence; addd/subd/muld/divd/sqrtd ~1000+ 'eq' rows each, modes n/z/p/m). IBM FPgen is binary32 only: skip. A degenerate interval [x] op [y] must contain the exact result and its ends must be the RD and RU results the vectors give; fma (mulAdd) checks the single rounding.

## Traps
- only 'eq' rows claim a correctly rounded result; vn/nb rows are tolerances
- exception flags have no interval meaning; ignore them, keep signed zeros and infinities

## Read first
- references/test-vector-sources.md § 4

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): 225f410: UCBTest step done (4840 eq rows, all agree). TestFloat step (fma/mulAdd vectors; SoftFloat+TestFloat built in WSL) not started: the build was refused by the permission check; awaits the owner's go.
- 2026-12-12b (claude-code/claude-opus-5-5): D-135: squashed multi-piece test committed (32 cells, ~2.6 s), verified (PASS).
- 2026-12-14a (claude-code/claude-opus-5-5): 05a92f0: IV-67: adopt IEEE 754 vectors as degenerate-interval tests (D-133); engine feedback on an unchecked tasks link
- 2026-12-22a (claude-code/claude-opus-5-6): closed: 1900 TestFloat binary64 rows vendored and tested (efda850); 409815 generated cases gave 0 disagreements. CI green on 0dcde68 (Linux x86/ARM 3.12 to 3.14 and 3.12.5, Windows 3.12/3.14, macOS 3.14, gmpy2, exhaustive); fuzz x10 green on e274e88 and 143a10c (same library code).
  residual risk: none
