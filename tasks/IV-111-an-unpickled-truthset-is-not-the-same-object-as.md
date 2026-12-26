---
type: Task
id: IV-111
title: An unpickled TruthSet is not the same object as TruthSet.TRUE
pri: SOMEDAY
state: open
deps: []
source: session 2026-12-26c
created: 2026-12-26
moved: 2026-12-26c
updated: 2026-12-26c
---

`pickle.loads(pickle.dumps(TruthSet.TRUE)) is TruthSet.TRUE` is False (equal, same hash), while `NEG_INF` keeps its identity. It matters for `is` checks across processes. Reproduced 2026-12-26 on 2.2.0; docs/evidence/IV-108-release-2.2.0-2026-12-26.md C7.

## Traps

## Read first

## Log
