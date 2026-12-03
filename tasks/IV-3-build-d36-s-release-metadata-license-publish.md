---
type: Task
id: IV-3
title: "Build D36's release metadata: LICENSE, publish workflow, CHANGELOG"
brief: Ready (D36); the owner registers the pending publisher on pypi.org before the first tag
pri: NEXT
state: open
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-11-02a
updated: 2026-12-03c
aliases: [release-meta]
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "open items (ranked)", row 3 of 8 (id `release-meta`). The cells below are verbatim.

What: D36 built: `LICENSE` (MIT, Avery Khoo), `pyproject.toml`'s `license`/`license-files`, `readme`, `authors`, `urls`, classifiers; a tag-push publish workflow by PyPI trusted publishing; `CHANGELOG.md` from 2.0.0, its first entry the release notes (from the v1 -> v2 surface map). the owner registers the pending publisher on pypi.org before the first tag

Status / blocker: ready (D36); not scheduled

Spec: `docs/decisions.md` D36

## Log

- 2026-12-03a (claude-code/claude-opus-5-5): The repo is averykhoo/multiinterval since 2026-12-03 (D-91): project URLs and the PyPI pending publisher use that name.
- 2026-12-03b (claude-code/claude-opus-5-5): PyPI pending publisher, given to the owner 2026-12-03 to register: project multiinterval, owner averykhoo, repo multiinterval, workflow publish.yml (.github/workflows/publish.yml), environment pypi. Build the workflow with exactly these names, its publish job in the GitHub environment pypi with id-token: write. The owner kept the name multiinterval after weighing multi-interval (2026-12-03, in chat: "Nvm we'll use multiinterval"); D-85 stands.
- 2026-12-03c (claude-code/claude-opus-5-5): The owner registered the PyPI pending publisher, 2026-12-03 (D-92).
