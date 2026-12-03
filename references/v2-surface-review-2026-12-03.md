# multiinterval 2.0.0 API review (fable, 2026-12-03, read-only)

Status: COMPLETE. Owner's questions: what is good to have for 2.0; what is annoying to fix after; what to hide.
Method: read `multiinterval/__init__.py`, `backend.py`, `errors.py`, `relations.py::TruthSet`, README (what it does,
layout, status), CHANGELOG head, pyproject, MANIFEST.in, D-17, D-92, IV-5/7/8/19/22; ran three probe scripts
(scratchpad `census.py`, `probe.py`, `probe2.py`, `probe3.py`; every claim below marked "probed" came from one, exit 0).
No tracked file changed, no record written.

Frame: D-17 (owner, 2026-09-25): "zero users ... yak shaving pet project". So the cost of being wrong about the
surface is small today and only grows with users. That argues for one cheap move now (declare the boundary), not a
rename sweep.

## 1. Public surface census

### 1a. Raw census (probe output, 2026-12-03, census.py over pkgutil + dir())

Top-level `__all__`: 51 names (`multiinterval/__init__.py::__all__`), pinned by a test
(`tests/test_applicator.py:772` asserts the set). Only `time_interval.py` has its own `__all__`; the other 25
modules have none, so every non-underscore name in them is, under a literal reading of semver, public today.

Per module, own non-underscore names:

- `_gmpy2` (underscore, fine): BOUND, DOWN, NATIVE, NEAREST, ROOTN_LIMIT, UP, outward, rounded, rounded_angle, rounded_inverse_trig, rounded_pow
- `applicator`: OpDescriptor, Unbuilt, apply_binary, apply_unary, evaluate_box, is_infinite, sign, signed_inf, split_pieces, warn
- `autodiff`: Dual, derivative, gradient, jacobian (all 4 top-level)
- `backend`: CEILING, FLOOR, MPFR_FLOOR, NAME, VARIABLE, fast, name
- `cuts`: Cut, Side (top-level), above, as_end, as_start, below, end_cut, flag, is_numpy_time, mirror, normalize_value, start_cut
- `decorated`: DecoratedInterval, Decoration, INF, nums_to_decorated_interval, set_dec, text_to_decorated_interval
- `elementary`: EXACT_POWER_LIMIT, EXACT_RESULT_LIMIT, EXP_BASES, MAX, NAMES, POLE_AT_ZERO, compare, exact, exact_pow, exact_power_bits, floor_over_pi, rounded, rounded_angle, rounded_inverse_trig, rounded_pow (+ DOWN/UP/NEAREST/INF)
- `errors`: 8 names, all top-level
- `fmt`: format_cuts, format_piece, format_value, parse, parse_value
- `functions`: MONOTONE, NAMES, PERIODIC, POLE_AT_ZERO, RECIPROCAL_TRIG, apply, atan2, domain, hypot, pow_ (+ rounding constants)
- `ieee1788`: 108 names (Interval, Overlap, NAMES, every 1788 op in snake_case, mul_rev_to_pair, decoration_part, new_dec, ...). Not imported by the package; `from multiinterval import ieee1788`
- `kernel`: Builder, EMPTY, REALS, Size, checked_piece, complement, contains_point, difference, hull, interior, intersection, is_subset, is_valid, normalize, overlap_count, pairs, piece, pieces, restrict, size, sweep, symmetric_difference, union (cut-tuple primitives)
- `literals`: DECORATIONS, INF, Literal, number, nums_to_interval, parse_literal, text_to_interval
- `modulo`: FLOOR_ENUMERATION_CAP, INF, divmod_, floor, floordiv, mod
- `multi_interval`: MultiInterval, OutwardMultiInterval
- `numeric`: mag, mid, mid_rad, mig, rad, wid (+ rounding constants)
- `numpy_compat`: array, array_ufunc
- `ops`: OUTWARD, absolute, add, cancel_minus, cancel_plus, div, fma, maximum, minimum, mul, neg, outward, pos, power, reciprocal, sub (+ rounding constants)
- `reductions`: dot, sum_, sum_abs, sum_sqr (top-level)
- `relations`: Allen, TruthSet (top-level), BOTH, FALSE, NEITHER, TRUE, adjoins, after, allen, allen_matrix, allen_relations, before, certainly_*, possibly_*, contains, disjoint, eq_pointwise, equals, ge, gt, le, lt, overlaps, strictly_less, weakly_less, within
- `reverse`: Branch, ENUMERATION_CAP, branch_preimage, named, negate, + the 10 `*_rev` (top-level)
- `rounding`: exact_cuts, float_cuts, has_finite_float, is_float, is_infinite, round_piece, round_rational, round_value
- `solver`: Root, RootBox, newton, solve (all top-level)
- `steps`: ENUMERATION_CAP, RULES, ceil, floor, round_, round_ties_away, sign, step, trunc
- `time_interval` (has `__all__`): DateTimeInterval, NEG_INF, POS_INF, TimeDeltaInterval

