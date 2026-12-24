#!/usr/bin/env bash
# the static checks (IV-60, S-1): the `lint` job of .github/workflows/ci.yml runs exactly this, and so does a session
# before a commit that touched code or a workflow. nothing here runs the library or the tests.
#
#   python -m pip install -e ".[lint]"     # the pinned tools (pyproject.toml's `lint` extra), once
#   tools/lint.sh                          # LINT_PYTHON=<python> to name the interpreter; default `python`
#
# ruff check (bug-finding rules, [tool.ruff]), mypy ([tool.mypy]; the library plus tests/typing_probe_reverse.py, assert_type on the reverse overloads and the classes' results), pyrefly against tools/pyrefly-baseline.json (a NEW
# finding fails; after fixing one, regenerate: `python -m pyrefly check --baseline tools/pyrefly-baseline.json
# --update-baseline`), zizmor on the workflows. every check runs and the exit status is the worst one, so one red
# check does not hide the next. `pyright --verifytypes` is a manual release check (docs/runbooks/release.md)
cd "$(dirname "$0")/.." || exit 2
PY="${LINT_PYTHON:-python}"
status=0
run() {
    echo "== $*"
    "$@" || { echo "!! failed ($?): $*"; status=1; }
}
run "$PY" -m ruff check
run "$PY" -m mypy
run "$PY" -m pyrefly check --baseline tools/pyrefly-baseline.json
# --offline: no network audits, so the result is the same with and without a token
run zizmor --offline --no-progress .github/workflows/
echo "lint: $([ "$status" = 0 ] && echo green || echo RED)"
exit "$status"
