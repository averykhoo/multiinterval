# itf1788 vectors

the nineteen `.itl` files here (and `custom.itl`, below) are unmodified copies of every file under `itl/` in
[oheim/ITF1788](https://github.com/oheim/ITF1788), the maintained fork of
[nehmeier/ITF1788](https://github.com/nehmeier/ITF1788), at commit
`b6ee1e24d209c289f99a68ddc357839935799eae` (2018-09-22), fetched 2026-09-25. they replace the seven
files from nehmeier's `e0e0d7e` that were here before: the fork renames those
(`libieeep1788_tests_elem.itl` is `libieeep1788_elem.itl`, and so on) and corrects and extends them.
`LICENSE`, `NOTICE` and `COPYING.LESSER` are the fork's, from the repository root at the same
commit, also unmodified. `.gitattributes` marks all of them `-text`, so git never changes their line
endings: the working-tree files are the upstream bytes.

## licences

each `.itl` file keeps its own copyright and licence header. read from the headers (2026-09-25):

| files | licence |
|---|---|
| the eleven `libieeep1788_*.itl` | Apache License 2.0 (`LICENSE`, `NOTICE`) |
| `mpfi.itl`, `fi_lib.itl`, `c-xsc.itl` | GNU LGPL 2.1 or (at your option) any later version (`COPYING.LESSER`); vectors converted from those libraries' own test suites |
| `ieee1788-constructors.itl`, `ieee1788-exceptions.itl`, `atan2.itl`, `abs_rev.itl`, `pow_rev.itl` | all-permissive: "Copying and distribution of this file, with or without modification, are permitted in any medium without royalty provided the copyright notice and this notice are preserved. This file is offered as-is, without any warranty." |

these files are test data only: the wheel ships `multiinterval/` alone, so none of them is distributed
with the library.

## custom.itl (cuinterval)

`custom.itl` is the one file here that is not ITF1788's: an unmodified copy of `tests/itl/custom.itl` in
[neilkichler/cuinterval](https://github.com/neilkichler/cuinterval) (a CUDA interval library), at commit
`124ecfaf04d06af485fd0f9bf012e7959781453e` (the head of `main`, fetched 2026-12-06; the file's last change
is `741c7ff49862c551ad208b4b33ea1a36aa72782a`, 2026-09-22), git blob `b17f1adbfb123b5824d0fa2931ea2e83a4dab980`. it has
26 vectors: `sqrt` 13, `log` 7, `log1p` 6, edge cases at the ends of each function's domain. it has no
licence header; the repository's licence is MIT (`LICENSE.cuinterval`, copyright 2024 Neil Kichler, same commit,
unmodified). cuinterval spells `logp1` as `log1p`, so the adapter's `OPS` has both (`test_ieee1788.py::CALLS`
maps it to the same 1788 function). only this file is taken: cuinterval's edits to its copies of `mpfi.itl`
and `libieeep1788_elem.itl` were adjudicated wrong (`references/test-vector-sources.md`). three of its vectors
(`log [-10.0, 0.0]`, `log [0.0, 0.0]`, `log1p [-10.0, -1.0]`, all `= [empty]`) are divergence rows, the same
degenerate infinity as the fork's own `log [-infinity, 0.0] = [empty]` rows; the other 23 pass as they are.

## the hash check

each file's git blob hash equals the blob in the fork's tree at the pinned commit (checked
2026-09-25, all 22 upstream files; `custom.itl` and `LICENSE.cuinterval` are from cuinterval, not this tree). to re-run it from the repository root:

```bash
python - <<'EOF'
import json, subprocess, urllib.request
url = 'https://api.github.com/repos/oheim/ITF1788/git/trees/b6ee1e24d209c289f99a68ddc357839935799eae?recursive=1'
for e in json.load(urllib.request.urlopen(url))['tree']:
    name = e['path'].removeprefix('itl/')
    if e['path'].startswith('itl/') or name in ('LICENSE', 'NOTICE', 'COPYING.LESSER'):
        ours = subprocess.run(['git', 'hash-object', f'tests/itf1788/{name}'], capture_output=True, text=True).stdout.strip()
        print('ok  ' if ours == e['sha'] else 'DIFF', name)
EOF
```

it prints `ok` for all 22 upstream files (the 19 `.itl` files and `LICENSE`, `NOTICE`, `COPYING.LESSER`) (python 3.9 or later; the GitHub API needs no token for this).

## how they are used

`test_itf1788.py` runs every vector through the conformance adapter described in its docstring (and
in `docs/archive/v2/v2-plan.md`, "ieee 1788"); `itl.py` is the parser, which reads every statement of every file.
since M13 (2026-09-27) every statement runs: 9568 vectors of 112 ops (2026-12-07, with the 26 of `custom.itl`), `SKIPPED` empty, pinned by
`test_itf1788.py::test_nothing_is_skipped`.

## known upstream errata

two vectors are wrong upstream (oheim/ITF1788 issue #16, unanswered; fixed in IntervalArithmetic.jl
at `a6991258`, 2023-12-13). the files here stay the upstream bytes:

* `libieeep1788_num.itl:168` `midRad [nai] [nai] = NaN NaN;` should be `midRad [nai] = NaN NaN;`
  (midRad takes one operand). the package has no NaI (D16), so the adapter reads the vector as a
  "no NaI" row, not a midRad result
* `mpfi.itl:603` `wid [0.0, 0.0] = -0;` should be `= 0` (the width of a point, rounded up, is +0).
  `itl.py` reads a number exactly, so `-0` parses as 0 (the vector's `expected` is `0`) and the
  vector checks the corrected value

the whole survey (other test sets, and what could be pulled in) is `references/test-vector-sources.md`.
