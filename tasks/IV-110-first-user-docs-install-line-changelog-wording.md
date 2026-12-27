---
type: Task
id: IV-110
title: 'First-user docs: install line, changelog wording, missing docstrings, formatting and time-set parsing'
pri: NOW
state: closed
deps: []
source: session 2026-12-26c
created: 2026-12-26
moved: 2026-12-27c
updated: 2026-12-27c
status: deprecated
closed: 2026-12-27c
---

From the 2.2.0 fresh-user trial (docs/evidence/IV-108-release-2.2.0-2026-12-26.md, C2 to C6): the changelog's upgrade notes are dense and full of unexplained IV ids; the PyPI page has no plain `pip install multiinterval` line, has maintainer jargon and cites repo files without links; many public methods have no docstring in `help()`; nothing says `str` of a time set cannot be parsed back; nothing says how to format rounded ends (`f"{x:.3f}"` is a TypeError).

## Traps

## Read first

## Log

- 2026-12-26e (claude-code/claude-opus-5-6): From the 2.3.0 fresh-user trial (docs/evidence/IV-113-release-2.3.0-2026-12-27.md): str of a DecoratedInterval does not read back through text_to_decorated_interval ([1, inf]_dac becomes [1, inf)_dac; [1, 2)_com raises); help(sqr_rev) and help(cos_rev) do not say that a float point x can give {}.
- 2026-12-27c (claude-code/claude-opus-5-6): Owner's words are in the newest decision: a much shorter README that links to the docs site. The site exists (docs.yml, pdoc, front page = README). Plan (agent, PROVISIONAL): the README's detail moves to a guide page on the site, its examples still run as doctests.
- 2026-12-27c (claude-code/claude-opus-5-6): Built (agent, PROVISIONAL): short README, docs/guide.md as guide.html, CONTRIBUTING.md, docstrings, upgrade notes; not pushed, task left open for verification. Calls made: the departures table's record titles moved to CONTRIBUTING.md; changelog ids removed rather than explained. Notes and checks: docs/evidence/IV-110-build-2026-12-27.md.
- 2026-12-27c (claude-code/claude-opus-5-6): closed: README 592 to 97 lines, the detail in docs/guide.md (guide.html on the site, doctested), help() texts, plain changelog; verified independently, wording fixes in 137d1af
