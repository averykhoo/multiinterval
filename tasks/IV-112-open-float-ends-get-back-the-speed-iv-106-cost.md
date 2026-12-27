---
type: Task
id: IV-112
title: 'Open float ends: get back the speed IV-106 cost (1.4 to 2.6 times slower)'
brief: 'owner: handled separately from 2.3.0; same results, flags included; 2 to 3.3 times slower alone'
pri: NOW
state: closed
deps: []
source: session 2026-12-26e
created: 2026-12-26
moved: 2026-12-27b
updated: 2026-12-27b
status: deprecated
closed: 2026-12-27b
---

Since IV-106, a to-nearest op on a set with open float ends decides whether each end closes, and pays for it. The
operation alone, new over old: `+ - * /` 2.0, elementary functions up to 2.9, `mul_rev`, `pow_rev1`, `pow_rev2` 3.1 to
3.3. Closed ends 1.08 to 1.21, `expand` 1.55. The table and an idea per op are in
docs/evidence/IV-106-build-2026-12-26.md, "for a follow-up: speed". The main waste is evaluating a value twice, once
to nearest and once directed.

Owner, 2026-12-26: "If speed isn't easily solvable make a task for it and we can handle that separately".

## Traps

Caching `elementary._enclose` as it is changes where a value is given up on: a hit charges no work. A change inside
`elementary` owes the CORE-MATH check.

## Read first

docs/evidence/IV-106-build-2026-12-26.md; multiinterval/functions.py, reverse.py `_close_solutions`

## Log

- 2026-12-26e (claude-code/claude-opus-5-6): IV-109 (D-176) adds a cost of its own, also for here: each end of x that a result reaches is asked about. Small calls 1 to 5 times as long; abs_rev over 2400 pieces 0.47 s (was 9 ms), pow_rev1 over 1000 Fraction pieces 2.0 s (was 23 ms), linear in the pieces. No safe cheap cut was found; table in docs/evidence/IV-109-build-2026-12-26.md.
- 2026-12-26e (claude-code/claude-opus-5-6): With the next code change, pin the sin_rev case that master's fuzz found at a0ff6c6 (test_far_hull_ends.py; inputs in docs/evidence/IV-113-release-2.3.0-2026-12-27.md).
- 2026-12-27b (claude-code/claude-opus-5-6): The sin_rev pin asked for above is in tests/test_far_hull_ends.py (IMAGE_END), added with IV-115.
- 2026-12-27b (claude-code/claude-opus-5-6): Asked whether to push IV-115 to master now or hold it for IV-112, the owner, 2026-12-27: "Let's not burden GitHub with so many fuzz runs for now, even if it's free, so push them together? Then again it is free and unlimited so I'll just let you or fable decide". Agent call: together, in one push to master, once the checks are clean and the branch ci and fuzz are green on that code. No release in this.
- 2026-12-27b (claude-code/claude-opus-5-6): closed: Built in 66d8dd0 and 25dc7ac: open float ends take 30 to 60% less time than in 2.3.0 in the forward ops, the reverse ops about a fifth to a third less; same results. Evidence: docs/evidence/IV-112-build-2026-12-27.md. fuzz x10 52064179553 and macos 52064179556 green on 25dc7ac, ci 52064439677 green on 4a58ba2 (the same code). On master since 2026-12-27.
  residual risk: none
