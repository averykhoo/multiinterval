---
type: Decision
id: D-91
title: The GitHub repo is renamed to multiinterval, before the release work
actor: owner
decided: 2026-12-03
session: 2026-12-03a
decision_status: ACCEPTED
body_sha: sha256:5af3ce797076757207bb2362d3678c6b50a03fdb89117071046a152b75114867
---

Owner, 2026-12-03, verbatim, on renaming the GitHub repo to match the package name `multiinterval` (D-85) before the release work (IV-3, IV-8):

"Should I rename my project on GitHub first to make it match"

then, after the agent advised renaming before IV-3 writes the project URLs and before the PyPI pending publisher is registered:

"Can you use my token and do that for me"

Done 2026-12-03: `averykhoo/intervals` renamed to `averykhoo/multiinterval` (GitHub redirects the old URL); `origin` set to `https://github.com/averykhoo/multiinterval.git`. The local folder stays `intervals` (the conda env and the engine env are tied to it).
