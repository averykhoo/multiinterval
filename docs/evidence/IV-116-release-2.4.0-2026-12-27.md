# IV-116: release 2.4.0, the checks before the tag and the trials after it

FROZEN 2026-12-29 (session 2026-12-27d): IV-116, IV-115, IV-112, IV-110, ASK-21 closed; below, the
plan as it stood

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
* `master`'s own runs at `20b9576`: `ci` 52127375778 and `fuzz` 52127375899 green.
* with the new guide (IV-117), `ci` 52134726779 at `f7c0597` green; `fuzz` 52134650264 at `f0df4ad` red: 38448 passed,
  1 failed, a wrong test oracle.

## the red fuzz run

`test_far_hull_ends.py::test_the_hull_against_mpfr[sin]`: `sin_rev(c, x)` for `c` the union of `(-1/2, 0)` and `(0.0,
1.0]` and `x` from the float -1.1307821214581662e+74 to an int equal to the float -1.130782121458166e+74. 2.3.0 gives the
same answer. Value and flag agreed; the library's upper end is the int, the test wanted the float. The library is right:
a later branch's float solution rounds onto `x`'s exact end, and an end reached by an exact and a float value of one
number is exact (D-31). The oracle's intersection had the int, but its step that closes the end used its own float
copy. Corrected in the test, the case pinned (`NEXT_CLOSES_EXACT`): the old oracle fails it, the new one passes it and
still catches a result with the float. 4947 random cases of this shape (4 seeds, exact ends equal to doubles): 0
differences.

## the second red fuzz run: a library bug (IV-119)

`fuzz` 52148170808 at `e53e2fe`: 38449 passed, 1 failed (`ci` 52148170805 green). `test_nested_derivatives.py::
test_a_nested_derivative_encloses`: `AttributeError: 'DecoratedInterval' object has no attribute '_value'`, from
`autodiff._with_slope.part`, which took `du` for a Dual whenever `x` is one. In a third derivative `du` can be a plain
number's set (the 2 of `w + w`). It needs a set as the exponent and a power that leaves the doubles. The same in 2.3.0.
Corrected there: `du` is used as it is where it is no Dual. Against the closed form in arb, random `x`, exponents and
sums, both of `derivative` and `gradient`, points and intervals, bare and decorated: the old code raised on 295 of 1814,
the new on 0 of 5080, all of which enclose the true value. Pinned: the fuzz's case and
`test_a_third_derivative_of_a_far_power` (7 failures with the old code).

## green at `f215273`, not published

`f215273`: `ci` 52163327341 and `fuzz` 52163327354 green on the work branch, then `master` moved from `20b9576` to it
(ASK-21). The sdist and wheel built from its tracked files pass `twine check` and hold only the package, its licence,
README, changelog and metadata. Extra local fuzz (x10) of the derivative and reverse test files: 853 passed. `master`'s
own runs: `ci` 52173954315, `fuzz` 52173954269. both green. Held back there for IV-118 (D-180).

## with the newton work (IV-118)

`bbfe4f3`: `ci` 52209715340 and `fuzz` x10 52209715366 green on the work branch, then `master` moved to it from `f215273`
(D-181). `master`'s own runs: `ci` 52221742183, `fuzz` 52221742042. The sdist and wheel built from its tracked files
pass `twine check` and hold only the package, its licence, README, changelog, packaging files and metadata. The checks
of the new proofs: `docs/evidence/IV-118-newton-leftovers-2026-12-28.md`. The tag `v2.4.0` waits for the owner's go.

## with `math.inf` for the time sets' ends (IV-121, D-182)

`0dc03c7`: `ci` 52296185051 and `fuzz` x10 52296185017 green on the work branch, then `master` moved to it with these
records on top. `pyright --verifytypes` on the package installed from its tracked files: 99.2% (98.8% before). The
owner left the go to the agent: D-183.

`master` at `fa37b48`: `ci` 52319700009, `fuzz` 52319699983 and `docs` 52319700146 green. The packages built from its
tracked files pass `twine check`; the wheel's sha256 starts `39b407ef`, the sdist's `96a706cd`. The tag goes on
`fa37b48`. The desktop session "Interval helper", asked to push it, wants the owner's own word first (2026-12-28).
Then: confirm the publish run and PyPI, the installed trial (D-93), the fresh-user trial, close IV-116.

## published, and the installed trial (D-93)

* tag `v2.4.0` at `fa37b48`, pushed from the owner's desktop on their word (D-184); `publish` 52415411499 green; live on
  PyPI 2026-12-29 00:16 UTC (the changelog says 2026-12-28).
* CPython 3.12.5 on linux, `multiinterval[test]==2.4.0` from the index, `tools/installed_trial.sh` with 3 workers, all
  its default targets: 38358 passed, 1 skipped, 0 failed, 470 s.
* the wheel (270489 bytes) and the sdist (279311 bytes) hold the files listed before the tag and nothing else; the
  modules of both are the tag's source; both sha256 are PyPI's. the envs are deleted.

## the fresh-user trial (a different agent; 3.12.5, compared with 2.3.0)

BROKEN 0. all doctests of the README, the guide, `llms-full.txt` and `help()` hold, and so does every 2.4.0 changelog
claim it checked. 253 random polynomials: no lost zero, no false proof. 400 rounds of outward enclosure: no miss.
CONFUSING 3, all on IV-122: nine dead links inside the published API page (`.stopped_early` among them), and two error
messages (one names the private `_InfiniteEnd`, one does not hint at `t.cos()`). not tried: the gmpy2 backend, other
systems, the decorated layer beyond its doctests, broad `solve` fuzzing.
