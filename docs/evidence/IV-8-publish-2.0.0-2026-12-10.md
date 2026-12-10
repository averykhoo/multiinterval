# IV-8: 2.0.0 published, checked and trialled (2026-12-10)

FROZEN 2026-12-10: the record of the 2.0.0 publish and its installed trial.

## Publish

- Tag v2.0.0 (annotated) at 24117c27e386412d2ba7b8747175d00f349c1d4a, pushed. Runs on the tag: publish run
  48473965061 success; ci run 48473965174 success.
- https://pypi.org/pypi/multiinterval/2.0.0/json: HTTP 200.

## D-93 installed trial

Env `multiinterval-pypi-trial`, python 3.12 (the declared floor), `pip install "multiinterval[test]==2.0.0"` from the
index. The package itself pulls in nothing; the `[test]` extra brought gmpy2 2.3.2, hypothesis 6.170.36, numpy 2.5.5,
pandas 3.1.2, pytest 9.2.0, pytest-xdist 3.8.0, python-flint 0.9.0 and their dependencies (colorama, execnet,
iniconfig, pluggy, pygments, python-dateutil 4.0.0, sortedcontainers, tzdata). `multiinterval.__file__` in the env's
site-packages, `__version__` 2.0.0.

- `tools/installed_trial.sh`, serial, tests and README taken from `git archive v2.0.0` (not the working tree):
  `35799 passed, 1 deselected in 2814.44s`, exit 0 (the laptop was shared; rc2 took 925 s).
- A first run against the working tree failed 4+ tests in `tests/test_detect_first.py` and stalled: the tree held
  uncommitted work from another session (a changed `elementary.py` and changed tests) that the published 2.0.0 does
  not contain. A run of the installed trial must take its tests from the tagged commit, not from a dirty tree; that
  run was discarded. A `-n 4` attempt on the same dirty tree also stalled at 98% and was killed.
- Contents: wheel 31 entries (26 modules + 5 dist-info), sdist 38 files (26 modules, CHANGELOG, LICENSE,
  MANIFEST.in, README, PKG-INFO, pyproject, setup.cfg, 5 egg-info); no tasks, docs, record engine, notes or tests/.
  METADATA: `Version: 2.0.0`, `Classifier: Development Status :: 5 - Production/Stable`, `Requires-Python: >=3.12`.
- Findings: none BROKEN, none CONFUSING.
- The env was removed and confirmed gone (`conda env list`); temp dirs deleted.