Classes (probed, `methods.py`): `MultiInterval` 99 public attributes, 56 dunders incl. `__array__`, `__array_ufunc__`,
`__complex__`, `__reduce__`; `OutwardMultiInterval(MultiInterval)` adds `expand`, `rounded`; `DecoratedInterval` 59
(no ordering, no mixing with `MultiInterval`: `set_dec(M,'com') + M(1)` is `TypeError`, probed); `DateTimeInterval`/
`TimeDeltaInterval` 46/44 on a private base `_TimeInterval`; `Dual` 36; `Builder` 4 (`add`, `add_piece`, `add_point`, `build`).

No `py.typed`. No `__version__` (probed: `AttributeError`). Import is 42 ms and loads neither numpy, pandas nor gmpy2
(probed). README "layout" names every module including `kernel`, `fmt` ("has the grammar"), `backend` ("`backend.name()`").
Nothing in README or CHANGELOG says "public", "internal", "provisional" or "experimental" (grep, no hits).

### 1b. What looks internal, experimental, or likely to move

Ranked by how much it would hurt to have frozen it:

1. **The whole second tier** (`kernel`, `cuts` free functions, `applicator`, `ops`, `functions`, `elementary`,
   `rounding`, `steps`, `modulo`, `numeric`, `fmt` functions, `literals.Literal`, `reverse.Branch`/`branch_preimage`,
   `relations` cut-tuple functions, `numpy_compat`, `backend.fast/NAME/FLOOR/CEILING/MPFR_FLOOR`). Roughly 250 names
   that operate on cut tuples or are dispatch tables. Nothing marks them internal; the README's layout section reads
   as an invitation. This is the one real exposure.
2. **The solver stack** (`solver.newton/solve/Root/RootBox`, `autodiff.Dual/derivative/gradient/jacobian`): the board
   already expects it to move (IV-7: `Root`/`RootBox` "as frozen dataclasses if a third state appears", an `rtol`,
   vector-mode autodiff; IV-15: continuum output). Probed: `Root`/`RootBox` are `namedtuple`s (`solver.py::Root`,
   fields `interval, unique`); `newton(f, x, *, tol=1e-10, max_steps=10000) -> Tuple[Root, ...]`;
   `gradient`/`jacobian` return bare tuples.
3. **`Cut`, `Side`, `MultiInterval.cuts`, `MultiInterval.from_cuts`**: the representation (a tuple of
   `Cut(value, Side)`) is exported at top level. Settled by D-29 (each end its own type) and heavily used (331
   references in tests), so it is unlikely to change; but exporting it is a promise.
4. **`elementary.EXACT_POWER_LIMIT` / `EXACT_RESULT_LIMIT`** (ints, 100000 and 4194304, probed): named in the
   `PowerLimitWarning` docstring (`errors.py::PowerLimitWarning`) and the README ("past 2**22 bits"), which reads as a
   knob. IV-22: lowering `EXACT_POWER_LIMIT` after import stalls (`ops._check_marker_premises` guards import only).
5. **`MULTIINTERVAL_BACKEND`** (`backend.py::VARIABLE`): read once at import; `python`/`gmpy2`/`auto`; `ImportError`
   when forced and missing, `ValueError` on any other value. Documented in README. Stable and small: fine.
6. **`relations.TRUE/FALSE/BOTH/NEITHER`**: README names them, `TruthSet.__repr__` prints them, but they are not in
   the top-level `__all__`, so the repr does not eval back (probed: `NameError`-class gap; `Cut(1, BELOW)` the same).
