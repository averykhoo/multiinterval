---
type: Task
id: IV-55
title: 'User docs: an API reference site'
brief: "no rush (owner 2026-12-11); hosting is a CI/repo-settings change: owner's"
pri: LATER
state: closed
deps: []
source: session 2026-12-11a
created: 2026-12-11
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

User docs: an API reference site

Owner, 2026-12-11 (asked "Btw do we have docs"; told only README.md and docstrings exist, no hosted API reference): "File it as a task to have docs but let's leave it for now, no rush"

Suggested (agent, not decided): pdoc or mkdocs+mkdocstrings from the existing docstrings and IV-37 type hints, README as the front page, hosted on GitHub Pages. Publishing needs a workflow file and Pages enabled: the owner's call.

## Traps

## Read first
- README.md (doctested), pyproject.toml [project.urls]

## Log

- 2026-12-14a (claude-code/claude-opus-5-5): 4243802: IV-55, IV-38: API reference site (pdoc, GitHub Pages); the property-or-method naming rule documented
- 2026-12-22a (claude-code/claude-opus-5-6): closed: the API reference site is live (https://averykhoo.github.io/multiinterval/, both pages 200 on 2026-12-22), deployed from de52378 by docs.yml (4243802)
  residual risk: none
