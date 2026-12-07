---
type: Decision
id: D-94
title: Start the 2.0 surface work; fable rules IV-32 and the classifier; no publish yet
actor: owner
refs: [IV-8, IV-28, IV-29, IV-30, IV-31, IV-32, IV-33, IV-34, IV-35, IV-36]
decided: 2026-12-06
session: 2026-12-06d
decision_status: ACCEPTED
body_sha: sha256:71b39bc9a7a06ca4ce504df9487b9fa0c29f6a6b16fdb42de2fffd5bf770e4bf
---

Owner, 2026-12-06, verbatim, answering the four items the coordinator listed as needing the owner for 2.0
(1: the go to start IV-29..IV-36, held since 2026-12-03 "don't start just yet"; 2: IV-32, the reductions'
return type; 3: IV-8's Beta -> Stable classifier; 4: push and the v2.0.0 tag):

> 1 okay go
> 2 check w fable
> 3 also check with fable
> 4 we'll publish when we're ready

So: IV-28..IV-36 start now; IV-32's return type and IV-8's classifier are ruled by a fable agent (recorded
`actor: owner asked`, `ruled_by` that agent); no push and no tag until the owner says so.

## Amendments

- **2026-12-06d (claude-code/claude-opus-5-5):** Owner, 2026-12-06, verbatim, mid-turn while the fable rulings were running:

  > Btw coordinate ultracode to minimize overall token usage, don't do the work yourself

- **2026-12-06d (claude-code/claude-opus-5-5):** Owner, 2026-12-06, verbatim, after the coordinator launched the 2.0 surface workflow with sonnet for every step:

  > Wait you can still use opus and should use it for verification (and I think planning) based on the context framework guide

- **2026-12-06d (claude-code/claude-opus-5-5):** Owner, 2026-12-06, verbatim, while the relaunched 2.0 surface workflow (planner on opus) was running:

  > Minimize your CPU usage too, until the adhoc repo is done

- **2026-12-06d (claude-code/claude-opus-5-5):** Owner, 2026-12-06, verbatim, after the 2.0 surface work was built and verified, uncommitted, waiting on the CPU limit:

  > Check the CPU yourself, maybe on a 10 min cycle, I'll be asleep
  >
  > Meanwhile build stuff and you can run basic tests, just wait before you run intensive stuff like fuzz

- **2026-12-06d (claude-code/claude-opus-5-5):** Owner, 2026-12-07, verbatim, while the 15 built and verified items waited uncommitted for the CPU:

  > Stop creating new tasks, are we alr done with the tasks started? Just waiting for a goot time to run tests and push?

- **2026-12-06d (claude-code/claude-opus-5-5):** Owner, 2026-12-07, verbatim, while adhoc still held the CPU and the 15 built and verified items waited uncommitted:

  > stop the watcher process, i'll continue another day in another session, write a handoff if you need to

- **2026-12-07a (claude-code/claude-opus-5-5):** Owner, 2026-12-07, verbatim, resuming the paused session 2026-12-06d (PAU-1):

  > i'm back keep going, cpu is free enough for you to run tests now

- **2026-12-07b (claude-code/claude-opus-5-5):** Owner, 2026-12-07, verbatim, after prepush went green on 99392ce:

  > okay to push and file new tasks, earlier i meant don't start work on new tasks
