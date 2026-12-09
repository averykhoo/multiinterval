# IV-49: 2.0.0rc2 released, checked and trialled (2026-12-09, session 2026-12-09a)

FROZEN 2026-12-09 (session 2026-12-09a): the record of the 2.0.0rc2 release.

Owner, 2026-12-09 (ASK-2, granted): "okay to core math but maybe just 1 or 2 jobs, i need cpu for other things for
now. and okay to rc2". Every heavy run in this session used at most 2 processes.

## CORE-MATH full check (the scalar evaluator changed in IV-46)

`tools/coremath.py check --jobs 2` on 16da94c (scalar files clean), CORE-MATH 284b3b0e1980, in two parts:
the first run of all functions was stopped by the 2-hour tool limit at 7500 of 8993 chunks, 0 mismatches, 7124 s;
in input order it covered exp..asinh whole (chunks 1-7326, 14632937 inputs). The rest
(`--only acosh,atanh,cbrt,atan2,hypot,pow,pown`): 3326868 inputs, 9980604 calls, 0 mismatches, 0 over 1 s, 2268 s.
Together every pinned input (17959805, three directions each), 0 mismatches. Recorded in
`references/coremath-runs.tsv` (0771426).

## Release

- Version bump 8aa5707 (pyproject, README status line, CHANGELOG heading). Clean-copy build: wheel 31 entries
  (26 modules + 5 dist-info), sdist 38 files, as rc1.
- Gate on 8aa5707: gate:itf 27878 passed (64 s), gate:rest 8030 passed (784 s).
- Prepush (GATE_WORKERS=2): fuzz-x10:itf 27878 passed (47 s), fuzz-x10:rest 8030 passed (3189 s), gate:gmpy2
  35908 passed (553 s); `tools/gate.py status --require push` green.
- Pushed master 4186590..8aa5707. CI: ci run 48235123026 success (9m34s), fuzz run 48235123122 success (50m38s).
- Tag v2.0.0rc2 (annotated) at 8aa5707, pushed after both runs were green. publish.yml run 48241769376 success
  (build, tag-names-version check, upload). https://pypi.org/pypi/multiinterval/2.0.0rc2/json: HTTP 200.

## D-93 installed trial

Env `multiinterval-pypi-trial`, python 3.12 (the declared floor), `pip install "multiinterval[test]==2.0.0rc2"`
from the index. The package itself pulls in nothing; the `[test]` extra brought gmpy2 2.3.2, hypothesis 6.170.35,
numpy 2.5.5, pandas 3.1.2, pytest 9.2.0, pytest-xdist 3.8.0, python-flint 0.9.0 and their dependencies.
`multiinterval.__file__` in the env's site-packages, `__version__` 2.0.0rc2.

- `tools/installed_trial.sh`, serial: `35799 passed, 1 deselected in 924.66s`, exit 0 (rc1: 34912 passed,
  1 failed; that harness test is now the deselected one, IV-28).
- Contents: the wheel and the sdist from the index hold the 26 modules and packaging metadata only (wheel 31
  entries, sdist 38 files, as rc1); no tasks, docs, record engine, notes or tests/. Installed files: the modules,
  their `__pycache__`, the dist-info.
- README quickstart, run verbatim as a doctest outside the repo: no failures.
- Findings: none BROKEN, none CONFUSING.
- The env was removed and confirmed gone (`conda env list`); temp dirs deleted.
