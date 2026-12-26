# IV-108: 2.2.0 released, checked and trialled (2026-12-26, session 2026-12-26c)

FROZEN 2026-12-26 (session 2026-12-26c): the record of the 2.2.0 release.

## Release

- Tag v2.2.0 (annotated) at 9f09e2a, pushed from the owner's desktop on their word (the cloud gets a 403 on tag
  pushes). Before it, on `master` at 9f09e2a: ci 51898297467, fuzz x10 51898297498, macos 51898297442, docs: success.
- publish.yml run 51918866347: success. https://pypi.org/pypi/multiinterval/2.2.0/json: HTTP 200.
- sha256: wheel 1e88c74cde08f4201ba1636e5d6a2756b2806de1a3e5635e2d3908402cd83cb4, sdist
  913bbcb792478cad25d3c5f78f69e6660afb41d48a5edab0f51d9dbe4d8ab1e3. Both hold only the package, README, CHANGELOG,
  LICENSE and packaging metadata; the source in both, and the installed one, is identical to the tag's.

## D-93 installed trial

Env at python 3.12.5 (the floor), `multiinterval[test]==2.2.0` from the index, plus pytest-xdist (4 workers).

- First run: 67 failed, 36103 passed. Not the release: `tools/installed_trial.sh` read the version from the repo's
  stale `multiinterval.egg-info` (2.1.1) and ran v2.1.1's tests. Fixed (`python -I`).
- Second run, v2.2.0's tests: 38061 passed, 1 skipped, 10 failed, 333 s. All 10 are `tests/test_prepush.py`, which
  tests `tools/prepush.sh`, a file the run directory does not hold; it passes in the repo. Now ignored there, as the
  other tooling tests are. The whole suite was not run a third time.

## Fresh-user trial (a separate agent)

env: `uv venv --python 3.12.5`, `uv pip install multiinterval==2.2.0`. Pulled in: multiinterval 2.2.0 only.
Loaded from `env/lib/python3.12/site-packages/multiinterval/__init__.py`; probes run with `-I` outside the repo.
A second env (+numpy 2.5.5, pandas 3.1.2, python-dateutil, tzdata) only for the README's numpy/pandas examples.

Counts: BROKEN 0, CONFUSING / DOC GAP 7, WORKS 9.

### BROKEN

None found.

### CONFUSING / DOC GAP

C1. To nearest with a float `c`, a periodic reverse op returns a far-out point that is nowhere near a solution,
and the README says the opposite order ("the reverse ops meet `x` before rounding", departures table "`x` first,
then round").

    >>> from multiinterval import MultiInterval as MI, OutwardMultiInterval as OMI, sin_rev, sqr_rev
    >>> sin_rev(0.5, 1e300), MI(1e300).sin()     # ([1e+300], [-0.8178819121159085])
    >>> sin_rev(OMI(0.5), 1e300)                 # {}
    >>> sin_rev(Fraction(1, 2), 1e300)           # {}   (the same number c, exact)
    >>> sin_rev(0.5, 10**20)                     # [10**20]; 10**20 + 1 gives {}
    >>> sqr_rev(2.0, math.sqrt(2))               # [1.4142135623730951]; OMI and int 2 give {}

Also for 1e22, 1e16 (not 1e10). Also against CHANGELOG 2.2.0's "the answer is the double they round to, and only if
there is a solution" (true of `10**20+1`, the doubles `x` is a different case). Confirmed in the repo (suspected bug,
read only): `multiinterval/reverse.py` module docstring says preimage union "**then** the intersection with `x`,
after the rounding", so it is deliberate; the README wording and the lack of any "far out, every double is a
solution to nearest" sentence are the gap.

C2. CHANGELOG upgrade notes: the facts check out (see W5) but are hard for a stranger: unexplained `IV-nn` ids in
nearly every bullet, long multi-clause bullets (the `Dual` one especially), and the 2.2.0 section is ~300 lines.
The one-paragraph summary at the top ("can it break code?") is clear.

C3. PyPI description has no plain `pip install multiinterval` line (only `[fast]` and `-e .[test]`); it carries
maintainer jargon (M8, M13e, D12, "back on the v2 class", "on the master branch") and cites `docs/...`, `tests/...`
files that are not links and not in the wheel.

C4. `help()` shows nothing for many public methods: e.g. `MultiInterval.cos/asin/exp2/log10/difference/
issubset/sup/size/pieces`, and ~30 on each time class (`inspect.getdoc` is None).

C5. No parse for time sets: README "`str` is what `MultiInterval.parse` reads" and "formatting" are MI only;
`DateTimeInterval.parse(str(a))` is AttributeError. Nothing says `str` of a time set is one-way.

C6. No format spec: `f"{MI(1/3, 2/3):.3f}"`, `f"{x:>40}"`, `format(dti, '%H:%M')` are
`TypeError: unsupported format string passed to ....__format__`; nothing says how to print rounded ends.

C7. `pickle.loads(pickle.dumps(TruthSet.TRUE)) is TruthSet.TRUE` is False (equal and same hash), while `NEG_INF`
keeps identity; matters for `is` checks across multiprocessing.

### WORKS

W1. README: all 92 doctest examples of the PyPI description pass verbatim with numpy+pandas. In the bare env the
only 15 failures are the numpy/pandas blocks (documented as optional).
W2. `MultiInterval(1) == 1` is False; README says why (`==` is set identity, as `{1} == 1`; use `eq_pointwise`, `in`).
W3. Huge periodic reverse ops fast: sin/cos/tan_rev over +-1e300 2-6 ms (HullWarning), `sin_rev(0.5, [0, 10**10000])`
0.27 s, outward 1 ms.
W4. Set algebra, parse(str), eval(repr), pickle laws, and outward + - * / containment against exact Fractions:
17632 random cases, no failure.
W5. Upgrade-note claims reproduced: handmade Dual, cached Dual raises NestedDerivativeError, tol=nan /
max_steps=-1 / bool refused, nested derivative examples, IndeterminateResultWarning examples, gap-free add,
size 15.1, huge acot, `sin_rev(0.5, 10**20+1)` = {}.
W6. Error messages on bad input are clear (nan, str bounds, reversed bounds, parse positions, mixed naive/aware,
TruthSet bool, pown_rev exponent, log base).
W7. Elementary functions, domain clipping and warnings (named op, `op` attribute, shown once per line).
W8. Time sets: algebra, days, DST (elapsed time, as documented), aware/naive refusal, repr evals back, pickle.
W9. `MULTIINTERVAL_BACKEND`: auto falls back to python; gmpy2 without gmpy2 and a junk value raise clear errors.
pickle/deepcopy of sets, Dual, Root, DecoratedInterval, Size work.
