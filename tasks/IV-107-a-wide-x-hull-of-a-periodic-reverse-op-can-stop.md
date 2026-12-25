---
type: Task
id: IV-107
title: A wide-x hull of a periodic reverse op can stop one double short of the union's open end
brief: no double is lost; older than IV-104
pri: SOMEDAY
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-23c
updated: 2026-12-23c
---

Found by IV-104's verifier, one mismatch in about 1800 random far cases, the same with and without IV-104. sin_rev, c = (0.197 exact, 1.0725543356654108), both ends open, x = [2.3070005437056216e+16, 2.307000543705656e+16]: the union of the branches ends at 2.3070005437056560e+16) and the hull at 2.3070005437056556e+16]. The two hold the same doubles.

## Traps

## Read first
multiinterval/reverse.py _periodic_hull, _leap

## Log
