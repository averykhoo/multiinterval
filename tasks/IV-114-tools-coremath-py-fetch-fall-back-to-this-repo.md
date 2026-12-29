---
type: Task
id: IV-114
title: "tools/coremath.py fetch: fall back to this repo's release coremath-284b3b0 when gitlab.inria.fr is down"
brief: 'the busy page comes with status 200: check before caching; sha256 against the manifest as now'
pri: NOW
state: closed
deps: []
source: session 2026-12-26e
created: 2026-12-27
moved: 2026-12-29a
updated: 2026-12-29a
status: deprecated
closed: 2026-12-29a
---

tools/coremath.py fetch: fall back to this repo's release coremath-284b3b0 when gitlab.inria.fr is down.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-29a (claude-code/claude-opus-5-6): closed: fetch reads only this repo's release coremath-284b3b0; a real fetch gave all 24 files, byte for byte the cache's
  residual risk: none
