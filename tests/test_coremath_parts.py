"""
tools/coremath.py's resumable full check: parts, their id, and the job count by CPU load

the full check itself is manual and takes hours (`tools/coremath.py check`); these tests run it on a
stubbed handful of inputs, in this process, with the parts folder and the run table in a temporary directory.
"""
import hashlib
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location('coremath_parts', ROOT / 'tools' / 'coremath.py')
cm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cm)


@pytest.fixture
def rig(tmp_path, monkeypatch):
    """a check over 'exp' of 7 inputs and 'log' of 3, 3 per part: parts exp-0..2 and log-0; the chunk call
    is a counter that can be told to die on its Nth call"""
    monkeypatch.setattr(cm, 'PARTS', tmp_path / 'parts')
    monkeypatch.setattr(cm, 'RUNS', tmp_path / 'runs.tsv')
    monkeypatch.setattr(cm, 'CHUNK', 3)
    monkeypatch.setattr(cm, 'source_id', lambda: 'src0')
    monkeypatch.setattr(cm, '_git', lambda *a: '')
    monkeypatch.setattr(cm, 'closure', lambda *a: [])
    data = {'exp': [float(i) for i in range(7)], 'log': [1.0, 2.0, 3.0]}
    monkeypatch.setattr(cm, 'inputs', lambda name: [(0, 'b', data[name])])
    state = {'calls': [], 'die_at': None, 'bad': set()}

    def chunk(job):
        name, operands = job
        if state['die_at'] is not None and len(state['calls']) == state['die_at']:
            raise KeyboardInterrupt
        state['calls'].append((name, operands[0]))
        bad = [f'{name} {operands[0]}: wrong'] if (name, operands[0]) in state['bad'] else []
        return name, len(operands), bad, []
    monkeypatch.setattr(cm, '_check_chunk', chunk)
    state['dir'] = tmp_path
    return state


def rows(rig):
    return [r.split('\t') for r in (rig['dir'] / 'runs.tsv').read_text(encoding='utf-8').splitlines()]


def test_a_complete_run_stores_every_part_and_writes_one_row(rig):
    assert cm.check(1, ['exp', 'log']) == 0
    assert len(rig['calls']) == 4
    folder = next((rig['dir'] / 'parts').iterdir())
    assert sorted(p.name for p in folder.glob('*.json')) == ['exp-0.json', 'exp-1.json', 'exp-2.json', 'log-0.json']
    (row,) = rows(rig)
    assert row[4] == 'exp,log' and row[5] == '10' and row[6] == '0' and row[10] == '0'


def test_a_stopped_run_resumes_from_the_parts_not_done(rig):
    rig['die_at'] = 2
    with pytest.raises(KeyboardInterrupt):
        cm.check(1, ['exp', 'log'])
    assert len(rig['calls']) == 2 and not (rig['dir'] / 'runs.tsv').exists()  # no row for a part of a run
    rig['die_at'], rig['calls'][:] = None, []
    assert cm.check(1, ['exp', 'log']) == 0
    assert rig['calls'] == [('exp', 6.0), ('log', 1.0)]  # only the two not stored
    (row,) = rows(rig)
    assert row[5] == '10' and row[10] == '2'  # the same total as a whole run, 2 parts taken from the first


def test_a_part_of_another_source_id_is_not_counted(rig, monkeypatch):
    cm.check(1, ['exp', 'log'])
    rig['calls'][:] = []
    monkeypatch.setattr(cm, 'source_id', lambda: 'src1')
    cm.check(1, ['exp', 'log'])
    assert len(rig['calls']) == 4


def test_a_part_of_other_operands_or_a_torn_file_is_rerun(rig):
    cm.check(1, ['exp', 'log'])
    folder = next((rig['dir'] / 'parts').iterdir())
    (folder / 'exp-1.json').write_text('{"key": "x', encoding='utf-8')  # torn
    stored = json.loads((folder / 'log-0.json').read_text(encoding='utf-8'))
    stored['key'] = 'not-these-operands'
    (folder / 'log-0.json').write_text(json.dumps(stored), encoding='utf-8')
    rig['calls'][:] = []
    cm.check(1, ['exp', 'log'])
    assert sorted(rig['calls']) == [('exp', 3.0), ('log', 1.0)]


def test_a_stored_mismatch_still_fails_the_resumed_run(rig):
    rig['bad'].add(('exp', 3.0))
    assert cm.check(1, ['exp']) == 1
    rig['calls'][:] = []
    assert cm.check(1, ['exp']) == 1  # taken from the stored part, not hidden by it
    assert rig['calls'] == []
    assert rows(rig)[1][6] == '1'


def test_fresh_ignores_the_stored_parts(rig):
    cm.check(1, ['log'])
    rig['calls'][:] = []
    cm.check(1, ['log'], fresh=True)
    assert len(rig['calls']) == 1


def test_save_part_leaves_no_partial_file(tmp_path, monkeypatch):
    def boom(src, dst):
        raise OSError('killed before the rename')
    monkeypatch.setattr(cm.os, 'replace', boom)
    with pytest.raises(OSError):
        cm.save_part(tmp_path, 'exp', 0, [1.0], [], [], 1.0)
    assert cm.load_part(tmp_path, 'exp', 0, [1.0]) is None  # the final name never held a half-written part


