---
type: Decision
id: D-88
title: "Charter and criteria: take all of Fable's recommendations; no-runtime-deps is a practice, not an anti-goal; wider CI is welcome if free"
actor: owner
refs: [D-64]
decided: 2026-11-30
session: 2026-11-30d
decision_status: ACCEPTED
body_sha: sha256:a720ee272ca3f9767630126e070ec9752e9ac518b23fe9aa666729ea2d52f032
---

Owner, 2026-11-30, on the charter/criteria draft (`.scratch/charter-criteria/suggestions.md`) and Fable's review of it (`.scratch/charter-criteria/fable-review.md`), verbatim:

"Okay to all fables recommendations, maybe let's skip the no runtime deps since that's not one of my main goals, it just makes it much easier to develop code, fable is right that's not a clear anti goals, but it is something we've been trying to keep to because it's a hassle otherwise, and pure python libraries are more widely usable regardless of platform

As for ci on only one platform, we can add more, if it doesn't cost anything (public project) and add more python versions too, and even try arm systems, but I don't see that as hugely important feature since I'm reasonably certain math works the same in python  across systems - famous last words but i do think it shouldn't diverge too far"
