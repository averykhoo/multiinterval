---
type: Story
id: S-1
title: Adopt a lint and static-check toolchain, run it in CI, push
actor: owner
story_status: live
goals: [G-6]
date: 2026-12-12
body_sha: sha256:cb7b3bca9435fab1441eb1fa998fe79b6955550d9974bd3f7645d851ecde1427
---

Owner, 2026-12-12, in chat, verbatim (two messages, the first answering a survey of the toolchain):

> Suggest useful lint we should use. Mypy is good but I'm curious about ty or pyrefly, leaning pyrefly as it feels more mature and supported
>
> Black and flake are for humans but maybe ruff or semgeep or sonar can do some static best practice checks? Idk what we can run for free and locally and with minimal effort that will help, suggest something
>
> And iirc there are no real deps so I don't think we need dependabot? Or do you mean like for the test libs and all

Then, after the suggestion (pyrefly trial beside mypy, pyright --verifytypes, ruff check with bug-finding rule sets, zizmor on the workflows; skip semgrep, sonar, ruff S; dependabot only for github-actions):

> Okay yes then adopt whatever you or fable thinks is useful then cleanup and commit it all and push so it runs in cicd and we can check it works. Then work on whatever is on the board that might be useful to test it out for reals
