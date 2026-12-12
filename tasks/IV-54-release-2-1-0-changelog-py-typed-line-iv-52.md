---
type: Task
id: IV-54
title: 'Release 2.1.0: CHANGELOG py.typed line, IV-52, CORE-MATH full check, tag, installed trial'
brief: do not publish until the owner says (D-124)
pri: NOW
state: open
deps: []
source: session 2026-12-11a
created: 2026-12-11
moved: 2026-12-12b
updated: 2026-12-12b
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
