# IV-113: release 2.3.0, the checks before the tag and the trials after it

FROZEN 2026-12-27 (session 2026-12-26e). Release code: `a28fc25` on `claude/intelligent-ritchie-rlqc0v` (IV-106,
IV-109).

* CI on `a28fc25`: `ci` 51976540360, `fuzz` x10 51976540343 (38411 passed, 0 failed, 1:56:53) and `macos` 51976540342,
  all green.
* sdist and wheel built from the tracked files: 27 modules, `py.typed`, licence, README, changelog and packaging
  files, nothing else. `pyright --verifytypes`: 98.8%, as before.
* CORE-MATH full check at `609c1ed` (the same code; 2026-12-27): 17959805 inputs, 3 directions, 0 mismatches, 2121 s
  at 4 jobs. gitlab.inria.fr answered "busy server" for over an hour, so the pinned files came from this repo's
  release `coremath-284b3b0` (owner's idea; a copy made from the laptop's cache), all 24 with the manifest's sha256.
  The tool does not know that copy yet.

## `master`'s red fuzz run (51967514907 at `a0ff6c6`, the 2.2.0 code)

`test_far_hull_ends.py::test_the_hull_against_mpfr[sin]`: `sin_rev(c, x)` for `c` the union of `(-1/2, 0)` and `(0.0,
1.0]` and `x = [-4.102918456915194e+16, -4.102918456914493e+16]`. The library leaves the high end open, in 2.2.0 and in
2.3.0, and so does a narrow `x`; the test wanted it closed. The test's oracle is wrong: sine's exact bound 1 replaces
the float end 1.0 of the all-float piece, and `_expected` then took that piece for one of a float and an exact end and
closed its end (IV-104's rule). The end's double is no solution (its sine is -0.994). `d09eff1` corrected that condition
(`True in finite and False in finite`): the same case fails with the test of `7bf8ed3` and passes from `d09eff1` on.

## published, and the installed trial (D-93)

* tag `v2.3.0` at `f5f6181` (pushed from the owner's desktop), `ci` green there (52040613924, 15 jobs; `macos` too);
  `publish` 52043681916 green; live on PyPI 2026-12-27.
* CPython 3.12.5 on linux, `multiinterval[test]==2.3.0` from the index; `tools/installed_trial.sh` with 3 workers:
  38234 passed, 1 skipped, 0 failed, 492 s.
* the wheel (272505 bytes) and sdist (310550 bytes) hold the files listed before the tag and nothing else; the wheel's
  modules are the tag's source; both sha256 are PyPI's. the envs are deleted.

## the fresh-user trial (a different agent; 3.12.5, compared with 2.2.0)

BROKEN 0. all 99 README doctests and every changelog example hold, and the upgrade note's workaround gives 2.2.0's
answer (286 calls that lost a point; one of them differs by an IV-106 closed end). new, both reproduced:

* N1, the changelog: the IV-109 note said calls without `x` "are as before", while IV-106 closes ends there too.
  reworded on the work branch after the tag; the published sdist keeps the old text.
* N2: `str` of a `DecoratedInterval` does not read back through `text_to_decorated_interval` (`[1, inf]_dac` becomes
  `[1, inf)_dac`; `[1, 2)_com` and `{}_trv` raise). the same in 2.2.0; `repr` and pickle do. on IV-110.

known already: IV-110 (its C2 to C6) and IV-111. not tried: the gmpy2 backend, `ieee1788` beyond the README, other
systems.
