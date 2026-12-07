#!/usr/bin/env bash
# D-93 installed-package trial: run the repo's tests against the INSTALLED multiinterval, not the source tree.
# usage: installed_trial.sh <python-with-multiinterval[test]-installed> <repo-path> [pytest args...]
#   no pytest args: the whole suite (tests/, README.md doctest, module doctests of the installed package).
#   pytest args given: they REPLACE the default targets (e.g. tests/test_fmt.py -k something).
# the run dir holds tests/, README.md, pyproject.toml (its pytest config, and two tests read its extras) and
# tools/coremath.py (test_coremath loads it); NO multiinterval/ dir. tests/test_gate_ledger.py and
# tests/test_sabotage_tool.py test the repo's own tooling (they read tools/, .github/, the source tree) and are
# ignored: they are not about the published package. test_coremath.py::test_the_scalar_closure_is_read_from_the_source
# reads multiinterval/ source through tools/coremath.py::closure(), so it is deselected (IV-28). the run aborts if multiinterval does not come from site-packages.
set -u
PY=${1:?python path}; REPO=${2:?repo path}; shift 2
RUN=$(mktemp -d "${TMPDIR:-/tmp}/mi-installed-run.XXXXXX")
trap 'rm -rf "$RUN"' EXIT
cp -r "$REPO/tests" "$RUN/tests"; cp "$REPO/README.md" "$REPO/pyproject.toml" "$RUN/"
mkdir "$RUN/tools"; cp "$REPO/tools/coremath.py" "$RUN/tools/"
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
  set -- tests README.md --pyargs multiinterval
fi
PYTHONPATH="$RUNP" "$PY" -m pytest -p _installed_check -p no:cacheprovider -q \
  --ignore=tests/test_gate_ledger.py --ignore=tests/test_sabotage_tool.py \
  --deselect tests/test_coremath.py::test_the_scalar_closure_is_read_from_the_source "$@"
rc=$?
echo "installed-trial: pytest exit $rc"
exit $rc
