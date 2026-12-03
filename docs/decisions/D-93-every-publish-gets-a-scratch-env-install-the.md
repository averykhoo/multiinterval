---
type: Decision
id: D-93
title: Every publish gets a scratch-env install, the full suite, and a contents check
actor: owner
decided: 2026-12-03
session: 2026-12-03c
decision_status: ACCEPTED
body_sha: sha256:7e663a4a3106b16148e76a410100dba7c4239d78650edf5421531b0ac82c385b
---

Owner, 2026-12-03, verbatim, while the 2.0.0rc1 release was being prepared:

"on every deploy and publish, use a scratch env, install it and run all tests. then clean up the scratch env. this ensures we didn't miss publishing anything. also poke around the installed package to check we didn't publish any scratch files it doesn't need, e.g., the tasks in here, the context engine, random notes in md files, etc"
