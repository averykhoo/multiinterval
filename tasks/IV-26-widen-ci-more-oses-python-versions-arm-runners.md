---
type: Task
id: IV-26
title: 'Widen CI: more OSes, Python versions, ARM runners, if free for a public repo'
brief: 'Low importance (owner): math should not diverge across platforms; only runners that cost nothing'
pri: LATER
state: closed
deps: []
source: session 2026-11-30d
created: 2026-11-30
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

Widen CI: more OSes, Python versions, ARM runners, if free for a public repo.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-12b (claude-code/claude-opus-5-5): 2026-12-12 check (sonnet reader, D-128): free and unlimited for a public repo incl. ubuntu-24.04-arm, windows-11-arm, macos (docs.github.com runners + billing pages; arm64 GA for public repos 2025-08-07); 6 h job cap, 20 concurrent jobs (5 macOS). Proposed: widen only ci.yml gate to {ubuntu, windows, macos, ubuntu-24.04-arm} x {3.12, 3.14}; skip macos-intel (no gmpy2 wheel). Untested off Linux; test_gate_ledger pins ci.yml. Report: .scratch/2026-12-12b/iv26-ci-free.md
- 2026-12-12b (claude-code/claude-sonnet-5-5): 2026-12-12 (D-130): ci.yml gate matrix gained ubuntu-24.04-arm x python 3.12 and 3.14, gate-gmpy2 now a matrix over ubuntu-latest and ubuntu-24.04-arm (PROVISIONAL picks; aarch64 wheels exist for gmpy2, numpy, python-flint on 3.12-3.14, PyPI JSON 2026-12-12). Same test-count floor keys. Left: Windows, macOS (arm, and intel if a gmpy2 wheel exists), windows-11-arm, 3.13 on ARM, fuzz on ARM; first ARM CI run not yet seen.
- 2026-12-12b (claude-code/claude-opus-5-5): 3527385: ARM jobs added (D-130): gate on ubuntu-24.04-arm 3.12/3.14, gate-gmpy2 on arm. Still open: macOS/Windows runners. Dependabot auto-merge proven: #1 and #4 merged with GITHUB_TOKEN.
- 2026-12-22a (claude-code/claude-opus-5-6): D-148: Windows 3.12/3.14 green in ci.yml, macOS 3.14 green once; macOS moved to macos.yml, not required for master. Closes when both macOS jobs have run green.
- 2026-12-22a (claude-code/claude-opus-5-6): closed: Windows, macOS and ARM run the gate. macOS 3.14 green on 0dcde68 (run 51120645750), 3.12 green on 81073e5 (run 51131459011); not yet both on one commit, since each time the other job got no runner (0 steps). macOS is its own workflow, not required for master (D-148).
  residual risk: none
