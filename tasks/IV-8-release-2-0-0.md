---
type: Task
id: IV-8
title: Release 2.0.0
brief: 'Waits on x2-cosh-zero, from-cuts-reason, release-meta; owner 2026-09-26: release when everything is fully done'
pri: NEXT
state: open
deps: [IV-1, IV-2, IV-3]
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-11-02a
updated: 2026-12-03c
aliases: [H1]
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "open items (ranked)", row 8 of 8 (id `H1`). The cells below are verbatim.

What: release 2.0.0 (`pyproject.toml` is `2.0.0.dev0`, no tag). before it: rows x2-cosh-zero, from-cuts-reason and release-meta (the licence, metadata, publish workflow and changelog with the release notes, D36), the CORE-MATH full check again if the scalar evaluator changes (clean at `7dd2c0d`), claiming `multiinterval` on PyPI (the first upload, by the publish workflow)

Status / blocker: waiting on those rows (owner, 2026-09-26: release "when everything is fully done")

Spec: `docs/decisions.md` D5, D17, D36, H1 in "owner answers to the open questions" (2026-09-26)

## Log

- 2026-12-03c (claude-code/claude-opus-5-5): Owner 2026-12-03 (D-92): a test release first, not 2.0.0 out of the gate; everything ready before any release. Version of the test release: the coordinator recommends 2.0.0rc1 (pip skips pre-releases by default; claims the name; leads to 2.0.0); awaiting the owner's pick.
- 2026-12-03c (claude-code/claude-opus-5-5): Owner 2026-12-03 picked 2.0.0rc1 for the test release (D-92 amendment): tag v2.0.0rc1 once IV-1..3 are done, verified and pushed; then 2.0.0.
