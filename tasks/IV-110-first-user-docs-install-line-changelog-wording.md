---
type: Task
id: IV-110
title: 'First-user docs: install line, changelog wording, missing docstrings, formatting and time-set parsing'
pri: LATER
state: open
deps: []
source: session 2026-12-26c
created: 2026-12-26
moved: 2026-12-26c
updated: 2026-12-26e
---

From the 2.2.0 fresh-user trial (docs/evidence/IV-108-release-2.2.0-2026-12-26.md, C2 to C6): the changelog's upgrade notes are dense and full of unexplained IV ids; the PyPI page has no plain `pip install multiinterval` line, has maintainer jargon and cites repo files without links; many public methods have no docstring in `help()`; nothing says `str` of a time set cannot be parsed back; nothing says how to format rounded ends (`f"{x:.3f}"` is a TypeError).

## Traps

## Read first

## Log

- 2026-12-26e (claude-code/claude-opus-5-6): From the 2.3.0 fresh-user trial (docs/evidence/IV-113-release-2.3.0-2026-12-27.md): str of a DecoratedInterval does not read back through text_to_decorated_interval ([1, inf]_dac becomes [1, inf)_dac; [1, 2)_com raises); help(sqr_rev) and help(cos_rev) do not say that a float point x can give {}.
