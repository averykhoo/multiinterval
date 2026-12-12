---
type: Decision
id: D-129
title: 'Auto-merge Dependabot PRs when all tests pass, with a check that the right number of tests ran; push, turn on Pages, comment the rebases; RISK-17: CI always runs every step; RISK-18 goes to IV-54'
actor: owner
decided: 2026-12-12
decision_status: ACCEPTED
tasks: [IV-54, IV-55]
session: 2026-12-12b
body_sha: sha256:1ea58e40eecefadbe7c0106c7e7bec14c0992ef714396d4d4d93455225e9fca6
---

Owner, 2026-12-12 (session 2026-12-12b), answering the asks to push, turn on Pages and comment `@dependabot rebase` on PRs #1-#4:

"Okay to all and don't require GitHub interactions, just auto accept dependabot changes as long as all tests pass. It really doesn't affect the library itself right? So yeah just auto merge since if the tests break then I guess it wouldn't have merged. We should probably test that the correct number of tests ran though, just in case dependabot fails open someday

Okay to push and turn on pages, can you do that for me, and also do the comment for me

Risk 17 let's make always run all steps in ci, worst case we just fix and repush, and risk 18 okay we'll do iv54"
