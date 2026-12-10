---
type: Task
id: IV-44
title: Split the full CORE-MATH check into resumable parts; size its jobs by CPU load
brief: a stopped run resumes from the parts not done; parts count only on the same source and pin
pri: LATER
state: closed
deps: []
source: session 2026-12-07c
created: 2026-12-07
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Make the full CORE-MATH check (`tools/coremath.py check`) robust to being stopped partway, and size its parallelism by how busy the CPU is.

Owner, 2026-12-07, verbatim: "We should break up core math into multiple parts for robustness against this kind of thing, and I guess if the CPU isn't busy we can parallelize (but right now we can't)"

## Context

Session 2026-12-07c: the full check (`--jobs 4`) was killed at the harness's 2-hour background limit at 8600 of 8993 chunks (17175691 inputs, 0 mismatches, 7181 s; 2930 s on 2026-10-08, the laptop was shared with other sessions). `check` has only `--jobs` and `--only`, no resume, so the whole run was lost and restarted from zero.

## Ideas (not decided)

- run it as parts (per function file, or per chunk range) whose results are recorded as they finish, so a stopped run resumes from the parts not yet done, and `status` counts a full check as every part clean on the same code and pin;
- pick the job count from current CPU load (idle cores) rather than a fixed `--jobs`.

## Traps

- a part's result counts only for the scalar-evaluator source and the CORE-MATH pin it ran on, like the run ledger's content ids.

## Read first

- `tools/coremath.py` (`check`, `status`)

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: coremath parts source id follows evaluator, harness, manifest; 15 tests, gate green
  residual risk: RISK-6
