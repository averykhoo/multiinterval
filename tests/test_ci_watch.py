"""
tools/ci_watch.sh, the watch after a push, against a stub `gh` on PATH and a throwaway git repo
(never GitHub): it ends when every run of the commit has finished (IV-43), it does not wait for a
fuzz run that fuzz.yml's paths-ignore skipped (IV-27), it counts only the push runs of its own commit
(Dependabot and other runs listed with that sha do not hold it open) and judges the paths-ignore on the
whole pushed range (IV-59), and a failing gh is reported, not swallowed (IV-43). CI_WATCH_SCRIPT points the tests at another copy of the script (a sabotage check).
"""
import os
import shutil
import stat
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(os.environ.get('CI_WATCH_SCRIPT', ROOT / 'tools' / 'ci_watch.sh'))


def _bash():
    for cand in (r'C:\Program Files\Git\bin\bash.exe', shutil.which('bash')):
        if cand and Path(cand).exists():
            return cand
    return None


BASH = _bash()
pytestmark = pytest.mark.skipif(BASH is None,
                                reason='needs bash')

# the stub: `run list` prints $STUB/runs (lines `id sha event status conclusion name`; @SHA@ is the
# commit's sha, which _run fills in) (or fails when $STUB/fail exists, or serves the
# $STUB/runs.<n> file of its n-th call while one exists); `run view` prints a failed log
GH = r'''#!/usr/bin/env bash
n=$(cat "$STUB/calls" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$STUB/calls"
if [ "$1 $2" = "run list" ]; then
    if [ -e "$STUB/fail" ]; then echo "HTTP 502: bad gateway" >&2; exit 1; fi
    if [ -e "$STUB/runs.$n" ]; then f="$STUB/runs.$n"; else f="$STUB/runs"; fi
    # gh gives an in-progress run conclusion "" (not null); jq's `// "-"` keeps "", an explicit == "" test maps it.
    # emulated here, as no jq is assumed: a `-` in the file is such a run
    while read -r id sha ev st c name; do
        [ -n "$id" ] || continue
        if [ "$c" = - ]; then c=""; fi
        case "$*" in *'== ""'*) [ -n "$c" ] || c=- ;; esac
        echo "$id $sha $ev $st $c $name"
    done < "$f"
elif [ "$1 $2" = "run view" ]; then
    printf 'fuzz\tTest\t2026-01-01T00:00:00.0Z FAILED tests/test_x.py::test_y\n'
fi
exit 0
'''


def _git(repo, *args):
    subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)


