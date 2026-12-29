---
type: Task
id: IV-123
title: 'Look at CORE-MATH again: are its newer worst cases worth moving the pin?'
brief: not before April 2027; keep one copy, delete the old release after a move
pri: LATER
state: open
deps: []
source: session 2026-12-29b
created: 2026-12-29
moved: 2026-12-29b
updated: 2026-12-29b
---

Not before April 2027 (D-186). Is a newer CORE-MATH worth moving to?

On 2026-12-28 its master (`441f0ee772d5`) was 283 commits past our pin `284b3b0`, and all 24 of our `.wc` files had
changed there; nobody has looked at how (new hard cases, or only format).

1. by hand, look at what changed in `src/binary64/<f>/<f>.wc` (https://gitlab.inria.fr/core-math/core-math).
2. if there are new cases worth having: move the pin. The removed `pin` command did it: `git show
   a184384:tools/coremath.py` (it writes the manifest and the archive for the release). Then `sample`, a full `check`.
3. the new archive goes on a release `coremath-<7 digits>`; delete the old release once `master` has the new pin (one
   copy is kept; deleting it needs the owner's word, and older commits then can't fetch their pin).

## Traps

- the site's "busy server" page comes with status 200; `pin` at `a184384` refuses it.

## Read first

- D-185, D-186

## Log
