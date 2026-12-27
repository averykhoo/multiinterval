#!/usr/bin/env bash
# D-93 installed-package trial: run the repo's tests against the INSTALLED multiinterval, not the source tree.
# usage: installed_trial.sh <python-with-multiinterval[test]-installed> <repo-path> [pytest args...]
#   no pytest args: the whole suite (tests/, the doctests of README.md and the guide's pages, module doctests of the
#   installed package). pytest args given: they REPLACE the default targets (e.g. tests/test_fmt.py -k something).
# the run dir holds tests/, README.md, docs/guide.md and docs/guide/ (where the ref has them), pyproject.toml (its pytest config, and two
# tests read its extras) and
# tools/coremath.py (test_coremath loads it) and tools/ci_watch.sh (test_ci_watch runs it); NO multiinterval/ dir. tests/test_gate_ledger.py and
# tests/test_sabotage_tool.py (and tests/test_check_test_count.py, the CI test-count guard, and tests/test_prepush.py, tools/prepush.sh) test the repo's own tooling (they read tools/, .github/, the source tree) and are
# ignored: they are not about the published package. test_coremath.py::test_the_scalar_closure_is_read_from_the_source
# reads multiinterval/ source through tools/coremath.py::closure(), so it is deselected (IV-28). the run aborts if multiinterval does not come from site-packages.
#
# the tests come from a git ref by `git archive`, never from the working tree (IV-52): another session's uncommitted
# edits, or a dirty tree, cannot reach the run. ref: $MI_TRIAL_REF, else the tag v<installed version> if REPO has it,
# else HEAD. MI_TRIAL_DRY_RUN=1: archive, extract, run the import check, list the run dir, stop before pytest.
# exit 3: the import check refused (multiinterval does not come from site-packages).
set -u -o pipefail
PY=${1:?python path}; REPO=${2:?repo path}; shift 2
# -I: without it python looks in the current directory first, where a source tree's stale multiinterval.egg-info names
# an older version, and that version's tests would be run (2026-12-26: 2.1.1's tests on 2.2.0, 67 false failures)
VER=$("$PY" -I -c "import importlib.metadata as m; print(m.version('multiinterval'))" 2>/dev/null || true)
REF=${MI_TRIAL_REF:-}
if [ -z "$REF" ]; then
  if [ -n "$VER" ] && git -C "$REPO" rev-parse -q --verify "refs/tags/v$VER^{commit}" >/dev/null; then REF="v$VER"; else REF=HEAD; fi
fi
git -C "$REPO" rev-parse -q --verify "$REF^{commit}" >/dev/null || { echo "installed-trial: no such ref: $REF" >&2; exit 2; }
RUN=$(mktemp -d "${TMPDIR:-/tmp}/mi-installed-run.XXXXXX")
trap 'rm -rf "$RUN"' EXIT
# a ref may have no guide (releases up to 2.3.0), the one file, or the file and its pages
GUIDE=
for p in docs/guide.md docs/guide; do
  git -C "$REPO" cat-file -e "$REF:$p" 2>/dev/null && GUIDE="$GUIDE $p"
done
git -C "$REPO" archive "$REF" tests README.md $GUIDE pyproject.toml tools/coremath.py tools/ci_watch.sh | tar -x -C "$RUN" || { echo "installed-trial: git archive $REF failed" >&2; exit 2; }
echo "installed-trial: tests from $REF ($(git -C "$REPO" rev-parse --short "$REF^{commit}")), installed version ${VER:-unknown}" >&2
find "$RUN" -name __pycache__ -type d -prune -exec rm -rf {} +
[ -e "$RUN/multiinterval" ] && { echo "run dir has a multiinterval/ source dir" >&2; exit 2; }
cat > "$RUN/_installed_check.py" <<'PYEOF'
import os, sys, multiinterval
f = os.path.normcase(os.path.abspath(multiinterval.__file__))
assert 'site-packages' in f, f'multiinterval is not the installed one: {f}'
assert not os.path.exists('multiinterval'), 'cwd holds a multiinterval/ dir'
print(f'installed-trial: multiinterval {multiinterval.__file__}', file=sys.stderr)
PYEOF
if command -v cygpath >/dev/null; then RUNP=$(cygpath -w "$RUN"); else RUNP=$RUN; fi
cd "$RUN"
if [ $# -eq 0 ]; then
  set -- tests README.md $GUIDE --pyargs multiinterval
fi
PYTHONPATH="$RUNP" "$PY" -c "import _installed_check" || { echo "installed-trial: refused" >&2; exit 3; }
if [ "${MI_TRIAL_DRY_RUN:-}" = 1 ]; then
  echo "installed-trial: dry run, would run pytest $* in $RUN" >&2; ls "$RUN" "$RUN/tools" >&2; exit 0
fi
PYTHONPATH="$RUNP" "$PY" -m pytest -p _installed_check -p no:cacheprovider -q \
  --ignore=tests/test_gate_ledger.py --ignore=tests/test_sabotage_tool.py --ignore=tests/test_check_test_count.py \
  --ignore=tests/test_prepush.py \
  --deselect tests/test_coremath.py::test_the_scalar_closure_is_read_from_the_source "$@"
rc=$?
echo "installed-trial: pytest exit $rc"
exit $rc
