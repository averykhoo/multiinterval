---
type: Decision
id: D-112
title: 'IV-45 ruling: the work budget is not a user setting in 2.0.0; a private constant, revisit in a 2.x after IV-46'
actor: owner asked
ruled_by: claude-fable-5-2
decision_status: ACCEPTED
refs: [IV-45, IV-46, D-111, D-109, D-110, D-108]
decided: 2026-12-08
session: 2026-12-08a
body_sha: sha256:b3751835464f66e1c853286f4b8289679b786c69113e29565219b69a153b6a5e
accepted_by: claude-code/claude-opus-5-5
covered_by: D-113
---

Owner, 2026-12-08 (D-111, verbatim): "let fable decide"

## Ruling

Ruled by claude-fable-5-2 (reader agent), 2026-12-08, full text below (copied from the ruling file).

# Fable ruling 2: does the work budget become a user setting? (D-111), 2026-12-08

Ruled by claude-fable-5-2 (reader agent). Nothing tracked was changed. Read: D-105..D-111, README `## stability`,
CHANGELOG `### stability`, `multiinterval/__init__.py`, `backend.py`, `elementary.py` (budget block, `_ziv`,
`rounded_pow`'s give-up), `errors.py::PrecisionLimitWarning`, and the tests that touch `_POWER_BUDGET`.

## Ruling

**(1) Yes in principle, but not in 2.0.0. The coordinator's view is accepted.** `_POWER_BUDGET` stays a private
constant. A setting is considered for a 2.x minor, no earlier than IV-46 (named functions) has landed, and only if
someone asks for it.

Why not now:

- **The unit is not ready to be promised.** A unit is `(k_log + k_exp + 12) * q * isqrt(q) + q*q//4`, calibrated on
  one laptop on one day. D-108 already lists two changes that would move it (skip ln 2 when its multiplier is 0; meter
  inside `_mul` if the estimate is off by 4x). Any value a user tuned would silently mean something else afterwards.
- **IV-46 will reshape the meter.** D-108 says the named kernels need a contextvar or thread-local accumulator rather
  than an argument. A budget setting should be designed with that meter, once, not before it and then again.
- **It would be the library's first setting.** There is no contextvar, no config module, no context manager in the
  public surface (grep: only `backend._use`, a test-only module global, documented as not thread safe). The one
  public knob is an environment variable read at import. The standing precedent is the opposite one:
  `EXACT_POWER_LIMIT` and `EXACT_RESULT_LIMIT` are "constants, not settings" (IV-33), stated in both stability texts.
  The first ambient setting sets the pattern for all later ones and makes results depend on ambient state; that is
  worth its own design, not a rider on IV-45.
- **Nobody has needed it.** Owner, D-109: "people probably won't hit this case anyway". Reaching the give-up needs
  exact operands of thousands to millions of bits.
- **The asymmetry is all one way.** Adding a name in 2.1 is additive and breaks nobody. A name in 2.0.0, even
  labelled provisional, has to be carried, tested on both backends and under threads, and explained.
- **Users are not stuck without it.** `warnings.simplefilter('error', PrecisionLimitWarning)` turns the give-up into
  an exception; `MULTIINTERVAL_BACKEND=gmpy2` returns the tight double for dyadic operands up to 2**20 bits.

What 2.0.0 lacks without it: a way to give up *sooner* than about 17 s (a solver loop that meets such a power pays
it on each call), and a way to wait longer for the tight double. Both are real, both are rare, and neither is made
worse by waiting.

**(2) Not now, so no API is fixed.** For whoever builds it later, the shape I would start from (a sketch, not a
decision):

- a context manager over a `contextvars.ContextVar`, so threads and asyncio tasks each see their own value and
  nothing leaks; no mutable module global, and no setter function;
- provisional on arrival, like the solver stack;
- the argument should not be raw units. Prefer something that survives a change of formula: a power-of-two step
  relative to the default (cost moves in steps of 6-10x per doubling anyway, so finer control is illusory), or raw
  units documented as "approximate, may be re-calibrated in any release";
- one setting for pow and IV-46's named functions, since D-108 puts the budget in `_ziv`;
- it governs the pure path only; under gmpy2 it has effect only where the pure path still decides (operands past
  2**20 bits or not dyadic). The docs must say so;
- validation: a positive `int`, `bool` refused; a value below one iteration's cost means "give up at once", which is
  legal; whether "no limit" is allowed (it brings the stall back) is a call for then;
- nothing caches a rounded power (`_inverse_enclosure_at` caches enclosures by precision, which stays correct under
  any budget), but any later result cache must key on the budget.

**(3) What the 2.0.0 text must say** (this is the part that matters now, because it is what gets frozen):

- **Stability sections (README and CHANGELOG):** add the budget to the "constants, not settings" sentence, and say
  what is and is not kept. Kept through 2.x: the name `PrecisionLimitWarning`, and its guarantee (a directed result is
  a valid bound at most one ulp looser than the tight one; a nearest result is within one ulp of the value). Not kept:
  the budget's value, its unit, and therefore *which* inputs warn and which of the two doubles they get. A 2.x may
  return the tight double, without the warning, where 2.0.0 gave up. Without this sentence a later formula
  improvement is arguably a breaking change; with it, it is not.
- **`PrecisionLimitWarning` docstring:** the figures "about 2**36 units, 17 s on one laptop" and "within about
  2**-8192" must read as today's values, not as contract (e.g. "currently"). It must not name `_POWER_BUDGET` as
  something to assign, and should say plainly that the budget is not a setting in this version.
- **The warning messages:** keep them free of numbers and of any promise of a setting. They are fine as built on
  that score. Worth adding the two things a user can do: make it an error with the warnings filter, or use the gmpy2
  backend. A loud warning with no remedy named is the main cost of having no setting.
- **`backend.py`'s docstring** names `elementary._POWER_BUDGET`; that is fine for an internal module's docstring, but
  the README should not point users at the private name.
- **Tests** monkeypatch `elementary._POWER_BUDGET` (`tests/test_pown_huge.py`, `tests/test_backend.py`). That works
  because `_ziv`'s meter reads it at call time. Keep it that way: unlike `EXACT_POWER_LIMIT`, nothing reads it at
  import. No change needed.

## Confidence, and what would change it

- not stable in 2.0.0: high.
- not provisional in 2.0.0 either: medium-high. A provisional contextvar manager would be defensible; I rule against
  it because IV-46 is about to change the meter under it and no one has asked.
- the later shape (relative steps over raw units): medium; it is a sketch.

I would change my mind if: (a) the owner or a user has a real workload that meets the give-up repeatedly, where 17 s
per call hurts: then ship a provisional context manager in 2.0.0, in relative steps; (b) IV-46 lands before 2.0.0 is
tagged and brings the contextvar meter with it: then the setting is nearly free and can ride along, provisional;
(c) the fuzz profile turns out to hit give-ups often enough that tests need a supported way to shrink the budget.

## Open calls

- whether the stability text should also reserve the right to change the *default* give-up time upward (a 2.x that
  spends longer before giving up). I read "the budget's value is not kept" as covering both directions; the owner may
  want an upper bound on how slow a give-up may become. Cost of leaving it open: none until someone raises the
  default.