def test_source_id_follows_the_evaluator_source_and_the_manifest(tmp_path, monkeypatch):
    for rel, text in (('multiinterval/elementary.py', 'x = 0\n'),  # no import of ops: only the named term covers it
                      ('multiinterval/ops.py', 'x = 1\n')):
        (tmp_path / rel).parent.mkdir(exist_ok=True)
        (tmp_path / rel).write_text(text, encoding='utf-8')
    manifest = tmp_path / 'MANIFEST.tsv'
    manifest.write_text('# commit abc\n', encoding='utf-8')
    monkeypatch.setattr(cm, 'ROOT', tmp_path)
    monkeypatch.setattr(cm, 'MANIFEST', manifest)
    first = cm.source_id()
    assert cm.source_id() == first
    (tmp_path / 'multiinterval/ops.py').write_text('x = 2\n', encoding='utf-8')  # pown's descriptors
    second = cm.source_id()
    manifest.write_text('# commit abd\n', encoding='utf-8')
    assert len({first, second, cm.source_id()}) == 3


@pytest.mark.parametrize('busy, cores, mine, want', [
    (0.0, 8, 0, 7),  # idle: all but one core
    (0.5, 8, 0, 3),  # others use 4: 8 - 4 - 1
    (0.5, 8, 4, 7),  # the same load is our own 4 workers: others use none
    (1.0, 8, 0, 1),  # saturated: one worker, never none
    (0.2, 1, 0, 1),
])
def test_pick_jobs_by_load(busy, cores, mine, want):
    assert cm.pick_jobs(busy, cores, mine) == want


def test_cpu_busy_is_a_fraction():
    assert 0.0 <= cm.cpu_busy(0.05) <= 1.0


def test_source_id_follows_the_harness_source(tmp_path, monkeypatch):
    for rel in ('multiinterval/elementary.py', 'multiinterval/ops.py'):
        (tmp_path / rel).parent.mkdir(exist_ok=True)
        (tmp_path / rel).write_text('x = 0\n', encoding='utf-8')
    manifest = tmp_path / 'MANIFEST.tsv'
    manifest.write_text('# commit abc\n', encoding='utf-8')
    monkeypatch.setattr(cm, 'ROOT', tmp_path)
    monkeypatch.setattr(cm, 'MANIFEST', manifest)
    first = cm.source_id()
    monkeypatch.setattr(cm, '_oracle', lambda: None)
    assert cm.source_id() != first


# ---- fetch: the pinned files from this repo's release ----------------------------------------------------------

COMMIT = 'abcdef0123' * 4


@pytest.fixture
def release(tmp_path, monkeypatch):
    """a two-file pin whose archive is served by a stub: `serve(files)` sets the members, `urls` what was asked"""
    good = {'exp': b'0x1p+0\n', 'log': b'0x1p+1\n'}
    monkeypatch.setattr(cm, 'CACHE', tmp_path / 'cache')
    monkeypatch.setattr(cm, 'FILES', tuple(good))
    monkeypatch.setattr(cm, 'read_manifest', lambda: (
        COMMIT, {name: (hashlib.sha256(data).hexdigest(), False) for name, data in good.items()}))
    urls = []

    def serve(files):
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode='w:gz') as archive:
            for name, data in files.items():
                info = tarfile.TarInfo(f'{COMMIT}/{name}.wc')
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        monkeypatch.setattr(cm, '_get', lambda url: urls.append(url) or out.getvalue())
    serve(good)
    return good, serve, urls


def test_fetch_takes_every_file_from_one_archive_of_our_release(release):
    good, _, urls = release
    for name, data in good.items():
        assert cm.cached(name).read_bytes() == data
    assert urls == ['https://github.com/averykhoo/multiinterval/releases/download/coremath-abcdef0/'
                    'core-math-worst-cases-abcdef0.tar.gz']


@pytest.mark.parametrize('files', [{'exp': b'0x1p+0\n', 'log': b'other'}, {'exp': b'0x1p+0\n'}],
                         ids=['wrong bytes', 'missing'])
def test_fetch_refuses_an_archive_that_is_not_the_manifest_s(release, files):
    _, serve, _ = release
    serve(files)
    with pytest.raises(SystemExit, match='log'):
        cm.cached('log')
    assert not (cm.CACHE / COMMIT / 'log.wc').exists()


def test_a_cached_file_with_other_bytes_is_refused(release):
    path = cm.cached('exp')
    path.write_bytes(b'other')
    with pytest.raises(SystemExit, match='sha256'):
        cm.cached('exp')


def test_pin_writes_the_archive_fetch_reads_and_refuses_a_web_page(release, tmp_path, monkeypatch):
    good, _, _ = release
    (tmp_path / 'LICENSE.core-math').write_text('MIT')
    monkeypatch.setattr(cm, 'DATA', tmp_path)
    monkeypatch.setattr(cm, 'MANIFEST', tmp_path / 'MANIFEST.tsv')
    monkeypatch.setattr(cm, '_get', lambda url: b'<html>busy server</html>')
    with pytest.raises(SystemExit, match='web page'):
        cm.pin(COMMIT)
    assert not cm.MANIFEST.exists()
    monkeypatch.setattr(cm, '_get', lambda url: good[url.split('/')[-2]] if url.endswith('.wc') else b'#pragma once')
    assert cm.pin(COMMIT) == 0
    archive = (cm.CACHE / 'core-math-worst-cases-abcdef0.tar.gz').read_bytes()
    monkeypatch.setattr(cm, 'CACHE', tmp_path / 'fresh')
    monkeypatch.setattr(cm, '_get', lambda url: archive)
    assert {name: cm.cached(name).read_bytes() for name in good} == good
