# 2.1.1 fresh-user install trial (2026-12-22)

FROZEN 2026-12-22: the D-93 installed trial of multiinterval 2.1.1 from PyPI. The IV-69 fix holds. One BROKEN finding, not from IV-69: on CPython 3.12.0 to 3.12.4 `Fraction ** MultiInterval` rounds the base to a float, and `OutwardMultiInterval` then returns a set that misses the true value. Found by the trial agent; the coordinator re-ran the repro on 3.12.3 (red) and 3.13.18 (correct) and read `Fraction.__pow__` in both.

- env: a `python3.12 -m venv` in the session scratchpad (no conda on this machine), CPython 3.12.3 (`/usr/bin/python3.12`), Linux. `pip install "multiinterval[test]==2.1.1"` from the index: ok.
- pulled in: execnet 2.1.2, gmpy2 2.3.2, hypothesis 6.177.3, iniconfig 2.3.1, multiinterval 2.1.1, numpy 2.5.5, packaging 26.4, pandas 3.1.2, pluggy 1.7.0, Pygments 2.21.0, pytest 9.2.0, pytest-xdist 3.9.0 (part of `[test]`), python-dateutil 4.0.0, python-flint 0.9.0, sortedcontainers 2.4.0, tzdata 2026.6 (pip 24.0 was in the venv).
- `__version__ == 2.1.1`; `__file__` is under the venv's `site-packages`, not the repo.

## suite

`bash tools/installed_trial.sh <env python> <repo> tests README.md --pyargs multiinterval -n 2`, tests from v2.1.1 (de52378). `tools/installed_trial.sh` is not executable in git (mode 100644), so it is run through `bash`.

`4 failed, 36159 passed, 1 skipped in 450.75s (0:07:30)`, exit 1. None is timing-bound.

- `tests/test_outward.py::test_a_fraction_base_stays_exact` (fails again alone)
- `tests/test_numpy_compat.py::test_binary_ufunc_is_the_method_or_the_operator[power]` (fails again alone)
- `tests/test_numpy_compat.py::test_numpy_scalar_operators_are_python_numbers[longdouble-pow]` (random draw, passed alone)
- `tests/test_propagation.py::test_a_number_to_the_power_of_a_set` (random draw, passed alone)

All four are finding B1: a `Fraction` on the left of `**` (the longdouble case goes through `Fraction` in the test's expected value on Linux, where `np.longdouble` is wider than a double).

## findings

### BROKEN

B1. `Fraction ** <set>` on CPython 3.12.0 to 3.12.4 (`requires-python = ">=3.12"`; 3.12.3 is Ubuntu 24.04's system python).

```python
from fractions import Fraction as F
from multiinterval import OutwardMultiInterval as O
r = F(1, 3) ** O(2)
print(r)             # (0.11111111111111109, 0.1111111111111111)
print(F(1, 9) in r)  # False: not an enclosure
print(O(F(1, 3)) ** O(2))  # [1/9]
```

- with `O(100)` the result also misses `1/3**100`. `MultiInterval` gives `[0.1111111111111111]`, not `[1/9]`. `Fraction(1, 2) ** M.parse('(0, 1/4]')` is `[0.8408964152537145, 1.0)`, against `(0.8408964152537145, 1)`. `np.power(Fraction(1), x)` is `[1]` and `Fraction(1) ** x` is `[1.0]`.
- cause: in these versions `Fraction.__pow__` answers a non-rational exponent with `float(a) ** b`, so the base is rounded before the library's `__rpow__` sees it. Measured with a class that only has `__rpow__`: it receives a float on 3.12.3 and 3.12.4, a `Fraction` on 3.12.5, 3.12.8, 3.12.10, 3.12.12, 3.12.13 and 3.13.18. The same probes on 3.12.13 with 2.1.1 give `[1/9]` and contain `1/3**100`.
- the docstring of `test_a_fraction_base_stays_exact` says CPython 3.12 returns `NotImplemented`; that holds only from 3.12.5. CI uses `python-version: "3.12"` (the newest patch), so it never runs an affected one.
- not specific to 2.1.1 or an install artefact: the cause is in the interpreter (earlier releases were not run here).
- options for the fix (not tried): raise the floor to 3.12.5, or document it; the library cannot see the unrounded base on these versions.

### CONFUSING / DOC GAP

- C1. `MultiInterval.parse(5)` raises `TypeError: object of type 'int' has no len()`; the other bad inputs name what was expected.
- C2. the README on the index gives the test command as `C:/Users/user/anaconda3/envs/intervals/python.exe -m pytest -q`, a path only the author's machine has.

### WORKS

- IV-69: `MultiInterval(Fraction(-1, 3)) % MultiInterval(-inf, -2.0)` is `[-1/3]`, the exact point. `divmod` is `([0], [-1/3])`, the reflected `Fraction % set` is `[-1/3]`, `OutwardMultiInterval` agrees, and so does the exact divisor `(-inf, -2)`. `(MI(Fraction(-5, 2)) | MI(0.5)) % Fraction(-1, 3)` is `[-1/6]` in both classes, and the CHANGELOG's `hypot` example no longer splits the point.
- the README from the index metadata, run as a doctest: 76 examples, 0 failed.
- `pickle` (every protocol), `deepcopy`, `repr` and `str`/`parse` round trips for both classes, and pickling a `DateTimeInterval`.
- bad input: reversed ends, nan, str, complex, Decimal, a malformed literal and an ambiguous truth value each raise a clear error; indeterminate and clipped operations warn by category.

## contents

- wheel `multiinterval-2.1.1-py3-none-any.whl`, 207116 bytes, sha256 `577dc62eaeae374b29a800ae1305635ee7646c421399b6413b6749d0e0ee7957`, 33 entries: 27 `.py`, `py.typed`, 5 dist-info files (LICENSE among them).
- sdist `multiinterval-2.1.1.tar.gz`, 228891 bytes, sha256 `992cee914c02905e86842122f7857d42f21ecb4fa47d257b5ede1cd6d73fd8f7`, 40 files: the 28 package files, CHANGELOG.md, LICENSE, MANIFEST.in, PKG-INFO, README.md, pyproject.toml, setup.cfg and 5 egg-info files.
- no tasks, docs, record engine, notes or tests in either. The package files of both, and the sdist's top-level files that are in git, equal the tag v2.1.1. Both digests match the index's.

## clean up

The scratch venvs (one for 2.1.1 on 3.12.3, one on 3.12.13), the downloaded interpreters, the artifacts and the directory were removed, with the `~/.local/bin/python3.12` link `uv python install` made.
