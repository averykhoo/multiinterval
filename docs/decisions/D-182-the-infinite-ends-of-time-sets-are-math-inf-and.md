---
type: Decision
id: D-182
title: the infinite ends of time sets are math.inf and -math.inf; NEG_INF and POS_INF are deprecated
actor: owner
decided: 2026-12-28
session: 2026-12-27d
decision_status: ACCEPTED
body_sha: sha256:69d3f9a73236d4da48ca1a72a723ee3dd26f61583bb12eb19a2c20094275f57b
---

Owner, on being told that `multiinterval.POS_INF` looks like ordinary infinity but is only for the time sets, so that
`MultiInterval(1, POS_INF)` raises, and that a task after 2.4.0 was planned: *"The pos inf thing is a bit too much to
keep, let's refactor that one"*

How it is done is the agent's call: an infinite end of a time set is written `math.inf` or `-math.inf`; its read-out is a
float equal to those that also orders against every time type (`_InfiniteEnd`), since a plain float does not. `NEG_INF`
and `POS_INF` leave `__all__` and are read with a DeprecationWarning, for old code and old pickles. This replaces
D-84 (a) and the two sentinels of D-80. It goes into 2.4.0, not yet published.
