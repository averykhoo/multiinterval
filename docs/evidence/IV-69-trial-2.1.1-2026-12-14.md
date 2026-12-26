# 2.1.1 fresh-user install trial (2026-12-14)

FROZEN 2026-12-14 (session 2026-12-14a): the D-93 installed trial of multiinterval 2.1.1 from PyPI: no failures. IV-69 (the divmod / % regression the 2.1.0 trial found) did not recur.

- publish run 49251232187 (tag v2.1.1 at de52378, publish.yml): completed, success.
- PyPI: https://pypi.org/pypi/multiinterval/2.1.1/json returned 200. multiinterval-2.1.1-py3-none-any.whl 207116 bytes; multiinterval-2.1.1.tar.gz 228891 bytes.
- env multiinterval-pypi-trial, python 3.12 (the requires-python floor, >=3.12). pip install "multiinterval[test]==2.1.1" from a temp dir outside the repo: ok.
- pulled in: colorama 0.4.6, execnet 2.1.2, gmpy2 2.3.2, hypothesis 6.173.3, iniconfig 2.3.1, multiinterval 2.1.1, numpy 2.5.5, pandas 3.1.2, pluggy 1.7.0, pygments 2.21.0, pytest 9.2.0, pytest-xdist 3.9.0, python-dateutil 4.0.0, python-flint 0.9.0, sortedcontainers 2.4.0, tzdata 2026.6.
- __version__ == 2.1.1 and importlib.metadata version 2.1.1; __file__ = ...\envs\multiinterval-pypi-trial\Lib\site-packages\multiinterval\__init__.py (not the repo).
- suite (tools/installed_trial.sh, tests from v2.1.1 = de52378): exit 0; 36162 passed, 2 skipped, 1 deselected, 0 failed, 2411.45 s (0:40:11) on a heavily loaded laptop. log: .scratch/2026-12-14a/trial-2.1.1-suite.log (not tracked).
- failures: none; no load-bound test needed a re-run. The 2.1.0 failure (test_nearest_lies_in_the_closure_of_outward[divmod]) passes.
- contents: wheel 33 entries (28 .py incl. _gmpy2.py + py.typed + 4 dist-info files incl. LICENSE); sdist 43 entries (28 modules + py.typed, CHANGELOG.md, LICENSE, MANIFEST.in, PKG-INFO, README.md, pyproject.toml, setup.cfg, 5 egg-info files, directory entries). The installed multiinterval/ dir holds the same 28 modules + py.typed. No tasks, docs, record engine, notes or tests. Same shape as the 2.1.0 and 2.0.0 trials. Verdict: nothing the package does not need.
- cleanup: conda env remove -y -n multiinterval-pypi-trial exit 0; absent from conda env list; temp dirs deleted.
