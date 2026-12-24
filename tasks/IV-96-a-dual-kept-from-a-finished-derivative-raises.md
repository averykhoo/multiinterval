---
type: Task
id: IV-96
title: A Dual kept from a finished derivative raises in a later one, not a silent constant
pri: NOW
state: open
deps: []
source: session 2026-12-23c
created: 2026-12-24
moved: 2026-12-23c
updated: 2026-12-23c
---

A `Dual` kept from a derivative that is over raises `NestedDerivativeError` where it meets a running derivative (D-168; before 2.2.0). On master it is a silent constant: a hand cache keyed by `x.value` gives the derivative of x**3 at 3 as [27], then [0]; 2.1.1 gave [27] twice.

## Traps

A Dual made by hand outside (`Dual.variable(5)`) stays a constant. `lru_cache` functions, results of finished inner derivatives, own chain rules and un-nested results stay right. README sentence on a cache shared by the two classes; docs lines on lru_cache across runs and on processes started inside a derivative. No warning for `x.value` now.

## Read first

D-166; `.scratch/2026-12-23c/fable3.md`; multiinterval/autodiff.py

## Log
