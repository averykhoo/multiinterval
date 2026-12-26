---
type: Task
id: IV-103
title: '3.0: MultiInterval(1) == 1 is False while in, | and < take a number'
brief: 'breaking: 3.0 only, with the MultiInterval == OutwardMultiInterval question'
pri: SOMEDAY
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-26a
updated: 2026-12-26a
status: deprecated
closed: 2026-12-26a
---

Fable behaviour review item 7. == is structural by D-40.

## Traps

## Read first

D-40

## Log

- 2026-12-26a (claude-code/claude-opus-5-6): closed: Won't do: == compares sets, eq_pointwise compares values (D-174); the objections are in the log; a README note goes into 2.2.0
  residual risk: none
- 2026-12-26a (claude-code/claude-opus-5-6): Won't do (owner, D-174, 2026-12-26), 3.0 included. The objections, found with a prototype by a Fable agent (.scratch/2026-12-25-rules/report.md F): (1) equal values must share a hash, so 1, 1.0 and M(1) would be one dict key, and a memoised f(1.0) then f(M(1)) would return a number for a set; (2) M(0) == 0 would be True while bool(M(0)) is True and bool(0) False; (3) with bool, Decimal and complex == would not be transitive unless it delegates to the value; (4) a set is not a number: {1} == 1 is False, unlike Fraction, int and float, which spell one number; (5) after rounding a point can become a narrow interval, so the answer would flip silently; (6) M(1, 2) == 1 has no clean answer. eq_pointwise takes a number and is the way to ask; raising or warning from == would break x in [1, M(1)]. For it: <= and >= take numbers, so M(1) <= 1 and >= 1 are TRUE and == 1 False; mpmath's iv says True. Checked 2026-12-26: set, pandas 3.1.2 Interval, sympy 1.14 FiniteSet, portion 2.6.4, python-ranges 1.2.4 and shapely 2.2 all say False; pandas Series compares elementwise.
