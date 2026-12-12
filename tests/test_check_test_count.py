"""tools/check_test_count.py, the step after each pytest job of the workflows (D-129: "test that the correct number of
tests ran though, just in case dependabot fails open someday"): it fails a junit file with too few tests passed, none,
a failure or an error, a missing file, an unknown job, or a multiinterval imported from outside the checkout; and every
pytest job of ci.yml and fuzz.yml writes the junit file and runs the check against its own floor."""
import importlib.util
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location('check_test_count', ROOT / 'tools' / 'check_test_count.py')
ctc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ctc)


def _junit(tmp_path, tests, failures=0, errors=0, skipped=0, name='junit.xml'):
    path = tmp_path / name
    path.write_text('<?xml version="1.0" encoding="utf-8"?><testsuites name="pytest tests">'
                    f'<testsuite name="pytest" errors="{errors}" failures="{failures}" skipped="{skipped}" '
                    f'tests="{tests}" time="1.0"></testsuite></testsuites>', encoding='utf-8')
    return path


@pytest.fixture
def floors(tmp_path):
    path = tmp_path / 'floors.toml'
    path.write_text('margin = 0.95\n[passed]\njob = 100\n', encoding='utf-8')
    return path


def test_a_full_run_passes(tmp_path, floors):
    assert ctc.check(_junit(tmp_path, 101, skipped=1), 'job', floors) == []
    assert ctc.check(_junit(tmp_path, 95), 'job', floors) == []  # floor(0.95 * 100) == 95


@pytest.mark.parametrize('kw, says', [
    (dict(tests=94), 'below the floor 95'),
    (dict(tests=100, skipped=6), '94 passed, below the floor'),
    (dict(tests=0), 'no test ran'),
    (dict(tests=100, failures=1), '1 failed'),
    (dict(tests=100, errors=1), '1 errored'),
])
def test_a_bad_run_fails(tmp_path, floors, kw, says):
    problems = ctc.check(_junit(tmp_path, **kw), 'job', floors)
    assert any(says in p for p in problems), problems


def test_an_unreadable_file_unknown_job_or_foreign_package_fails(tmp_path, floors):
    assert ctc.check(tmp_path / 'absent.xml', 'job', floors)
    (tmp_path / 'bad.xml').write_text('<testsuites', encoding='utf-8')
    assert ctc.check(tmp_path / 'bad.xml', 'job', floors)
    assert any('no floor' in p for p in ctc.check(_junit(tmp_path, 100), 'other', floors))
    assert any('imports from' in p for p in ctc.check(_junit(tmp_path, 100), 'job', floors, root=tmp_path))


def test_it_reads_a_real_pytest_junit_file(tmp_path, floors):
    """pytest's own --junitxml, not a hand-made one, and the script's exit status"""
    (tmp_path / 'test_probe.py').write_text('def test_a():\n    pass\n\ndef test_b():\n    assert 0\n', encoding='utf-8')
    junit = tmp_path / 'real.xml'
    run = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', f'--rootdir={tmp_path}',
                          str(tmp_path), f'--junitxml={junit}'], capture_output=True, text=True, cwd=tmp_path)
    assert run.returncode == 1, run.stdout
    assert ctc.read_counts(junit) == dict(tests=2, failures=1, errors=0, skipped=0, passed=1)
    script = subprocess.run([sys.executable, str(ROOT / 'tools' / 'check_test_count.py'), str(junit), 'job',
                             '--floors', str(floors)], capture_output=True, text=True)
    assert script.returncode == 1 and 'FAIL' in script.stdout, script.stdout


def _jobs(workflow):
    """{job id: its text} of a workflow, split at the two-space job keys under `jobs:`"""
    text = (ROOT / '.github' / 'workflows' / workflow).read_text(encoding='utf-8').replace('\r\n', '\n')
    body = text.split('\njobs:\n', 1)[1]
    return dict(re.findall(r'^  ([\w-]+):\n((?:(?:    .*|)\n)*)', body, re.M))


def test_every_pytest_job_checks_its_count():
    """each workflow job that runs pytest writes junit.xml and checks it against its own row, and every row is a job"""
    cfg = tomllib.loads((ROOT / 'tools' / 'test-floors.toml').read_text(encoding='utf-8'))
    assert 0.5 <= cfg['margin'] < 1, cfg['margin']
    checked = set()
    for workflow in ('ci.yml', 'fuzz.yml'):
        for job, text in _jobs(workflow).items():
            if 'python -m pytest' not in text:
                continue
            assert re.search(r'python -m pytest -q --junitxml=junit\.xml\b', text), f'{workflow} {job}'
            assert re.search(rf'python tools/check_test_count\.py junit\.xml {re.escape(job)}\n', text), f'{workflow} {job}'
            checked.add(job)
    assert checked == set(cfg['passed']) == {'gate', 'gate-gmpy2', 'fuzz'}, checked
