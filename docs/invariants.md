# Residual-risk register

LIVING. Residual risks (FRAMEWORK P17, §7.4): each is a risk that was not reasonably practicable to
eliminate, with whom it affects, why it stays, the control that holds it and where it came from.
`task close` appends the residuals of a task's `## Design review`; edit an entry only when the
code changes. Ids are `RISK-n`, never reused.

## RISK-1: version is 2.0.0.dev0, must be bumped to the chosen rc before tagging or the tag check refuses

- **affects:** owner at tag time
- **why not eliminated:** release version is the owner's pick
- **control:** individual: publish.yml tag-vs-version check
- **from:** IV-3, session 2026-12-03c

## RISK-2: (retired 2026-12-08a: IV-45 ffe488d: rounded_pow gives up at a metered work budget with PrecisionLimitWarning, D-108) (3+2^-2M)^600 still stalls

- **affects:** callers raising near-integer bases to huge powers
- **why not eliminated:** the capped ziv and exact_pow(..., 1<<26) both give up before it finishes
- **control:** individual: tests/test_pown_huge.py pins the cases that do finish
- **from:** IV-5, session 2026-12-07a
- **retired:** session 2026-12-08a (claude-code/claude-opus-5-5): IV-45 ffe488d: rounded_pow gives up at a metered work budget with PrecisionLimitWarning, D-108; kept so its id is never reused

## RISK-3: the periodic residual's guard 42*(bits(d)+size)+2 rests on Mahler's bound alone; a guard factor of 30 still passes every test, so the tests cannot tell a too-small factor

- **affects:** callers of sin/cos/tan/cot/sec/csc at long exact arguments, only if the bound were wrong
- **why not eliminated:** the guard is unreachable on any real argument, so no input can exercise it
- **control:** individual: individual: the Mahler argument in elementary._residual's comment and docs/evidence/IV-46-wave3b-periodic-residual-2026-12-09.md
- **from:** IV-46, session 2026-12-08b

## RISK-4: scalar evaluator call path changed for log with a base

- **affects:** library users calling log with a base near 1
- **why not eliminated:** the precision bits are needed to answer near-1 arguments
- **control:** reduce: new scale-model and bracket tests, gate, gmpy2 gate before push, CORE-MATH full check offered to the owner
- **from:** IV-50, session 2026-12-10b

## RISK-5: M(2)**2**60 derivative [inf] beside value (MAX, inf) may surprise a user

- **affects:** callers of pow with huge integral exponents
- **why not eliminated:** D-28/ASK-1 reading says nearest gives [inf], ordinary nearest overflow; accepted as provisional agent call D-126 (owner has not reviewed it)
- **control:** reduce: none; the outward class gives (MAX, inf) for a certified derivative
- **from:** IV-16, session 2026-12-10b

## RISK-6: full coremath check not re-run after evaluator changes (IV-50, IV-48, IV-19)

- **affects:** the maintainer relying on stored parts
- **why not eliminated:** takes 2547 s, local only by owner rule
- **control:** individual: tools/coremath.py status lists stale files; owner decides the run
- **from:** IV-44, session 2026-12-10b

## RISK-7: ci_watch.sh's copy of fuzz.yml's paths-ignore is not tested for agreement with fuzz.yml

- **affects:** sessions watching a push
- **why not eliminated:** a cheap agreement test was left out of scope
- **control:** reduce: exit 3 names a wanted run that never appeared, and the watcher brief cross-checks gh run list
- **from:** IV-27, session 2026-12-10b

## RISK-8: a piece that warns and then raises loses its warning on the early-exit path, where the reference issues it first

- **affects:** callers of sin/cos/tan/cot/% on several pieces
- **why not eliminated:** found by the round-3 verifier, rare and the exception still propagates; accepted as provisional agent call D-125 (owner has not reviewed it)
- **control:** individual: none yet; noted in the close
- **from:** IV-47, session 2026-12-10b

## RISK-9: exp derivative loosened by under 1e-10 would pass the tightness test

- **affects:** maintainers of autodiff
- **why not eliminated:** the test tolerance is 1e-10 by design
- **control:** reduce: tests/test_autodiff.py::test_op_derivative_is_tight_at_a_point
- **from:** IV-17, session 2026-12-10b

## RISK-10: macOS stop trusts the PID alone, so a reused PID could be killed

- **affects:** a developer on macOS running tools/sabotage.py
- **why not eliminated:** developer tooling, nobody here runs macOS, a kill follows only an interrupted sabotage run
- **control:** individual: none; revisit if IV-26 puts macOS in CI
- **from:** IV-18, session 2026-12-11a

## RISK-11: an unchanged-src push trusts that origin/master's CI was green, unverified by the ledger

- **affects:** the pusher
- **why not eliminated:** a network and credential dependency in status adds a failure mode for a gap the push procedure covers
- **control:** collective: every push is watched to the end and step 4 re-checks at session start
- **from:** IV-11, session 2026-12-11a

## RISK-12: the random float-identity property alone misses a one-ulp nearest break in 60 examples; only the two pinned rows catch it for pow

