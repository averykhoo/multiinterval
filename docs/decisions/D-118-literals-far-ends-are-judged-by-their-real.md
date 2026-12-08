---
type: Decision
id: D-118
title: 'Literals: far ends are judged by their real magnitude; far ends of different kinds are ordered by log bounds under a work budget, refused when it runs out; N1 exponents with leading zeros are read'
actor: claude-code/claude-opus-5-5
decision_status: PROVISIONAL
refs: [IV-46, D-117, D-116]
decided: 2026-12-08
session: 2026-12-08b
body_sha: sha256:ef2e77db78b3be806bd5f77c792071140843743b5574fe310668c022716fc2e7
---

Agent call (session 2026-12-08b), the fix round for the verifier's FAIL of D-117's build. An end is too long to build, and too big or too small for the doubles, by its real magnitude k (base**k <= |end| < base**(k+1), the mantissa's zeros and point counted; literals.py::_End.k, _floor_log), not by the written exponent. Two far ends in one base are ordered exactly. Far ends of different kinds (decimal, hex, p/q) are ordered by enclosures of their logs, doubling precision from 64 bits, metered with elementary._Work.cost against a private _ORDER_BUDGET = 1 << 32 (about 0.2-1.2 s, near 8192 bits); when it runs out the parse raises UndefinedOperationError (too close to order without building them). Long hex mantissas stay accepted as at HEAD (int(s, 16) has no digit limit); docs corrected. Exponents with leading zeros are now read (HEAD refused '[1e000...05]'): accepts more, refuses nothing HEAD accepted.
