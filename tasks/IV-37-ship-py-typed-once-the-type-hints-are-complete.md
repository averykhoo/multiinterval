---
type: Task
id: IV-37
title: Ship py.typed once the type hints are complete
brief: hints partial (126/172 defs in multi_interval.py, 72/159 in time_interval.py); additive in 2.x
pri: LATER
state: closed
deps: []
source: session 2026-12-03f
created: 2026-12-03
moved: 2026-12-12a
updated: 2026-12-12a
status: deprecated
closed: 2026-12-12a
---

Ship py.typed once the type hints are complete.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-03f (claude-code/claude-opus-5-5): From fable's 2.0 surface review, references/v2-surface-review-2026-12-03.md (2026-12-03e). Filed on the owner's go; not started.
- 2026-12-10b (claude-code/claude-sonnet-5-5): Committed 1808425: all defs annotated, py.typed shipped (package-data), [tool.mypy] section, tests/test_typed.py guard (sabotaged 3 ways). Gate green (itf 27878, rest 8295). Left for owner: release as 2.1 + CHANGELOG wording; whether CI runs mypy and how strict (96 mypy errors remain, no ignores); how loose operand types are (Any vs unions); CORE-MATH full check question (evaluator closure touched, annotations only). Notes: .scratch/backlog-2026-12-10/build-IV-37.md
- 2026-12-11a (claude-code/claude-opus-5-5): 2026-12-11a: mypy multiinterval 98 -> 0 (mypy 2.4.1 from a throwaway --target, not envs/intervals); built in a worktree, verified runtime-neutral by an independent verifier (.scratch/board-2026-12-11/verify-IV-37.md: every non-annotation change read, 3932 targeted tests, mypy config sabotage-checked red), cherry-picked to master as 82fd160, 7624f1f, 317f898. [tool.mypy] gains disallow_untyped_defs and warn_unused_ignores; 19 ignores, each with a code and a reason. Still the owner's: (1) whether CI runs mypy (one job: pin mypy, python -m mypy); (2) the public reverse functions declare -> MultiInterval but return DecoratedInterval for decorated input (older than this work; needs overloads or a Union); (3) the CORE-MATH check (evaluator closure touched, annotations only). Agent calls PROVISIONAL per fable-recs 2026-12-11: Any for by-value operands (D-71), not --strict.
- 2026-12-12a (claude-code/claude-opus-5-5): fe4718a: IV-37: log the mypy work, its verification and the owner's open halves
- 2026-12-12a (claude-code/claude-opus-5-5): 290b69f, 676d0eb, 24998fc (pushed 24998fc): owner half (2) done as an agent call, PROVISIONAL (owner delegated board work, S-1): the 10 public reverse functions get @overload stubs (a DecoratedInterval operand -> DecoratedInterval, else MultiInterval), runtime unchanged; public constants annotated, pyright --verifytypes 81.6% -> 98.8% (5 left: __eq__/__hash__ aliases in time_interval.py); pyrefly baseline 25 -> 9; tests/typing_probe_reverse.py assert_types every overload, read by mypy and pyrefly in tools/lint.sh (sabotage: a wrong stub -> lint exit 1). Half (1) settled by IV-60 (mypy runs in CI). Verified independently: .scratch/iv37/verify.md (no runtime change by signature dump, 1045 tests, 93 doctests). Still the owner's: half (3) CORE-MATH full check (annotations only in the evaluator closure).
- 2026-12-12a (claude-code/claude-opus-5-5): closed: IV-37: close; py.typed shipped, mypy in CI (IV-60), reverse overloads (agent call, PROVISIONAL), verifytypes 98.8%
  residual risk: RISK-18
