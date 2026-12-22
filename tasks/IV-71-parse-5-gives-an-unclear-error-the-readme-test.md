---
type: Task
id: IV-71
title: parse(5) gives an unclear error; the README test command is a path on the author's machine
brief: from the 2.1.1 trial, C1 and C2
pri: LATER
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

From the 2.1.1 installed trial (docs/evidence/IV-69-trial-2.1.1-2026-12-22.md, C1 and C2): `MultiInterval.parse(5)` raises `object of type 'int' has no len()` instead of naming what it expects; the README, which PyPI shows, gives the test command as the author's own `C:/Users/user/anaconda3/envs/intervals/python.exe` path.

## Traps

## Read first
- multiinterval/multi_interval.py::MultiInterval.parse; README.md

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: Built (cherry-picked from the builder's worktree): parse and parse_value of a non-str raise TypeError 'expected a str, got int' in both classes; README's test command is python -m pytest -q. Tests in tests/test_fmt.py.
  residual risk: none
