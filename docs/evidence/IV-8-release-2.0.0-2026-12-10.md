FROZEN 2026-12-10 (session 2026-12-10b): the record of the 2.0.0 release commit checks.

# IV-8: 2.0.0 release commit, checked (2026-12-10, session 2026-12-10b)

Owner go: D-121; "5 - Production/Stable" and IV-50 waiting for 2.0.1: D-122.

## Version commit

pyproject.toml (`version = "2.0.0"`, classifier `Development Status :: 5 - Production/Stable`), CHANGELOG.md heading
("## 2.0.0 (2026-12-10; release candidates 2.0.0rc1, 2.0.0rc2)"), README.md status line (`2.0.0`, as rc2's commit
8aa5707 touched it). Line endings kept (pyproject and README CRLF, CHANGELOG LF).

## Clean-copy build (tracked files copied out of the repo, setuptools.build_meta sdist and wheel, copy deleted)

- wheel `multiinterval-2.0.0-py3-none-any.whl`: 31 entries = 26 modules (`multiinterval/*.py`, `_gmpy2.py` included) + 5
  dist-info (licenses/LICENSE, METADATA, WHEEL, top_level.txt, RECORD); METADATA `Version: 2.0.0`, `Classifier:
  Development Status :: 5 - Production/Stable`. 193418 bytes.
- sdist `multiinterval-2.0.0.tar.gz`: 38 files (CHANGELOG, LICENSE, MANIFEST.in, PKG-INFO, README, pyproject,
  setup.cfg, the 26 modules, 5 egg-info files). 212309 bytes.
- Same counts as rc2 (wheel 31, sdist 38); no tasks, docs, record engine, notes or tests.

## Gate

- gate:itf: 27878 passed, 53 s, exit 0.
- gate:rest, first run: 1 failed, 8029 passed: `tests/test_applicator.py::test_version_is_the_package_metadata`, the
  editable install still carried 2.0.0rc2 metadata (its docstring's remedy: `pip install -e . --no-deps`; done).
- gate:rest, second run: recorded MOVED, 35 failed + 15 errors, every one a subprocess that could not start (exit
  3221225794 = 0xC0000142, `git` CalledProcessError) while the laptop was heavily loaded; the code did not change
  and it certifies nothing.
- gate:rest, third run: 8030 passed, 2023 s, exit 0.
- `tools/gate.py status --require commit`: exit 0. `context-engine lint`: clean, exit 0.

## Prepush on bb4d078 (GATE_WORKERS=4, `tools/prepush.sh`, exit 0)

- fuzz-x10:itf: 27878 passed, 91 s. fuzz-x10:rest: 8030 passed, 4599 s.
- 24 files changed since origin/master: src 1, readme 1, prose 22; no `BACKEND_FILES` file, so no gate:gmpy2 run needed;
  README doctests green on this code.
- `tools/gate.py status --require push`: exit 0 ("push (base origin/master): nothing to run").
- Not pushed, not tagged here: the coordinator does both.
