# IV-8: the 2.0 surface work, built and verified but not committed (2026-12-07)

FROZEN 2026-12-10 (session 2026-12-10b): IV-8 closed; below, the plan as it stood

ACTIVE-PLAN 2026-12-07 (session 2026-12-06d, paused). This doc holds what the session's `.scratch/` notes held:
what was built, what the verifiers found, and what still has to happen before the commit. It is frozen when the
commit lands.

## State at the pause

Fifteen items are built in the working tree, and an opus verifier checked each one. Nothing is committed. The
full gate has not run. The owner limited runs to targeted serial tests while the adhoc repo held the CPU
(D-94 amendments), so only targeted tests ran, serial with `-p no:xdist`. gate:itf passed once with
27798 tests. The owner's go to start the work, and the fable rulings, are in D-94, D-95 and D-96.

| item | change in the tree | close as |
|---|---|---|
| IV-28 | `tools/installed_trial.sh` deselects `test_the_scalar_closure_is_read_from_the_source` | done |
| IV-29 | README `## stability`; CHANGELOG `### stability` and `### since 2.0.0rc1` | done |
| IV-30 | `solver.py` `Root`/`RootBox` are `@dataclass(frozen=True)` with `__iter__`; indexing and len dropped | done |
| IV-31 | `autodiff.py::Dual` gets `__reduce__`, `__eq__`, `__hash__` | done |
| IV-32 | `reductions.py`: always-float docstrings and a doctest; test `test_always_a_float_even_for_exact_operands` (48 cases); D-95 | done |
| IV-33 | comments only: `elementary.py`, `errors.py::PowerLimitWarning` | done |
| IV-34 | `__init__.py`: lazy `__getattr__` for `__version__` | done |
| IV-35 | `cuts.py` `Cut.__repr__` prints `Side.BELOW`; `relations.py` `TruthSet` eval-able repr, bare-name `__str__`, class attributes, `__reduce__`; kernel and multi_interval doctests and test asserts updated | done |
| IV-36 | `multi_interval.py::degenerate_points` returns a frozenset | done |
| IV-39 | `ieee1788.py::_reduction`: -0.0 for an exact zero rounded down; an infinity wins over nan in `sum_abs`/`sum_square`; tests in `tests/test_ieee1788_layer.py` | done |
| IV-5 | `_ziv(enclose, direction, cap=None)` returns None past the cap; `rounded_pow` tries ziv at `_ZIV_EXACT_CAP = 1<<12`, then `exact_pow(..., 1<<26)` plus `round_rational`; three tests in `tests/test_pown_huge.py` | done; residual: (3+2^-2M)^600 still stalls |
| IV-4 | vendored `tests/itf1788/custom.itl` and `LICENSE.cuinterval` (cuinterval commit 124ecfaf); `.gitattributes`, `test_ieee1788.py` (`CALLS['log1p']`), `test_itf1788.py` (FILES, OPS, DIVERGENCES, file count 19 to 20) | done |
| IV-6 | no code change: a cache gains only about 2 to 5.5%, under the 10% bar | won't do |
| IV-9 | no code change: `restrict` and `intersection` never give a different set, only int 0 against 0.0 at line 416. The builder's grid never reached lines 478, 479 and 492; the verifier tested those and found no difference | close only |
| IV-22 | settled by IV-33 | close only |

## Owed before the commit

1. `tests/itf1788/README.md`: the vector count ("9542 vectors of 111 ops") is stale, and so is the hash-check
   note ("all 22 files").
2. Optional nit: `_ziv` lost its return annotation; it should be `Optional[float]`.
3. Run the full gate: `tools/gate.py run gate:itf`, then `gate:rest` (in the background), then
   `context-engine lint`. Commit only when `tools/gate.py status --require commit` exits 0.
4. Record these agent calls as PROVISIONAL decisions:
   - Root/RootBox have no slots, and lose indexing and len.
   - TruthSet pickling is fixed inside IV-35.
   - A Cut at infinity is left as it is.
   - `__version__` is read lazily.
   - IV-33 also covers `errors.py`.
   - Everything goes in one commit.
   - IV-5's two constants.
   - IV-39 is a dependency of IV-8 (the coordinator's call).
5. Commit by path through `context-engine commit`, then close the items in the table, each with its sabotage
   and residual lines.
6. Not done: the planner's open call 8. `ieee1788.dot([1e-300],[-1e-300])` should give -0.0. It stays open
   (the owner said no new tasks).

## Outside the repo

A builder ran `pip install -e . --no-deps` in `envs/intervals`, because the installed metadata said
2.0.0.dev0 while `pyproject.toml` says 2.0.0rc1. The owner was told. IV-8's version bump needs the same
reinstall.

## After the commit (each needs the owner)

- Prepush: fuzz x10, plus `gate:gmpy2` because `elementary.py` changed. Push only on the owner's go, and only
  while the CPU is quiet.
- `elementary.py` changed, so ask the owner whether to run the full CORE-MATH check (`tools/coremath.py check`).
- The 2.0.0 release waits for the owner ("we'll publish when we're ready"): the version bump, the classifier
  (D-96) and the tag.
