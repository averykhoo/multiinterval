---
charter_status: confirmed
---
# Charter

LIVING. About a page, from the owner (FRAMEWORK §3.1): the goals, the anti-goals, and the mandates. It
is replaced only with the owner's confirmation. A story's `goals:` field names the goal ids
below, so give every goal one (`G-1`, `G-2`, ...) and never renumber them.

Filled 2026-11-30 (IV-25) from Fable's review of a draft, which the owner took whole in D-88, with one
change: no required runtime dependency is a mandate, not an anti-goal. Confirmed by the owner on
2026-12-02 (D-89). Words in double quotes with a D-n after them are the owner's, verbatim from that
record; everything else is the agent's wording of the cited record, not the owner's words.

**Purpose.** `multiinterval` computes with finite unions of intervals and answers with exactly the set of
values attained: exact wherever the value is known exactly ("let's prioritize precision where it's
possible", D-32; only with "no ulp contamination", D-32), correctly rounded where it is a float, with no
libm so the same on every platform by design, and, in the outward class, always an enclosure. It is
built for its own sake ("I have zero users and this is a yak shaving pet project", D-17), not for users
it does not have.

## Goals

In priority order: soundness (G-2) sits above precision (G-3), as D-32's no-ulp-contamination rule
makes precision yield to it.

| Id | Goal | Source |
|---|---|---|
| G-1 | A result is exactly the set of values attained: an end is closed iff attained, `-inf` and `inf` are points, a box that is an indeterminate point is empty, and pieces split rather than hull. | guide "values", "arithmetic"; D-40 (cuts, applicator; surviving subsections); D-7 |
| G-2 | `OutwardMultiInterval` always encloses the exact result, in the tightest float enclosure, and an end that rounding moved is open; never a non-enclosing answer for speed or tightness. | guide "rounding"; D-27; D-40 (applicator, surviving) |
| G-3 | Precision first: int and Fraction are never rounded; what is known exactly is an exact end, and only then (no ulp contamination); the type of an end says where its value came from. | D-29, D-31, D-32, D-35 |
| G-4 | Floats are correctly rounded by the library's own evaluator, no libm, so the same doubles on every platform by design, checked against an independent oracle (python-flint) and CORE-MATH's hard cases. The suite runs on Windows (local gate) and Linux (CI) only; wider CI is IV-26. | guide "functions", "powers"; D-14; D-28; D-88; CLAUDE.md § CORE-MATH |
| G-5 | IEEE 1788 conformance through a test adapter and a thin layer, every departure deliberate and tabled; 1788 is never a mode on `MultiInterval`. | D-40 (1788 adapter, surviving); D-27; the guide's departures table |
| G-6 | A pet project done right, released as `multiinterval` on PyPI when everything is done; no adoption goal. | D-17, D-64 (H1), D-85, D-36 |

**Audience.** The owner, and anyone who wants set arithmetic that is exact or provably enclosing; there
is no user base to serve (D-17).

**Done, for 2.0.0.** IV-1, IV-2 and IV-3 closed; the CORE-MATH full check clean on the shipped
evaluator (last clean at `7dd2c0d`, 2026-10-08); the pending publisher registered on PyPI; the tag
`v2.0.0` babysat through the upload (IV-8, D-36, D-64 H1).

## Anti-goals

- The text parser never grows a grammar of its own: a number is what python reads, and items are
  separated explicitly, never by white space alone (D-86: "each number should be something python can
  parse, split by a character that's not a valid part of the number"; the string syntax is kept, though
  "we could totally just not allow parsing strings and be strict about creation").
- Not a range solver or symbolic engine: an expression is evaluated one operation at a time, so
  `x * x` on `[-1, 1]` is `[-1, 1]` and `x * (1 - x)` on `[0, 1]` is `[0, 1]` (D-35: "i don't think we
  can fully generalize this across arbitrary functions").
- The outward class never trades enclosure for speed or tightness, and the nearest class
  (`MultiInterval`, which rounds a float result to nearest) never presents itself as enclosing
  (guide "rounding"; D-27; D-40's applicator subsection calls v1's epsilon propagation "UNSOUND, not
  just inelegant", the record's words).
- Never a mode or flag that changes what existing objects mean: "flags change what existing objects
  mean; wrapper types add meanings", so conformance is "a thin wrapper class ..., never a mode on
  MultiInterval" (D-40, 1788 adapter subsection, surviving; the record's words, its actor unrecorded).
- Never a result that depends on the platform's libm or on which backend is installed (guide
  "functions": the pure-python evaluator; D-72: the backend is bit-identical where it answers, else it
  declines).

## Mandates

- No required runtime dependency: `pyproject.toml` declares no `dependencies`, and numpy, pandas and
  gmpy2 stay optional extras. Not a goal and not an anti-goal; the owner, 2026-11-30 (D-88): "it is
  something we've been trying to keep to because it's a hassle otherwise, and pure python libraries are
  more widely usable regardless of platform".
- The fuzz runs "fully autonomously or not at all" (owner, 2026-09-29): on every push to `master` and
  locally before it, watched to the end (CLAUDE.md § push; D-76).
- A push needs the owner's go, and a babysitter watches its CI runs to the end (CLAUDE.md § push,
  steps 2-3; contract § Rules). The gate and push procedure, xdist workers included (D-34), is
  CLAUDE.md § gate and § push.
- Docs skip the fuzz: a push that changed only markdown or `references/` runs no fuzz (owner,
  2026-09-30; CLAUDE.md § push, step 1).
- The CORE-MATH full check is manual and local only, never in CI or prepush; at the end of a session
  that changed the scalar evaluator, ask the owner whether to run it (owner, 2026-10-02; CLAUDE.md §
  CORE-MATH).
- The pure path is the reference: a backend only picks the double, bit-identical where it answers and
  declining elsewhere, and never changes code paths unasked; CI runs the whole suite on the forced
  gmpy2 backend (D-72; D-24 Q16(e), owner 2026-10-03).
- Python 3.12.5 or later (owner, 2026-09-28: D-25, D-73; the `.5` 2026-12-22, IV-70).
- MIT licence, publishing by tag push through trusted publishing, a CHANGELOG from 2.0.0 (owner,
  2026-10-08, "okay mit": D-36).
- 2.0.0 is released when everything is fully done, with no hurry (owner, 2026-09-26: D-64 H1, the
  record's wording; D-17).
- The package is `multiinterval`, one spelling for `pip install` and `import` (owner, 2026-10-05: D-85).
- The independent oracle for the elementary functions is python-flint (owner, 2026-09-25: D-14).
