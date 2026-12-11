---
type: Task
id: IV-60
title: 'Lint and static-check toolchain: adopt, run in CI (S-1)'
brief: dev-only tools; no behaviour change from a lint fix; NaN self-compares are deliberate
pri: NOW
state: closed
deps: []
goals: [G-6]
source: session 2026-12-12a
created: 2026-12-12
moved: 2026-12-12a
updated: 2026-12-12a
status: deprecated
closed: 2026-12-12a
---

Adopt a lint and static-check toolchain (S-1): trial pyrefly (and ty) beside mypy, `pyright --verifytypes`, ruff check with bug-finding rule sets, zizmor on `.github/workflows/`; adopt what is useful (agent call, PROVISIONAL, owner delegated "you or fable"), fix or justify its findings, run it in CI, push and see it run.

## Traps
- `multi_interval.py:248` `item != item` is a deliberate NaN test (ruff PLR0124 flags it): ignore with a reason, never "fix".
- tools are dev-only: no new runtime dependency; the trial env is a throwaway conda env, removed after.
- a CI change is the task here (owner asked for it in CI).
- rounding code: no behaviour change from a lint fix; the gate must stay green and fuzz covers the push.

## Read first
- pyproject.toml `[tool.mypy]`, `.github/workflows/ci.yml`, `tools/gate.py` (BACKEND_FILES, phases), CLAUDE.md § gate and § push

## Log

- 2026-12-12a (claude-code/claude-sonnet-5-5): lint toolchain built and gated locally (gate:itf 27878 passed, gate:rest 8348 passed; first rest run red only from 0xC0000142 spawn failures under load). D-127 PROVISIONAL. Not pushed; CI lint job unseen. No real bug found.
- 2026-12-12a (claude-code/claude-opus-5-5): pushed 308b638 (prepush green on the second run; the first lost one 0.5 s timing bound under load, IV-61). CI ci green incl. the lint job's first run; dependabot opened PRs #3, #4 (action bumps) for the owner.
- 2026-12-12a (claude-code/claude-opus-5-5): closed: IV-60: close; ruff, pyrefly (baselined), zizmor beside mypy in tools/lint.sh and ci.yml's lint job; green in CI
  residual risk: RISK-17
