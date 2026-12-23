---
type: Decision
id: D-148
title: macOS CI is its own workflow and is not required for master
actor: claude-code/claude-opus-5-6
decision_status: ACCEPTED
tasks: [IV-26]
decided: 2026-12-22
session: 2026-12-22a
body_sha: sha256:39bfcf20b5d45b4422bfff19acf790dd7e39eabc94aee37e85e5a8f1bb64eb66
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

macOS leaves `ci.yml` for its own workflow, `macos.yml` (pushes of `master` and `claude/**`, never a PR or a `dependabot/` branch), and is not required before `master`.

Why: GitHub cancels a job that got no runner within 15 minutes; on 2026-12-22 that was 3 of 6 macOS jobs. Inside `ci` it makes the run red with nothing wrong, which blocks a push to `master` and every Dependabot auto-merge. The job is still watched: a `failure` is a real failure and is fixed before `master`.

Measured the same day: Windows 9 to 11 minutes, macOS 7 to 8 when it gets a runner. Every library test passed on both from the first run; what failed was `tools/ci_watch.sh` and `tools/sabotage.py` (no `timeout`, no `/proc` on macOS) and a test of `ci_watch.sh` that hung on Windows. The agent's call.

## Amendments

- **2026-12-22a (claude-code/claude-opus-5-6):** the count above is 4 of 6, not 3 of 6: both jobs of the first run, one of the second, one of the third.
