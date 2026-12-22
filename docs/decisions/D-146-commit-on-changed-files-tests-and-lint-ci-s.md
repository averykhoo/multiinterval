---
type: Decision
id: D-146
title: Commit on changed files' tests and lint; CI's branch gate and fuzz clear master
actor: owner
decided: 2026-12-22
session: 2026-12-22a
decision_status: ACCEPTED
body_sha: sha256:00500ec6d800046ff5036129bde7410a63b91a815e7d67ed3e36cded7fc4521d
---

Owner, 2026-12-22 (session 2026-12-22a). Asked "Do you want me to change `CLAUDE.md` and `fuzz.yml` to work this way?", the owner answered: "Sure okay"

The way proposed (agent's words, following the owner's D-145):

- before a commit: only the tests for the files that changed, plus lint;
- on a branch push: CI runs the full gate, as it does now;
- fuzz: also started automatically on `claude/**` branches (before, only on `master` and PRs);
- before `master`: the branch's gate and fuzz must have passed, instead of the local fuzz run.

Told of the cost: a branch can have broken commits on it until CI catches them; `master` stays protected.
