"""
tools/prepush.sh in a throwaway git repo, with a stub interpreter that logs its calls instead of running
tools/gate.py: `plan` prints $STUB_PLAN and exits $STUB_RC, `run` exits $STUB_RUN_RC, `status` 0. nothing is fuzzed
"""
import os
import stat
import subprocess
from pathlib import Path

import pytest

from tests.test_ci_watch import BASH
from tests.test_ci_watch import _git

SCRIPT = Path(__file__).resolve().parent.parent / 'tools' / 'prepush.sh'
pytestmark = pytest.mark.skipif(BASH is None, reason='needs bash')

STUB = '''#!/usr/bin/env bash
shift
echo "$*" >> "$STUB_LOG"
case "$1" in
    plan) echo "$STUB_PLAN"; exit "${STUB_RC:-0}" ;;
    run) exit "${STUB_RUN_RC:-0}" ;;
esac
'''


@pytest.fixture
def prepush(tmp_path):
    repo = tmp_path / 'repo'
    repo.mkdir()
    _git(repo, 'init', '-q')
    _git(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', 'commit', '-q',
         '--allow-empty', '-m', 'c')
    stub, log = tmp_path / 'python', tmp_path / 'log'
    stub.write_text(STUB, encoding='utf-8', newline='\n')
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)

    def run(plan, **env):
        log.write_text('', encoding='utf-8')
        clean = {k: v for k, v in os.environ.items() if not k.startswith(('PREPUSH_', 'FUZZ_'))}
        p = subprocess.run([BASH, str(SCRIPT)], cwd=repo, capture_output=True, text=True, timeout=60, env={
            **clean, 'PYTHON': stub.as_posix(), 'PREPUSH_BASE': 'HEAD', 'STUB_LOG': log.as_posix(), 'STUB_PLAN': plan, **env})
        calls = log.read_text(encoding='utf-8').splitlines()
        return p, [c.removeprefix('run ') for c in calls if c.startswith('run ')]
    return run


FUZZ = ['fuzz-x10:itf', 'fuzz-x10:rest']


@pytest.mark.parametrize('plan, full, runs', [
    ('nothing', '', []), ('docs', '', ['docs']), ('fuzz', '', FUZZ), ('gmpy2', '', ['gate:gmpy2']),
    ('nothing', '1', FUZZ), ('docs', '1', FUZZ), ('fuzz', '1', FUZZ), ('docs+gmpy2', '1', [*FUZZ, 'gate:gmpy2']),
])
def test_the_runs_of_a_plan(prepush, plan, full, runs):
    """IV-97: PREPUSH_FULL=1 with the plan `nothing` ran no fuzz"""
    p, ran = prepush(plan, PREPUSH_FULL=full)
    assert (p.returncode, ran) == (0, runs), p.stdout + p.stderr


def test_a_forced_run_that_did_not_pass_is_red(prepush):
    """an earlier green run can keep the ledger's verdict (the stub's `status` is 0): the exit is still 1"""
    p, ran = prepush('nothing', PREPUSH_FULL='1', STUB_RUN_RC='1')
    assert (p.returncode, ran) == (1, FUZZ), p.stdout + p.stderr


def test_only_a_dirty_tree_is_told_to_commit(prepush, tmp_path):
    p, ran = prepush('dirty', STUB_RC='2', PREPUSH_FULL='1')
    assert (p.returncode, ran) == (2, []) and 'commit first' in p.stderr
    p, ran = prepush('', STUB_RC='2')  # gate.py could not identify the tree
    assert (p.returncode, ran) == (2, []) and 'failed (rc 2)' in p.stderr and 'commit first' not in p.stderr
    p, ran = prepush('', PYTHON=(tmp_path / 'none').as_posix())
    assert (p.returncode, ran) == (2, []) and 'failed (rc 127)' in p.stderr and 'commit first' not in p.stderr
