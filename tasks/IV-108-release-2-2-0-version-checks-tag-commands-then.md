---
type: Task
id: IV-108
title: 'Release 2.2.0: version, checks, tag commands; then the installed trial'
brief: the owner pushes the tag from their own machine; go is ASK-19
pri: NOW
state: open
deps: []
source: session 2026-12-26a
created: 2026-12-26
moved: 2026-12-26a
updated: 2026-12-26a
---

The release commit, the CORE-MATH check, type completeness, the contents of the sdist and wheel, ci and fuzz green, master. After the owner's tag: the publish run, PyPI, the installed trial (D-93).

## Traps

A published version can never be replaced; a pushed tag is never moved.

## Read first

docs/runbooks/release.md

## Log

- 2026-12-26a (claude-code/claude-opus-5-6): 2026-12-26: 20ad57a: version 2.2.0; CORE-MATH clean (0 of 17959805 inputs); sdist and wheel hold the same files as 2.1.1, twine check passes; pyright completeness 98.8%. Left: ci and fuzz green, master, the owner's tag, the trial.