7. **Reductions return `float` for exact inputs**: `sum_([1, 2])` is `3.0`, `sum_([Fraction(1,3)]*3)` is `1.0`
   (probed; `reductions.py::sum_ -> float`, "exact, rounded once"). 1788-correct, but it is the one place the
   package rounds what it knew exactly (D-32 "precision first").
8. **`Builder`, `Size`, `TruthSet`, `Allen`, `Decoration`, the warnings/exceptions**: all small, documented, tested
   (`Size` is a namedtuple whose tuple order is the feature; `TruthSet.__bool__` raises on `BOTH`/`NEITHER` by design,
   `relations.py::TruthSet.__bool__`). Keep as is.

## 2. Annoying to fix after release

Each: what I checked, how, and the hurt if it is wrong after 2.0.

| # | item | checked how | verdict |
|---|---|---|---|
| A1 | **No declared boundary**: 26 modules, 1 `__all__`, README layout names them all | census + grep "public/internal/provisional" in README/CHANGELOG: no hits | Worst one. After 2.0 every `kernel.sweep`, `applicator.evaluate_box`, `backend.fast` is a 3.0 to rename. Fix is one README paragraph plus a CHANGELOG "stability" line, zero code. |
| A2 | **`Root`/`RootBox` as namedtuples** (`solver.py`) | probed `__mro__` -> tuple, `_fields=('interval','unique')`; IV-7 plans a dataclass "if a third state appears" | A namedtuple cannot gain a field without breaking `interval, unique = root` and `root[1]`; a frozen dataclass can (defaulted field). Switch now (one test unpacks it, `grep` found 1 hit) or promise the shape forever. |
| A3 | **`Dual` cannot be pickled** (`AttributeError: Dual is immutable`) and has no `__eq__` | probed `pickle.dumps(Dual(...))`; `autodiff.py::Dual.__setattr__` raises, no `__reduce__` (DecoratedInterval has one) | A bug, patchable in 2.0.1 without breaking anything; but it is on an exported class, so fix before tagging. |
| A4 | **`EXACT_POWER_LIMIT` read as a knob** | README "past 2**22 bits"; `errors.py::PowerLimitWarning` names `elementary.EXACT_RESULT_LIMIT`; IV-22 stall | Say in `elementary.py` and the warning docstring that they are constants, not settings (changing after import is unsupported). Retires IV-22 from the contract. Docstring only. |
| A5 | **Reductions always `float`** (`reductions.py::sum_/sum_abs/sum_sqr/dot`) | probed types | Decide now: keep (1788 is binary64; the `-> float` annotation already says it) and write "always a float, even for exact inputs" in the docstrings. Widening to exact later is a return-type change. |
| A6 | **repr contract gaps**: `TruthSet` repr `TRUE`; `Cut` repr `Cut(1, BELOW)` | probed `eval(repr(...), vars(multiinterval))`: `MultiInterval`, `OutwardMultiInterval`, `DecoratedInterval`, `DateTimeInterval` (with `datetime` in scope), `NEG_INF` all round-trip; `TruthSet` and `Cut` do not | A repr change later is a nuisance, not a break (no one evals a TruthSet). Cheap now: `Cut(1, Side.BELOW)`; `TruthSet` either `TruthSet.TRUE` class attributes or export the four constants. |
| A7 | **No `__version__`** | probed | Additive later; but trivial now (`importlib.metadata.version('multiinterval')`). |
| A8 | **No `py.typed`, hints partial** | `ls multiinterval/py.typed` absent; `grep -c "def .*) ->"`: 126/172 in `multi_interval.py`, 72/159 in `time_interval.py`; `typing.Tuple/Union` style | Do NOT add in 2.0: a py.typed with half-typed public methods makes every mypy user's build red. Adding it in 2.1 is additive. |
| A9 | **Properties vs methods**: `hull`, `interior`, `inf`, `sup`, `size`, `pieces`, `cuts`, `sort_key`, `degenerate_points`, `is_empty`, `finite`, `closed_hull` are properties; `mid()`, `wid()`, `rad()`, `mag()`, `mig()`, `mid_rad()`, `complement()` are methods | probed `type(M.__dict__[name])` | Inconsistent (`inf` property vs `mid()` method) and a 3.0 to flip. It is documented, tested and in the CHANGELOG's v1 map; flipping costs more than it buys with zero users. Leave; do not touch. |
| A10 | **`degenerate_points` returns a mutable `set`** (`multi_interval.py:900`) | probed | Return `frozenset` now (narrowing to immutable later is technically breaking). Two-line change. |
| A11 | **Hash/eq**: structural; `M(1,2) == M(1.0,2.0)` True and hash-equal; `M(1,1) == 1` False; `OutwardMultiInterval` is a `MultiInterval` subclass; mixed ops are outward | probed | Consistent with Python numbers; documented. Keep. |
| A12 | **Exceptions**: constructor `TypeError`/`ValueError`; `UndefinedOperationError(ValueError)`; warnings under `IntervalWarning(UserWarning)`; three filters appended at import (`errors.py` bottom) | read `errors.py`; probed `M('a')`, `M(2,1)`, `M(nan)`, `M[0]`, `float(M(1,2))`, `EMPTY.inf` | Clean, small hierarchy. The import-time `filterwarnings` is a global side effect but documented and append-only. Keep. |
| A13 | **Two parsers**: `MultiInterval.parse` (set grammar, `fmt`) vs `text_to_interval` (1788 literals); `parse('[1,2]_com')` raises | probed | Deliberate (D-86, D-87). Keep. |
| A14 | **Python floor 3.12** (D-73), CI 3.12/3.13/3.14 (`.github/workflows/ci.yml:27`) | read | Fine. State in README that a floor raise is a minor, not a major, so it is not a 3.0 trigger later. |
| A15 | **Pickle/copy**: `MultiInterval`, `OutwardMultiInterval` (type kept), `DecoratedInterval`, `DateTimeInterval`, `Root` tuple all round-trip | probed | Good, apart from A3. |
| A16 | **numpy hooks**: `np.asarray(M)` is a 0-d object array; `np.sin(M(0,1))` dispatches via `__array_ufunc__`; numpy 2 `copy=False` refused | probed; `numpy_compat.py::array` docstring | Keep; shape is numpy's, not ours. |
| A17 | **Release bookkeeping** | README "status" says `2.0.0rc1`; CHANGELOG header "(unreleased; release candidate 2.0.0rc1)"; classifier `Development Status :: 4 - Beta` | Must update the first two at tag time. Classifier: Beta is honest for "zero users"; `5 - Production/Stable` is metadata and can change in 2.0.1, owner's taste. |

