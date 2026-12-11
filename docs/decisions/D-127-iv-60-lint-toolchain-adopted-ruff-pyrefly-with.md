---
type: Decision
id: D-127
title: 'IV-60: lint toolchain adopted: ruff, pyrefly with a baseline, zizmor; mypy stays, ty rejected'
actor: owner asked
decision_status: ACCEPTED
ruled_by: claude-code/claude-sonnet-5-5
decided: 2026-12-12
session: 2026-12-12a
refs: [S-1, IV-60, IV-37]
tasks: [IV-60]
body_sha: sha256:54128eb6fa80a8f12e185ecd97e369485ac5a993eadfed035e5f43a04b49d38b
accepted_by: claude-code/claude-opus-5-5
covered_by: S-1
---

Owner, 2026-12-12, in chat, verbatim (S-1): "Okay yes then adopt whatever you or fable thinks is useful then cleanup and commit it all and push so it runs in cicd and we can check it works."

## Ruling

Agent call (claude-sonnet-5-5, IV-60), PROVISIONAL, on that delegation; the owner has not reviewed it.

Trial, 2026-12-12, throwaway conda env (python 3.12; ruff 0.17.7, mypy 2.4.1, pyrefly 1.5.3, ty 1.4.0, pyright 1.1.414, zizmor 1.33.1) on multiinterval/ (13149 lines):

| tool | before | verdict |
|---|---|---|
| mypy | 0 | stays; the reference checker (IV-37 config) |
| pyrefly | 35 errors (25 once `gmpy2` is replaced by Any) | ADOPTED with a baseline of 25 |
| ty | 40 diagnostics | REJECTED |
| ruff, the wide trial set (F E9 B UP SIM C4 PIE PERF RUF PT PLE PLW selected PLR ARG) | 1992 | narrowed to bug-finding rules |
| ruff, the adopted set | library 21, tests 276, tools 32 before ignores; 0 after | ADOPTED |
| zizmor | 21 (16 unpinned-uses, 5 artipacked) | ADOPTED, 0 after |
| pyright --verifytypes | 81.6% type completeness, 151 findings | MANUAL release check, not CI |

pyrefly's 25: none is a runtime bug and mypy is clean on the same code. 12 are `self.end(*a, DOWN)` read as 4 positional arguments (functions.py:482-513: `a` is a 2-tuple, a false positive); 3 are the `@contextmanager` overloads (elementary.py:154-158); 4 are `_pandas_scalar`/`_pandas_ns` overrides (time_interval.py:918-1109); the rest are single annotation disagreements (reverse.py:232 a `list` assigned to a `tuple` annotation, steps.py:150 `range()` of a float-typed value behind an `is_infinite` guard, time_interval.py:706 a `str` where pandas wants a Literal, multi_interval.py:1128 `__rpow__` parameter name, functions.py:190 `per_piece` possibly unbound, set only on the early-exit path that also fills `held`, so a fragile shape, not a bug). They are recorded in tools/pyrefly-baseline.json, so a NEW finding fails CI and an old one costs nothing; the baseline is regenerated on purpose. ty was louder (40, the same disagreements plus the gmpy2 and `contextmanager` ones as errors and warnings), so it is not adopted; retry when it is out of beta.

ruff adopted: F, E9, B, PLE, PLW, PLR0124, PLR0133, SIM101/201/202, PIE, C4, PERF, RUF012, RUF059. Not adopted: UP (the code is `typing.Optional/Tuple` on purpose), S, ruff format, E501, RUF001-003 (unicode math is deliberate), PT (576 PT018 and 205 PT006: style), ARG (160+), B905 (changes behaviour), PLW2901, PERF401, PLR1714, RUF007 (style). Tests carry a per-file ignore list for the rules that are the test (`not a == b`, `x != x`, loop closures called at once). Library fixes, none a behaviour change: `# noqa: F401` on `Fraction` in multi_interval.py (the doctests use it from the module namespace, so removing it would break them), `# noqa: PLR0124` on the two deliberate nan tests (multi_interval.py `item != item`, periodic.py `x == x`), `# noqa: PLW0603` on numpy_compat.py's lazy cache, `_box` for an unused loop variable in solver.py. Four unused imports removed from tests. No real bug found by any tool.

Where it runs: tools/lint.sh, the same script locally and in ci.yml's `lint` job (the tools pinned in a `lint` extra, never a runtime dependency). It is NOT a phase of tools/gate.py: that ledger records pytest runs against the code's content id, a lint verdict would stale on every edit and takes seconds. Workflows: every action pinned by commit SHA with its tag in a comment, `persist-credentials: false` on every checkout, `.github/dependabot.yml` for github-actions only, monthly (the package has no runtime dependencies and the test/lint extras are pinned or floored).

Sabotage (each planted, `tools/lint.sh` exit 1, then reverted, exit 0): unused `import os` (ruff), untyped `def` (mypy), `-> int` returning `"a" + 1` (pyrefly), unpinned `uses: actions/checkout@v5` (zizmor).

## Amendments

- **2026-12-12a (claude-code/claude-opus-5-5):** 2026-12-12a close (claude-code/claude-opus-5-5), from the arbiter's review (.scratch/lint-adopt/arbiter-D-127.md), facts since the ruling: the pyrefly baseline is 9, not 25 (676d0eb, IV-37: the `self.end`, `@contextmanager` and reverse.py:232 items are gone; left: functions.py 1, multi_interval.py 1, steps.py 2, time_interval.py 5); `pyright --verifytypes` is 98.8%, 5 findings (676d0eb, measured by the IV-37 builder, not re-measured); mypy and pyrefly also read tests/typing_probe_reverse.py (24998fc), whose `assert_type`s check the reverse overloads (sabotage: a wrong stub, lint exit 1). pyproject.toml's pyrefly comment still says "see D-* in docs/decisions/": it means this record, D-127. CI green on 308b638 and 24998fc, the lint job included.
