# Contributing

For people changing the library. Using it needs only the [README](README.md) and the [guide](docs/guide.md).

## Tests

```
pip install -e ".[test]"
python -m pytest -q
```

The `test` extra brings `pytest`, `hypothesis`, `python-flint`, `gmpy2`, `numpy` and `pandas`; the library itself
needs none of them. The library's own warnings are errors inside the suite. The examples in `README.md`,
`docs/guide.md`, `docs/guide/`, `tests/itf1788/README.md` and the module docstrings run as tests.
`HYPOTHESIS_PROFILE=fuzz` runs every hypothesis test randomized at `FUZZ_MULTIPLIER` (default 10) times its
examples, as `.github/workflows/fuzz.yml` does on every push to `master` or a work branch and `tools/prepush.sh`
does locally. `bash tools/lint.sh` (after `pip install -e ".[lint]"`) runs the static checks. The working rules
(gate, commit, push) are in [CLAUDE.md](CLAUDE.md).

The site is built by `python tools/build_docs.py site` (after `pip install -e ".[docs]"`): the README is the front
page of the API reference, the guide is `guide.html` and `guide/*.html`, each page's markdown sits beside it, and
`llms.txt` and `llms-full.txt` are generated from the same files. A new page goes in that script's `PAGES`.

## Layout

* `multiinterval/` is the package (which names are public is in the guide's "stability",
  `docs/guide/reference.md`): `cuts` (the representation),
  `kernel` (set algebra on cut tuples), `fmt` (printing and parsing), `multi_interval` (the two classes), `relations`,
  `applicator` and `ops` (arithmetic), `modulo`, `steps` (floor, ceil, round, sign), `functions` and `elementary` (the
  elementary functions over sets, and at one point), `numeric` (midpoint, radius, width, magnitude, mignitude),
  `reductions` (sums and dot products of numbers), `reverse` (the reverse ops), `literals` (1788's interval literals and
  constructors), `decorated` (1788's decorated type), `autodiff` (`Dual`, `gradient`, `jacobian`), `solver` (`newton`,
  `solve`, `RootBox`), `time_interval` (`DateTimeInterval`, `TimeDeltaInterval`, `NEG_INF`, `POS_INF`; pandas imported
  only by `to_pandas()`), `numpy_compat` (numpy's hooks, numpy imported only when numpy calls them), `backend` and
  `_gmpy2` (the optional gmpy2 backend), `rounding`, `errors`; and `ieee1788` (1788's intervals over the library, not
  imported by `multiinterval`).
* `tests/` is the suite; `tests/oracles.py` holds the brute-force reference the arithmetic is checked against,
  `tests/itf1788/` the vendored conformance vectors (Apache 2.0, LGPL-2.1-or-later or all-permissive per file; see its
  README).
* `docs/guide.md` and `docs/guide/` are the user guide: a tutorial, concepts, how-to recipes, the behaviour
  reference and IEEE 1788. `docs/decisions/` holds every decision, one record each
  (`context-engine decision find <words>` searches them); `docs/decisions.md` is the dated log they were imported from,
  frozen. `docs/records.md` is what was built after v2, each item's evidence.
* `docs/archive/v2/` holds the v2 plans, read-only: the design (`v2-plan.md`, its "current design" the fullest statement
  of the semantics as built) and the milestones with their records (`v2-implementation-plan.md`).
* `HANDOFF.md` is the orientation note for whoever works here next; what is open (ranked items, questions for the owner)
  is the board, `tasks/` (`context-engine task list`), and the session log is `docs/ledger/session-log.md` (older
  entries in `docs/session-log.md`).
* `references/` holds papers and the modulo derivations; `v1-readme.md` is the previous implementation's README, kept
  for
  its notes. v1 itself was deleted on 2026-10-04 once v2 did everything it did (`references/v1-parity-2026-10-04/`); git
  history has it (`git show 22e16f8:archive/v1/multi_interval.py`).

## Departures from IEEE 1788: where each is recorded

The departures are tabled in the [guide](docs/guide/ieee-1788.md#departures-from-ieee-1788). Each quoted name below is a
decision's title (one record each in `docs/decisions/`) or a heading of `docs/decisions.md`, the dated log they were
imported from, where the owner's answers to the open questions are too (`v2-plan.md`'s headings are in
`docs/archive/v2/`). The itf1788 adapter (`tests/itf1788/test_itf1788.py`) names the rows each departure produces; most
produce none, since the adapter compares closed hulls in binary64 (`docs/archive/v2/v2-plan.md` "ieee 1788").

| departure | recorded |
|---|---|
| sets | "ieee 1788"; "division semantics vs ieee 1788" |
| ends | "closure at infinity", "constructor default for an infinite bound"; "domain and semantics" |
| numbers | "`int / int` that is not integral" |
| indeterminate points | "indeterminate corners", "a box that *is* an indeterminate point" |
| a domain end with no value | "elementary and step functions"; rows: degenerate infinities |
| rounded ends | "arithmetic" (flags at rounded ends) |
| rounding | "arithmetic" (rounding) |
| reverse ops and `x`, to nearest | "to nearest, a reverse op's exact preimage wholly past MAX squeezes to the point `[±inf]`" |
| periodic reverse ops | "a reverse op whose answer has infinitely many or very many pieces" |
| step functions | "elementary and step functions" (no decision of its own) |
| cancellation | "`cancelMinus(A, B)` is the Minkowski difference"; rows: cancellation as a Minkowski difference |
| relations | "comparisons"; rows: cut-based relations |
| interval orders | "names for 1788's interval orders" |
| NaI and signals | "decorations (com/dac/def/trv/ill)"; "2026-09-26 revision: owner answers to the open questions"; rows: no NaI |
| parsing | "M13's proposed categories and choices" (b); rows: exact parsing decides validity |
| constructors | "2026-09-26 revision: M13g part 1"; "the 1788 layer (M16b)" (d) (the owner's question closed as built, 2026-10-03) |
| tightness | "M13's proposed categories and choices" (a); rows: tighter than the vector |
| decorations | "decorations (com/dac/def/trv/ill)"; "M13's proposed categories and choices" (c), (d); "2026-09-26 revision: M13g part 3" |
| mulRevToPair's decoration | "the 1788 layer (M16b)" (c) (the owner's question closed as built, 2026-10-03); rows: decoration expectations |
| numbers of the empty set | "1788's numeric ops on a multi-interval"; the layer: "the 1788 layer (M16b)" (b) (the owner's answer, 2026-10-03) |
| reductions | "2026-09-26 revision: owner answers to the open questions"; the layer: "the 1788 layer (M16b)" (b) |
| zero | "2026-09-22 revision: signed zero dropped" |
| warnings | "empties and warnings" |
