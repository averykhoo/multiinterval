# IV-116: release 2.4.0, the checks before the tag and the trials after it

ACTIVE-PLAN for IV-116 (session 2026-12-27d).

Holds IV-115 (D-177), IV-112 and IV-110 (D-178). Owner, asked to push IV-110 to `master` and prepare 2.4.0: "Okay"
(ASK-21). The tag waits for the owner's go.

* before the version bump, the same library code: `20b9576` on `master` (2026-12-27); on the branch `ci` 52087764671
  and `fuzz` x10 52087729579 green, `macos` 52087729584: 3.14 green, 3.12 got no runner (D-148).
* sdist and wheel of 2.4.0 built from the tracked files: 27 modules, `py.typed`, licence, README, changelog and
  packaging files, nothing else; `twine check` passed on both.
* CORE-MATH: the full check at `25dc7ac` (17959805 inputs, 0 mismatches) still holds: the scalar evaluator changed
  only in docstrings since.
* `pyright --verifytypes` on the installed wheel: 98.8%, as before.
