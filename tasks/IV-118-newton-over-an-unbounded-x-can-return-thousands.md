---
type: Task
id: IV-118
title: newton over an unbounded X can return thousands of unproved roots where f overflows
brief: 'before 2.4.0 (owner): drop slivers beside a proved zero, unite abutting unproved pieces; design what is returned'
pri: NEXT
state: closed
deps: []
source: session 2026-12-27d
created: 2026-12-27
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

newton(lambda t: t.exp() - 3*t, MultiInterval(-inf, inf)) returns 4997 roots in 9 s: the two real ones proved (0.619, 1.512), the rest unproved boxes from about 9.55e307 to inf, where f is inf - inf, plus a StepLimitWarning (2026-12-27, found by the IV-117 newcomer trial). The guide advises a bounded X. Idea: unite abutting unproved boxes, or stop splitting where f gives no information.

## Traps

## Read first

## Log

- 2026-12-27d (claude-code/claude-opus-5-6): closed: newton tidies and proves its leftovers (D-181); on master at bbfe4f3, ci and fuzz green, checked by a second agent
  residual risk: none
