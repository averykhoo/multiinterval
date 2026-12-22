---
type: Decision
id: D-143
title: Require python 3.12.5 or later, and say why in the README (IV-70)
actor: owner
tasks: [IV-70]
decided: 2026-12-22
session: 2026-12-22a
decision_status: ACCEPTED
body_sha: sha256:846c3901130260c4dc080494a19a5364c4009dbcdf10531003a480e0ed4d300f
---

Asked (session 2026-12-22a) "should I raise the minimum Python version to 3.12.5 in `pyproject.toml`?" (IV-70: `Fraction ** interval` rounds the base on CPython 3.12.0 to 3.12.4), the owner answered, 2026-12-22:

"Sure, and state the reason for the pin in readme, in case someone manages to force a python downgrade somehow for weird legacy compat reasons at least they'll know to expect the math may be a little off"
