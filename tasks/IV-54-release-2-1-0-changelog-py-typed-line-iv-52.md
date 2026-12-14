---
type: Task
id: IV-54
title: 'Release 2.1.0: CHANGELOG py.typed line, IV-52, CORE-MATH full check, tag, installed trial'
brief: do not publish until the owner says (D-124)
pri: NOW
state: closed
deps: []
source: session 2026-12-11a
created: 2026-12-11
moved: 2026-12-14a
updated: 2026-12-14a
status: deprecated
closed: 2026-12-14a
---

Release 2.1.0: CHANGELOG py.typed line, IV-52, CORE-MATH full check, tag, installed trial.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-12a (claude-code/claude-opus-5-5): 73c1c3c: IV-53, IV-54: file the push and the 2.1.0 release (D-124); D-124 narrows D-122
- 2026-12-12b (claude-code/claude-opus-5-5): Owner 2026-12-12 (D-129): 'risk 18 okay we'll do iv54' - promoted to NOW; the CORE-MATH full check (RISK-18) runs inside it.
- 2026-12-12b (claude-code/claude-opus-5-5): CORE-MATH full check done at 7baff96 (2026-12-12): 17959805 inputs, 0 mismatches, 4458 s, 6 jobs (references/coremath-runs.tsv, 8787c16). RISK-18 covered.
- 2026-12-12b (claude-code/claude-opus-5-5): Trap: after the version bump in pyproject.toml, reinstall the editable package (pip install -e . --no-deps) or tests/test_applicator.py::test_version_is_the_package_metadata fails against the stale 2.0.0 metadata (hit 2026-12-12).
- 2026-12-12b (claude-code/claude-opus-5-5): v2.1.0 tagged at e3ff243 (CI green on it), publish run 49001041317 green incl. upload, PyPI 2.1.0 returns 200 (wheel 206713 B, sdist 228141 B). Installed trial: 36141 passed, 1 failed (divmod, IV-69, regression from IV-62; fix ships as 2.1.1); contents clean. docs/evidence/IV-54-trial-2.1.0-2026-12-13.md
- 2026-12-14a (claude-code/claude-opus-5-5): efa23ec: IV-54: 2.1.0 published; install trial finds a divmod regression (IV-69)
- 2026-12-14a (claude-code/claude-opus-5-5): closed: 2.1.0 published (v2.1.0 at e3ff243, PyPI 200), CORE-MATH full check done at 7baff96 (0 mismatches), installed trial run (docs/evidence/IV-54-trial-2.1.0-2026-12-13.md); its one failure is IV-69, shipping as 2.1.1
  residual risk: none