- **affects:** maintainers changing ops.power rounding
- **why not eliminated:** hypothesis draws rarely hit a libm-misrounded corner
- **control:** individual: the pinned rows in test_float_identity_rounding_pow_is_correctly_rounded
- **from:** IV-56, session 2026-12-11a

## RISK-13: the rational-result branch of a float operand (functions.py closed and (...)) is not distinguished by the slow float tests: an equivalent mutant on sin/cos/tan/cot/sec/csc/pow/hypot

- **affects:** maintainers editing _Function.end
- **why not eliminated:** those functions never give a rational non-double result from doubles
- **control:** individual: add a sqrt or exp2 example to the non-slow float test
- **from:** IV-10, session 2026-12-11a

## RISK-14: no real installed env has run the new script end to end; only a fake site-packages harness

- **affects:** the 2.1.0 release
- **why not eliminated:** creating a conda env is the release step's, not this task's
- **control:** individual: the next release's installed trial (IV-54) runs it for real
- **from:** IV-52, session 2026-12-11a

## RISK-15: the identity check now forgives an exact end rounded inward by up to half an ulp

- **affects:** maintainers changing exact ends of ops
- **why not eliminated:** an all-exact pair's nearest double may coincide with an inward-rounded end
- **control:** collective: test_sound_exact catches it (2/2 in the verifier's sabotage)
- **from:** IV-58, session 2026-12-11a

## RISK-16: prepush on this laptop is unreliable under load from other sessions and the Everything indexer: 0xC0000142 child-process failures and timing bounds

- **affects:** every push
- **why not eliminated:** shared laptop at 100% CPU
- **control:** collective: run prepush detached with nothing else of this session's running; the owner can pause the indexer
- **from:** IV-53, session 2026-12-11a

## RISK-17: a skipped local tools/lint.sh run is caught only after push, and the lint extra's == pins go stale with no bot to bump them

- **affects:** the next session that pushes code
- **why not eliminated:** a lint verdict in tools/gate.py's ledger would stale on every edit; dependabot is scoped to github-actions by choice
- **control:** collective: ci.yml's lint job runs tools/lint.sh on every push; CLAUDE.md § lint asks for it before a commit
- **from:** IV-60, session 2026-12-12a

## RISK-18: the evaluator closure got annotations without the CORE-MATH full check

- **affects:** users of 2.1.0 if an annotation changed evaluation
- **why not eliminated:** the full check takes about 40 min by hand and is the owner's to call
- **control:** reduce: IV-54 runs it before 2.1.0 is tagged; the gate's vendored CORE-MATH sample and fuzz were green
- **from:** IV-37, session 2026-12-12a

## RISK-19: without CI_WATCH_BASE the pushed range is guessed (previous origin/master or sha^)

- **affects:** the session watching a multi-commit push
- **why not eliminated:** the script cannot know the push's base after the fact
- **control:** reduce: reduce: the 600 s grace exit 3 once runs exist; CI_WATCH_BASE can name it
- **from:** IV-59, session 2026-12-12b

## RISK-20: about 25 amended or retitled imported decisions await the owner's accept; D-1..D-30 actors not re-read first-hand

- **affects:** readers trusting imported decision statuses
- **why not eliminated:** accepting is the owner's
- **control:** reduce: reduce: listed in the 2026-12-12b close digest
- **from:** IV-23, session 2026-12-12b

## RISK-21: the range guess for the pushed commits may miss on an unusual history

- **affects:** sessions watching a push
- **why not eliminated:** CI_WATCH_BASE defaults to the previous origin/master, a guess
- **control:** reduce: CI_WATCH_BASE overrides it; RISK-19
- **from:** IV-59, session 2026-12-12b

## RISK-22: the % zero-typing call may not be what the owner wants

- **affects:** users mixing floats and Fractions in %
- **why not eliminated:** an owner call, recorded PROVISIONAL
- **control:** individual: D-134 raised in the close digest
- **from:** IV-62, session 2026-12-12b

## RISK-23: a nearest reverse op can still leave out a solution beside an end of x

- **affects:** users of the nearest class with x ending within a double of a solution
- **why not eliminated:** the full repair changes D-26
- **control:** reduce: IV-75 on the board; the outward class holds every solution
- **from:** IV-74, session 2026-12-22a

## RISK-24: some derivatives that overflow or underflow still come out wrong or empty with no warning (a constant to a power holding the variable, an infinite first derivative, some empty nested results)

- **affects:** users of nearest derivatives at huge or tiny values
- **why not eliminated:** a simple repair gives a silent wrong infinity instead; the real one follows every chain rule
- **control:** reduce: the derivative warnings of D-172 and the limits written in autodiff's docstring; OutwardMultiInterval holds the true value
- **from:** IV-98, session 2026-12-23c

## RISK-25: a solution at an int or Fraction closed end of x that rounds to a double just outside x can be missing where another part of the result is one double away

- **affects:** users of to-nearest reverse ops with an exact end of x
- **why not eliminated:** older than IV-109, 12 of about 3900 aimed cases; needs a rule for doubles x excludes
- **control:** individual: the guide says the result can hold it, not that it does
- **from:** IV-109, session 2026-12-26e
