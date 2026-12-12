# 2.1.0 fresh-user install trial (2026-12-13)

FROZEN 2026-12-13 (session 2026-12-12b): the D-93 installed trial of multiinterval 2.1.0 from PyPI; one failure, reproduced first-hand by the coordinator and filed as IV-69 (a regression from IV-62, to ship as 2.1.1). Old-code comparison: pre-IV-62 nearest gave the point [-0.3333333333333333] for Fraction(-1,3) % (-inf, -2.0].

- env multiinterval-pypi-trial, python 3.12 (did not pre-exist). pip install "multiinterval[test]==2.1.0": ok.
- pulled in: execnet 2.1.2, gmpy2 2.3.2, hypothesis 6.173.2, iniconfig, multiinterval 2.1.0, numpy 2.5.5, pandas 3.1.2, pluggy, pygments, pytest 9.2.0, pytest-xdist 3.9.0, python-dateutil 4.0.0, python-flint 0.9.0, sortedcontainers, tzdata, colorama
- __version__ == 2.1.0; __file__ = ...\envs\multiinterval-pypi-trial\Lib\site-packages\multiinterval\__init__.py (not the repo).
- contents: wheel 33 entries (28 .py + py.typed + 4 dist-info files incl LICENSE); sdist 43 entries (28 modules + py.typed, CHANGELOG, LICENSE, MANIFEST.in, PKG-INFO, README, pyproject, setup.cfg, 5 egg-info). No tasks, docs, record engine, notes or tests. Same shape as the 2.0.0 trial (docs/evidence/IV-8-publish-2.0.0-2026-12-10.md).
- suite: see below.
- suite (tools/installed_trial.sh, tests from v2.1.0): exit 1; 1 failed, 36141 passed, 2 skipped, 1 deselected, 1194.92 s. log: trial-2.1.0-suite.log
- FAILED tests/test_outward.py::test_nearest_lies_in_the_closure_of_outward[divmod]
  falsifying operands: (Fraction(-1,3), (Cut(-inf,ABOVE),Cut(-2.0,BELOW)), 0, 0), i.e. divmod(Fraction(-1,3), (-inf,-2]).
  nearest remainder = [-1/3, -0.3333333333333333]; outward remainder = (-0.33333333333333337, -1/3]; nearest's upper end
  -0.3333333333333333 lies past outward's upper end -1/3, so is_subset(nearest, closure(outward)) is False.
- first-hand repro: trial-2.1.0-divmod-repro.py, same output from the installed package AND from the v2.1.0 source tree (not an install artefact).
- class: reproduces on source, so NOT a trial artefact. Likely a test-oracle gap of the IV-62 kind (8787c16: "to nearest, an exact end beside a float end rounded past it"; the nearest-class end check allows it, this closure-of-outward check does not) rather than a wrong enclosure, but the remainder of an exactly known -1/3 gaining a rounded upper end is worth a verifier's look. Needs verifier: library vs oracle.
