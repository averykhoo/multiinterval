---
type: Task
id: IV-70
title: Fraction ** set misses the true value on CPython 3.12.0-3.12.4 (the base is rounded before __rpow__)
brief: soundness; full fix is requires-python >= 3.12.5, the owner's call
pri: NOW
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

On CPython 3.12.0 to 3.12.4 `Fraction(1, 3) ** OutwardMultiInterval(2)` is `(0.11111111111111109, 0.1111111111111111)`, which misses 1/9: `Fraction.__pow__` there answers any non-rational exponent with `float(a) ** b`, so `__rpow__` gets a rounded base. Correct from 3.12.5 (it returns NotImplemented). Re-run by the coordinator on 3.12.3 and 3.13.18. `requires-python` is `>=3.12`, and 3.12.3 is Ubuntu 24.04's python. CI takes the newest 3.12 and never sees it. Found by the 2.1.1 installed trial: docs/evidence/IV-69-trial-2.1.1-2026-12-22.md, B1.

Options: raise the floor to `>=3.12.5` (the library cannot see the unrounded base, so this is the only full fix), or document it in the README. The floor is the owner's call; it needs a release.

## Traps
- tests that fail there: test_outward.py::test_a_fraction_base_stays_exact, test_numpy_compat.py (two power cases), test_propagation.py::test_a_number_to_the_power_of_a_set

## Read first
- multiinterval/multi_interval.py::MultiInterval.__rpow__; docs/evidence/IV-69-trial-2.1.1-2026-12-22.md

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: requires-python >=3.12.5, the reason in the README (D-143); takes effect for users with the next release. CI green on 0dcde68 (Linux x86/ARM 3.12 to 3.14 and 3.12.5, Windows 3.12/3.14, macOS 3.14, gmpy2, exhaustive); fuzz x10 green on e274e88 and 143a10c (same library code).
  residual risk: none