## 3. Hide-or-keep per feature group

| group | recommendation | reason | cost |
|---|---|---|---|
| `MultiInterval`, `OutwardMultiInterval`, `EMPTY`, `REALS`, set algebra, arithmetic, functions, relations, `TruthSet`, `Allen`, `Size`, `Builder`, warnings/exceptions | **keep public** | the product; documented, fuzzed, 1788-vectored | none |
| `Cut`, `Side`, `.cuts`, `from_cuts` | **keep public, label "low level"** | representation settled by D-29; the time layer and tests lean on it; a real escape hatch for speed | one sentence; fix `Cut` repr (A6) |
| 1788 bare/decorated constructors, `DecoratedInterval`, `Decoration`, `set_dec`, the 10 `*_rev`, `cancel_minus/plus` | **keep public** | shapes come from the standard | none |
| `multiinterval.ieee1788` (108 names) | **keep public as a documented layer** | names and signatures are 1788's own; README documents it; a conformance pass pins it | none |
| `multiinterval.backend`: `MULTIINTERVAL_BACKEND`, `backend.name()` | **keep public; the rest of the module internal by declaration** | README documents only these two; `fast`/`NAME`/`FLOOR`/`CEILING` are dispatch state (14 internal refs to `backend.fast`) | docstring already says "one public knob"; add the README sentence |
| Solver stack: `newton`, `solve`, `Root`, `RootBox`, `Dual`, `derivative`, `gradient`, `jacobian` | **keep exported, mark PROVISIONAL in README/CHANGELOG** ("may gain keyword arguments and fields in a 2.x; return types may widen") and **make `Root`/`RootBox` frozen dataclasses now** | the board already plans changes (IV-7 rtol/dataclass/vector mode, IV-15 continuum output); an honest label beats a 3.0 for an `rtol` | ~30 lines + the label; `Dual` pickle fix |
| `allen_matrix()` / `allen_relations()` | **keep, mark provisional** | IV-7 contemplates an `AllenMatrix` class; today a tuple of tuples / frozenset | label only |
| Time layer: `DateTimeInterval`, `TimeDeltaInterval`, `NEG_INF`, `POS_INF`, `to_pandas`/`from_pandas` | **keep public** | reviewed three times (D-82), owner-confirmed (D-84), the one part that had a user (the owner) | none |
| Reductions `sum_`, `sum_abs`, `sum_sqr`, `dot` | **keep; document "always a float"** | 1788 semantics; decide the return type now (A5) | docstring |
| `elementary.EXACT_POWER_LIMIT` / `EXACT_RESULT_LIMIT` | **keep readable; declare not a knob** | IV-22 | docstring |
| Second tier (`kernel`, `applicator`, `ops`, `functions`, `elementary`, `rounding`, `steps`, `modulo`, `numeric`, `fmt` functions, `literals.Literal`, `reverse.Branch`, `relations` cut functions, `numpy_compat`) | **declare internal in README; do not rename to `_kernel` etc.** | semver binds what you document as public; a rename sweep touches 331 test references for `cuts` alone, every decision record's wording, and the README layout, for no user benefit this week. Add `__all__` to these modules only if cheap (optional) | one paragraph; optional `__all__`s |
| **Drop from 2.0** | **nothing** | D-17: zero users; dropping buys nothing a label does not, and a drop is itself the 3.0-shaped change | — |