def _git_out(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _make(tmp_path, files):
    repo = tmp_path / 'repo'
    repo.mkdir()
    stub = tmp_path / 'stub'
    stub.mkdir()
    gh = stub / 'gh'
    gh.write_text(GH, encoding='utf-8', newline='\n')
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    _git(repo, 'init', '-q')
    _git(repo, 'config', 'user.email', 't@t')
    _git(repo, 'config', 'user.name', 't')
    _git(repo, 'config', 'commit.gpgsign', 'false')
    for name in files:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text('x\n', encoding='utf-8')
    _git(repo, 'add', '-A')
    _git(repo, 'commit', '-q', '-m', 'c')
    return repo, stub


def _start(repo, stub, runs, args=('HEAD',), **env):
    """the watch, started, its output going to files: with pipes, a bash that outlives a kill keeps them open and
    the wait for their end never returns (both windows CI jobs hung an hour here, 2026-12-22: IV-26)"""
    (stub / 'runs').write_text(runs.replace('@SHA@', _git_out(repo, 'rev-parse', 'HEAD')), encoding='utf-8',
                               newline='\n')
    e = dict(os.environ, STUB=str(stub), PATH=str(stub) + os.pathsep + os.environ['PATH'], GH_TOKEN='t',
             CI_WATCH_POLL='0.2', **{'CI_WATCH_GRACE': '1', **env})
    with open(stub / 'out', 'wb') as out, open(stub / 'err', 'wb') as err:
        return subprocess.Popen([BASH, str(SCRIPT), *args], cwd=repo, env=e, stdin=subprocess.DEVNULL, stdout=out,
                                stderr=err)


def _text(stub, name):
    return (stub / name).read_text(encoding='utf-8', errors='replace')


def _end(p, stub, timeout):
    """its result once it ends by itself. one that does not is told to by the stub: every later poll fails"""
    try:
        p.wait(timeout)
    except subprocess.TimeoutExpired:
        (stub / 'fail').write_text('', encoding='utf-8')
        try:
            p.wait(15)
        except subprocess.TimeoutExpired:
            p.kill()
        pytest.fail(f'ci_watch did not end within {timeout}s: {_text(stub, "out")[-400:]!r}')
    return subprocess.CompletedProcess(p.args, p.returncode, _text(stub, 'out'), _text(stub, 'err'))


def _run(repo, stub, runs, args=('HEAD',), timeout=25, **env):
    return _end(_start(repo, stub, runs, args, **env), stub, timeout)


def L(id_, name, status, conclusion='-', event='push', sha='@SHA@'):
    return f'{id_} {sha} {event} {status} {conclusion} {name}\n'


CI_OK = L(11, 'ci', 'completed', 'success')
DONE = CI_OK + L(12, 'fuzz', 'completed', 'success')
FUZZ_OPEN = L(12, 'fuzz', 'in_progress')


def test_both_runs_finished_ends_green(tmp_path):
    repo, stub = _make(tmp_path, ['a.py'])
    p = _run(repo, stub, DONE)
    assert p.returncode == 0, p.stdout + p.stderr
    assert 'ci run 11: success' in p.stdout and 'fuzz run 12: success' in p.stdout


def test_notices_the_runs_finishing_after_polls(tmp_path):
    repo, stub = _make(tmp_path, ['a.py'])
    sha = _git_out(repo, 'rev-parse', 'HEAD')
    for n, txt in ((1, L(11, 'ci', 'in_progress') + FUZZ_OPEN), (2, CI_OK + FUZZ_OPEN)):
        (stub / f'runs.{n}').write_text(txt.replace('@SHA@', sha), encoding='utf-8', newline='\n')
    p = _run(repo, stub, DONE)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.count('run(s) seen') >= 3  # a heartbeat per poll


def test_red_run_is_reported_and_saved(tmp_path):
    repo, stub = _make(tmp_path, ['a.py'])
    p = _run(repo, stub, CI_OK + L(12, 'fuzz', 'completed', 'failure'))
    assert p.returncode == 1, p.stdout + p.stderr
    assert 'fuzz run 12: failure' in p.stdout
    assert (repo / '.scratch' / 'ci' / '12' / 'failed.log').exists()


@pytest.mark.parametrize('files', [['README.md'], ['docs/x/y.md', 'references/r.txt'], ['context.toml', 'docs/ledger/l.txt']])
def test_paths_ignored_commit_does_not_wait_for_fuzz(tmp_path, files):
    repo, stub = _make(tmp_path, files)
    p = _run(repo, stub, CI_OK, CI_WATCH_GRACE='100')
    assert p.returncode == 0, p.stdout + p.stderr
    assert 'no fuzz run expected' in p.stdout


def test_a_source_file_still_waits_for_fuzz(tmp_path):
    repo, stub = _make(tmp_path, ['README.md', 'multiinterval/a.py'])
    # fuzz still open: the watch keeps polling, well past the 1 s grace, and ends once fuzz has
    p = _start(repo, stub, CI_OK + FUZZ_OPEN)
    end = time.monotonic() + 60
    try:
        start = time.monotonic()
        while p.poll() is None and time.monotonic() < end and (
                _text(stub, 'out').count('2 run(s) seen, 1 open') < 5 or time.monotonic() - start < 3):
            time.sleep(0.1)
        seen, code = _text(stub, 'out'), p.poll()
    finally:
        (stub / 'runs.tmp').write_text(DONE.replace('@SHA@', _git_out(repo, 'rev-parse', 'HEAD')), encoding='utf-8',
                                       newline='\n')
        for _ in range(50):  # windows refuses to replace a file the stub has open
            try:
                os.replace(stub / 'runs.tmp', stub / 'runs')
                break
            except PermissionError:
                time.sleep(0.05)
        done = _end(p, stub, 25)
    assert code is None and seen.count('2 run(s) seen, 1 open') >= 5, seen
    assert done.returncode == 0 and 'fuzz run 12: success' in done.stdout, done.stdout + done.stderr


def test_missing_fuzz_run_is_given_up_after_the_grace(tmp_path):
    # a push range github skipped though this commit's own files are source: the backstop
    repo, stub = _make(tmp_path, ['multiinterval/a.py'])
    p = _run(repo, stub, CI_OK)
    assert p.returncode == 3, p.stdout + p.stderr
    assert 'only 1 of 2 run(s) appeared' in p.stdout


def test_explicit_count_is_kept(tmp_path):
    repo, stub = _make(tmp_path, ['README.md'])
    p = _run(repo, stub, DONE, args=('HEAD', '2'))
    assert p.returncode == 0 and 'waiting for 2 run(s)' in p.stdout


def test_failing_gh_is_reported_and_ends_the_watch(tmp_path):
    repo, stub = _make(tmp_path, ['a.py'])
    (stub / 'fail').write_text('', encoding='utf-8')
    p = _run(repo, stub, DONE, CI_WATCH_MAXFAIL='3')
    assert p.returncode == 2, p.stdout + p.stderr
    assert 'gh failed' in p.stdout and 'HTTP 502' in p.stdout and 'giving up' in p.stdout


def test_runs_that_are_not_this_commits_push_do_not_hold_the_watch_open(tmp_path):
    # IV-59: Dependabot Updates (event dynamic, a name with a space), a pull_request run and a push run of
    # another commit all turn up in `gh run list --commit`; none of them is waited for
    repo, stub = _make(tmp_path, ['a.py'])
    noise = (L(21, 'Dependabot Updates', 'in_progress', event='dynamic')
             + L(22, 'ci', 'queued', event='pull_request')
             + L(23, 'ci', 'in_progress', sha='0' * 40))
    p = _run(repo, stub, DONE + noise, timeout=15)
    assert p.returncode == 0, p.stdout + p.stderr
    assert '2 run(s) seen, 0 open' in p.stdout
    assert 'Dependabot' not in p.stdout


def test_a_commit_whose_only_runs_are_dispatched_finishes_with_their_verdicts(tmp_path):
    # D-128: an auto-merged commit (GITHUB_TOKEN) has no push run; ci and fuzz are dispatched on master
    repo, stub = _make(tmp_path, ['a.py'])
    runs = (L(31, 'ci', 'completed', 'success', event='workflow_dispatch')
            + L(32, 'fuzz', 'completed', 'success', event='workflow_dispatch'))
    p = _run(repo, stub, runs, timeout=15)
    assert p.returncode == 0, p.stdout + p.stderr
    assert 'ci run 31: success' in p.stdout and 'fuzz run 32: success' in p.stdout
    assert '2 run(s) seen, 0 open' in p.stdout


def test_a_source_file_earlier_in_the_pushed_range_still_waits_for_fuzz(tmp_path):
    # IV-59: the tip commit is docs only, but the range base..sha holds source: fuzz is expected
    repo, stub = _make(tmp_path, ['README.md'])
    base = _git_out(repo, 'rev-parse', 'HEAD')
    for name in ('multiinterval/a.py', 'n.md', 'n2.md'):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text('y\n', encoding='utf-8')
        _git(repo, 'add', '-A')
        _git(repo, 'commit', '-q', '-m', 'docs')
    p = _run(repo, stub, CI_OK, CI_WATCH_BASE=base)
    assert p.returncode == 3 and 'waiting for 2 run(s)' in p.stdout, p.stdout + p.stderr
    # the two docs commits alone as the range: no fuzz run expected
    p = _run(repo, stub, CI_OK, CI_WATCH_BASE=_git_out(repo, 'rev-parse', 'HEAD~2'), CI_WATCH_GRACE='100')
    assert p.returncode == 0 and 'no fuzz run expected' in p.stdout, p.stdout + p.stderr


def test_an_in_progress_run_with_an_empty_conclusion_keeps_the_watch_open(tmp_path):
    """gh lists an in-progress run with conclusion "" (not null): it must not fall out of the list (found on
    cf54a21: "2 run(s) seen, 0 open" while fuzz ran). the stub gives "" as gh does"""
    repo, stub = _make(tmp_path, ['a.py'])
    sha = _git_out(repo, 'rev-parse', 'HEAD')
    (stub / 'runs.1').write_text((CI_OK + FUZZ_OPEN).replace('@SHA@', sha), encoding='utf-8', newline='\n')
    p = _run(repo, stub, DONE)
    assert p.returncode == 0, p.stdout + p.stderr
    assert '2 run(s) seen, 1 open' in p.stdout, p.stdout
