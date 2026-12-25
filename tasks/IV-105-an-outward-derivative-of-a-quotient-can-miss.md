---
type: Task
id: IV-105
title: An outward derivative of a quotient can miss the true value where a MultiInterval variable meets an OutwardMultiInterval constant
brief: 'outward class only: the result must enclose; older than IV-99'
pri: NEXT
state: closed
deps: []
source: session 2026-12-23c
created: 2026-12-25
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

derivative(lambda x: OutwardMultiInterval(2.3322894908147522) / x, MultiInterval(1.4044386091364718)) is (-1.1824340713781925, -1.1824340713781922), without the true value: _quotient_rule squares a nearest v. The kind IV-99 repaired in ** (_in_class_of). Found by IV-99's checker, confirmed 2026-12-25.

## Traps

## Read first

multiinterval/autodiff.py _quotient_rule, _in_class_of

## Log

- 2026-12-23c (claude-code/claude-opus-5-6): closed: 29e968a, de2bbf1; independent check passed; ci, macos and fuzz x10 green at a6f0374
  residual risk: none