## 4. Good-to-have for 2.0 (small, high value), separate from must-do

Must-do before tagging (each is minutes to an hour, all text or tiny code; then the gate):

1. README "stability" paragraph + CHANGELOG "what is supported" line: public = top-level `__all__` and the methods of
   those classes, `multiinterval.ieee1788`, `MULTIINTERVAL_BACKEND` + `backend.name()`, the `parse`/`str` grammar;
   everything else internal; solver stack and `allen_matrix`/`allen_relations` provisional; floor raises are minor.
2. `Root`/`RootBox` -> `@dataclass(frozen=True)` (A2). Run `gate:itf` + `gate:rest`.
3. `Dual.__reduce__` (+ `__eq__`/`__hash__` on value and derivative) (A3).
4. Docstrings: reductions "always a float" (A5); `EXACT_*_LIMIT` "constants, not settings" (A4).
5. README status line and CHANGELOG header to 2.0.0 + date (A17).

Good-to-have (cheap, additive, could also land in 2.0.1 without a break):

6. `__version__` from `importlib.metadata` (A7).
7. `Cut.__repr__` -> `Cut(1, Side.BELOW)`; `TruthSet.TRUE/FALSE/BOTH/NEITHER` as class attributes with matching repr (A6).
8. `degenerate_points` -> `frozenset` (A10).
9. `__all__` in the second-tier modules (makes the boundary mechanical, optional).
10. Decide the classifier (Beta vs Stable) (A17).

Not for 2.0: `py.typed` (A8, do in 2.x once hints are complete); any property/method flip (A9); renaming modules.

## Verdict

1. Ship 2.0.0 from this surface; drop nothing. With zero users (D-17) the only costly mistake is freezing the second
   tier by silence.
2. Must-do, all cheap: a README/CHANGELOG stability paragraph naming the public set (top-level `__all__`, `ieee1788`,
   the backend knob, the grammar) and calling the rest internal; label the solver stack and `allen_matrix`/
   `allen_relations` provisional.
3. Must-do code: `Root`/`RootBox` namedtuple -> frozen dataclass now (IV-7 plans exactly the change a namedtuple
   forbids); `Dual` gets `__reduce__`/`__eq__` (pickling it raises today, `autodiff.py::Dual`).
4. Must-do docstrings: reductions "always a float"; `EXACT_POWER_LIMIT`/`EXACT_RESULT_LIMIT` are constants, not knobs
   (closes IV-22 as a contract matter).
5. Good-to-have: `__version__`; eval-able `Cut`/`TruthSet` reprs; `degenerate_points` frozenset; README status and
   CHANGELOG header to 2.0.0.
6. Leave alone: the property/method split, `Cut`/`Side` export, two parsers, `TruthSet.__bool__` raising, the
   import-time warning filters, hash/eq. No `py.typed` until the hints are complete (2.x, additive).
