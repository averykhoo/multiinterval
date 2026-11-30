---
type: Task
id: IV-24
title: 'atan2 soundness test oracle: prec 60 cannot resolve tiny-angle examples'
brief: Test-only fix; gate:rest red on unchanged code since 2026-11-27 (.hypothesis replays it); library is sound
pri: NEXT
state: closed
deps: []
source: session 2026-11-27a
created: 2026-11-27
moved: 2026-11-30a
updated: 2026-11-30a
status: deprecated
closed: 2026-11-30a
---

The atan2 soundness test's oracle cannot resolve tiny-angle examples, so `gate:rest` is red on unchanged code
since 2026-11-27 (filed by session 2026-11-27a, an agent's cheap-to-undo call).

- Failing test: `tests/test_functions.py::test_atan2_outward_sound_on_floats`, 1 failed / 7187 passed
  (`tools/gate.py run gate:rest`, log `.gate-runs/20261127-092206-gate-rest-22744.log`, code id `c:3ffd72bd649a`,
  the same code id 2026-11-16's green 7188 ran on: the 2026-11-27a engine re-pin `fb132fc` changed only markdown).
- Example (Hypothesis): y = [-3.337657301944792e-54, 0), x = [1/2, 1). The library returns
  `(-6.675314603889583e-54, 0.0)`, lower end open; the oracle `_true_angle(v=-3.337657301944792e-54, u=1/2)` gives
  Decimal `-6.67531460388958345593051933013514208522488052953366249022008E-54`, below the bound, so the assert fails.
- Arithmetic (checked with exact rationals and 250-digit Decimal): the returned lower bound is exactly 2y; the
  true angle atan(2y) is 9.9e-161 above it, so it lies strictly inside the open interval: the library is sound.
  `tests/test_functions.py::_true_angle` works at `ctx.prec = 60` (and `_atan(..., 60)`), a relative precision of
  60 digits, which rounds the angle to 1.46e-113 below the bound: the test oracle is wrong.
- The example is now in the gitignored `.hypothesis/` database, so every `gate:rest` on this machine replays it
  and stays red until the oracle is fixed.

Fix options (test code only; the library needs no change):
1. Raise `_true_angle`'s precision relative to the operand magnitude: for |z| = |v/u| tiny, atan(z) - z is about
   -z**3/3, so the digits needed grow with -2*log10|z|; pick `prec` from the exponents of v and u (or of q), not 60.
2. Compare exactly: decide `_holds_angle` with exact rationals, or with a rigorous bound on atan(z) - z
   (z - z**3/3 <= atan(z) <= z for z >= 0, mirrored for z < 0) where z is small, falling back to Decimal otherwise.
3. Either way, pin the example with `@example(...)` on `test_atan2_outward_sound_on_floats` so it is replayed on
   every machine, not only from this one's `.hypothesis/` database; check `test_atan2` siblings that share
   `_true_angle` (the assert at its other call site) for the same gap.

Done when: the pinned example passes, the oracle was seen to fail on it at prec 60 first (sabotage), and
`tools/gate.py run gate:rest` is green.

## Traps

- `gate:rest` is red on every run on this machine until this is fixed (the `.hypothesis/` database replays the
  example); a red `gate:rest` on this test is this item, not the code under change. Do not clear `.hypothesis/`
  to get green: that hides the bug.

## Read first

- `tests/test_functions.py::_true_angle`, `tests/test_functions.py::_holds_angle`,
  `tests/test_functions.py::test_atan2_outward_sound_on_floats`
- `.gate-runs/20261127-092206-gate-rest-22744.log` (gitignored, this machine only)

## Log

- 2026-11-30a (claude-code/claude-opus-5-5): closed: oracle precision follows the operand exponents (cf7389d); pinned example; gate:rest green
  residual risk: none
