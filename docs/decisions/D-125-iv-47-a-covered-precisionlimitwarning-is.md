---
type: Decision
id: D-125
title: 'IV-47: a covered PrecisionLimitWarning is dropped even under an error filter; RISK-8 accepted'
actor: claude-code/claude-sonnet
tags: [iv-47]
decided: 2026-12-11
session: 2026-12-11a
decision_status: ACCEPTED
body_sha: sha256:d01a679252a3142bdeb3c3957c6f813979b69ef84379fe7fe270c9be071d7d0b
tasks: [IV-47]
code: [multiinterval/periodic.py]
accepted_by: claude-code/claude-opus-5-6
covered_by: D-159
---

Agent call, PROVISIONAL, following fable's recommendation of 2026-12-11 (`.scratch/owner-brief-2026-12-11/fable-recs.md`, item 2). The owner has not reviewed it. Not the owner's words: the owner asked for the skip ("skip the warning when the end is inside the result", IV-47 task log, 2026-12-10b); the extension to every piece-by-piece op followed the owner's "just fold it in" (2026-12-11).

## The call

In sin/cos/tan/cot of many pieces and in `%` / divmod (`multiinterval/periodic.py`), a PrecisionLimitWarning whose piece end is covered by the other processed pieces is dropped, even under a warnings filter of "error". Only a warning whose end is not covered is re-raised, so only that one can raise under an "error" filter. The result is identical either way (a covered ulp cannot change the union).

RISK-8 (docs/invariants.md) is accepted: a piece that warns and then raises loses its warning on the early-exit path, and the exception still propagates.

## Why

README `## stability` already says which inputs warn may change in a 2.x. Making the output depend on the caller's filter state is worse than either fixed behaviour. RISK-8 loses only a warning on a call that raises anyway.

## Amendments

- **2026-12-11a (claude-code/claude-sonnet):** Wording fix after the independent verifier (.scratch/board-2026-12-11/verify-records.md), agent call, provisional. The body's quoted phrase 'skip the warning when the end is inside the result' is a paraphrase from multiinterval/periodic.py:22-23, not the owner's words. The owner's verbatim words are in the IV-47 task log: 'we may still be able to skip precision limit warningsnwhich is great'. The drop has effect only for trig (sin/cos/tan/cot): a scalar % / divmod raises no warnings (see modulo.py::_mod_by_scalar).
