"""
CORE-MATH's binary64 worst cases against `multiinterval.elementary`, a manual tool (never run by CI)

CORE-MATH (https://gitlab.inria.fr/core-math/core-math, MIT) keeps, per function, a file of inputs that
are hard to round (`src/binary64/<f>/<f>.wc`: hex floats, `x,y` for two operands, `#` lines heading
blocks). the files hold inputs only; the expected values here come from MPFR (gmpy2, 53 bits, the
binary64 exponent range, subnormals), which is CORE-MATH's own reference. what the cases catch, and what
they cannot, is `references/test-vector-sources.md` §3h.

    $PY tools/coremath.py fetch              # download the pinned files (this repo's copy), check sha256
    $PY tools/coremath.py sample [--check]   # (re)write tests/coremath/*.tsv, or check they are current
    $PY tools/coremath.py check [--jobs N|auto] [--only exp,log] [--fresh]   # every input, three directions
    $PY tools/coremath.py status             # what changed since the last full check
    $PY tools/coremath.py pin [<commit>]     # move the pin (master by default): rewrites the manifest

the cache is `.scratch/coremath-cache/<commit>/` (gitignored, kept between sessions: `CLAUDE.md`), or the
directory `MULTIINTERVAL_COREMATH_CACHE` names (a worktree reads the main checkout's cache that way). the
pin and every file's sha256 are `tests/coremath/MANIFEST.tsv`; a file whose bytes differ is refused.
the pinned files come from this repo's own GitHub release `coremath-<7 digits of the pin>` (D-185), one archive;
gitlab.inria.fr is asked only by `status` (is there a newer CORE-MATH?) and `pin`, which also writes the archive
for the new pin's release.
pown has no file of its own: its rows are pow.wc's with an integral exponent (`DERIVED`), through pown's
own descriptors (`ops._power_descriptor`), so `status`'s scalar closure does not cover it.
a check is resumable: it is split into parts of 2000 inputs of one function, each stored (atomically, as it
finishes) in `.scratch/coremath-parts/<pin>-<source id>/`, so a stopped run (a tool's time limit, a reboot) is
run again and does only the parts not stored. the id is a hash of the scalar evaluator's files (`closure`
and `ops.py`), the manifest and the chunk size: a part of other code or another pin is never counted, and
`--fresh` ignores the stored ones. `--jobs auto` sizes the workers by the CPU's load, re-sampled every 30 s:
the cores others are not using, less one (at least 1).
the gate runs only the vendored sample (`tests/test_coremath.py`); `check` runs everything and appends
its verdict to `references/coremath-runs.tsv`, which `status` reads.
"""
import argparse
import ast
import hashlib
import inspect
import io
import json
import math
import multiprocessing
import os
import random
import subprocess
import sys
import tarfile
import time
import urllib.request
from datetime import datetime
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'tests' / 'coremath'
MANIFEST = DATA / 'MANIFEST.tsv'
RUNS = ROOT / 'references' / 'coremath-runs.tsv'  # prose to the ledger: a check's row stales no gate run
CACHE = Path(os.environ.get('MULTIINTERVAL_COREMATH_CACHE') or ROOT / '.scratch' / 'coremath-cache')
REPO = 'https://gitlab.inria.fr/core-math/core-math'
API = 'https://gitlab.inria.fr/api/v4/projects/35719'
RELEASES = 'https://github.com/averykhoo/multiinterval/releases/download'  # our copy of the pinned files
# the full check's stored parts (gitignored, rebuildable): one folder per pin and scalar-evaluator source
PARTS = ROOT / '.scratch' / 'coremath-parts'
CHUNK = 2000  # inputs per part

# our functions with a CORE-MATH binary64 file. the three of two operands go through the scalar calls
# the set layer uses: atan2 through `rounded_angle`, hypot through sqrt of the exact x*x + y*y, pow
# through `rounded_pow`
UNARY = ('exp', 'exp2', 'exp10', 'expm1', 'log', 'log2', 'log10', 'log1p', 'sin', 'cos', 'tan', 'asin', 'acos',
         'atan', 'sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh', 'cbrt')
BINARY = ('atan2', 'hypot', 'pow')
# rows taken from another function's file: pown's are pow.wc's with an integral exponent, its hard cases
# (2026-10-03, Q18: to nearest pown is correctly rounded, so libm's `float ** int` would go red here)
DERIVED = {'pown': 'pow'}
FUNCTIONS = UNARY + BINARY + tuple(DERIVED)
FILES = UNARY + BINARY  # the pinned files

# the sample: every row of a block up to WHOLE rows, PER_BLOCK seeded rows of a bigger one, and these
# blocks whole whatever their size (atan's ±2^e block is the one that drives the loop past 512 bits)
WHOLE = 300
PER_BLOCK = 200
WHOLE_BLOCKS = {'atan': ('the following are +/-2^e',)}


# ---- the files ---------------------------------------------------------------------------------------

def read_manifest():
    """(commit, {name: (sha256, symmetric)})"""
    commit, files = None, {}
    for line in MANIFEST.read_text(encoding='utf-8').splitlines():
        if line.startswith('# commit '):
            commit = line.split()[2]
        elif line and not line.startswith('#'):
            name, digest, symmetric = line.split('\t')
            files[name] = (digest, symmetric == 'symmetric')
    return commit, files


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def _raw(commit: str, path: str) -> bytes:
    data = _get(f'{REPO}/-/raw/{commit}/{path}')
    if data.lstrip()[:1] == b'<':  # the site's "busy server" page comes with status 200
        raise SystemExit(f'{REPO}: a web page came instead of {path}; try again later')
    return data


def archive_name(commit: str) -> str:
    return f'core-math-worst-cases-{commit[:7]}.tar.gz'


def _download(commit: str, files) -> None:
    """the pinned files the cache lacks, from this repo's release: a file enters the cache only with the
    manifest's sha256"""
    url = f'{RELEASES}/coremath-{commit[:7]}/{archive_name(commit)}'
    folder = CACHE / commit
    folder.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(_get(url)), mode='r:gz') as archive:
        for name in FILES:
            path = folder / f'{name}.wc'
            if path.exists():
                continue
            try:
                member = archive.extractfile(f'{commit}/{name}.wc')
            except KeyError:
                member = None
            if member is None:
                raise SystemExit(f'{url}: no {commit}/{name}.wc in it')
            data = member.read()
            digest = hashlib.sha256(data).hexdigest()
            if digest != files[name][0]:
                raise SystemExit(f'{url}: {name}.wc has sha256 {digest}, not the manifest\'s {files[name][0]}')
            path.with_suffix('.part').write_bytes(data)
            path.with_suffix('.part').replace(path)


def cached(name: str) -> Path:
    """the pinned file of `name` (pow's for pown), from the cache, its sha256 checked (fetched if absent)"""
    name = DERIVED.get(name, name)
    commit, files = read_manifest()
    path = CACHE / commit / f'{name}.wc'
    if not path.exists():
        _download(commit, files)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != files[name][0]:
        raise SystemExit(f'{path}: sha256 {digest} is not the manifest\'s {files[name][0]}; delete it to refetch')
    return path


def blocks(name: str):
    """[(label, [x or (x, y)]), ...] in file order: finite inputs, each block headed by its `#` lines"""
    pair = name in BINARY or name in DERIVED
    out, rows, label, heading = [], [], '(no heading)', []
    for line in cached(name).read_text(encoding='utf-8').splitlines():
        text = line.strip()
        if text.startswith('#'):
            body = text[1:].strip()
            if body and _parse(body.split('#')[0], pair) is None:  # not an empty comment nor a commented-out input
                heading.append(body)
            continue
        value = _parse(text.split('#')[0], pair)
        if value is None:
            continue
        if heading:  # the first row after `#` lines starts a block
            if rows:
                out.append((label, rows))
            rows, label, heading = [], ' / '.join(heading), []
        rows.append(value)
    if rows:
        out.append((label, rows))
    return out


def _parse(text: str, pair: bool):
    """the operand of a data line: its first hex float (a count of bits may follow it), or for a function
    of two operands its first two, comma-separated; None for anything else or a non-finite value"""
    if pair:
        parts = [p.strip() for p in text.split(',')[:2]]
        if len(parts) < 2:
            return None
    else:
        parts = text.split()[:1]
    try:
        values = tuple(float.fromhex(p) for p in parts if p)
    except (ValueError, OverflowError):
        return None
    if len(values) != (2 if pair else 1) or not all(math.isfinite(v) for v in values):
        return None
    return values if pair else values[0]


# ---- the oracle ----------------------------------------------------------------------------------------

def _oracle():
    import gmpy2
    from multiinterval.rounding import DOWN, NEAREST, UP
    modes = {DOWN: gmpy2.RoundDown, NEAREST: gmpy2.RoundToNearest, UP: gmpy2.RoundUp}
    contexts = {d: gmpy2.context(precision=53, emin=-1073, emax=1024, subnormalize=True, round=r)
                for d, r in modes.items()}
    unary = {name: getattr(gmpy2, name) for name in UNARY}
    binary = {'atan2': lambda x, y: gmpy2.atan2(y, x), 'hypot': gmpy2.hypot, 'pow': lambda x, y: x ** y,
              'pown': lambda x, y: x ** y}

    def value(name, operand, direction):
        with contexts[direction]:
            if name in binary:
                x, y = operand
                return float(binary[name](gmpy2.mpfr(x), gmpy2.mpfr(y)))
            return float(unary[name](gmpy2.mpfr(operand)))
    return value


def inside(name: str, operand) -> bool:
    """whether the scalar call takes this operand: the set layer's cases (a domain's outside, a zero
    of atan2, a base <= 0 of pow) are not the scalar's"""
    from multiinterval import elementary
    if name == 'atan2':
        return operand[0] != 0 and operand[1] != 0
    if name == 'hypot':
        return True
    if name == 'pow':
        return operand[0] > 0
    if name == 'pown':  # an integral exponent but 0 (`A ** 0` is [1] before any corner), any base but 0
        return operand[0] != 0 and operand[1] != 0 and operand[1] == int(operand[1])
    try:
        elementary._check_domain(name, Fraction(operand), None)
    except ValueError:
        return False
    return True


def ours(name: str, operand, direction: int) -> float:
    """the library's scalar answer: the call the set layer makes for an end"""
    from multiinterval import elementary
    from multiinterval.rounding import DOWN, NEAREST
    if name == 'atan2':
        x, y = operand
        q = Fraction(y) / Fraction(x)
        return elementary.rounded_angle(q, 0 if x > 0 else 2 if y > 0 else -2, direction)
    if name == 'hypot':
        x, y = operand
        return elementary.rounded('sqrt', Fraction(x) ** 2 + Fraction(y) ** 2, direction)
    if name == 'pow':
        return elementary.rounded_pow(Fraction(operand[0]), Fraction(operand[1]), direction)
    if name == 'pown':  # a float corner of `A ** n`: the nearest descriptor's value, the outward one's hooks
        from multiinterval import ops
        x, n = operand[0], int(operand[1])
        if direction == NEAREST:
            return ops._power_descriptor(n).fn(x)
        return ops._power_descriptor(n, True).rounded[0 if direction == DOWN else 1](x)
    return elementary.rounded(name, Fraction(operand), direction)


def inputs(name: str):
    """[(block index, label, operands)] of the scalar's inputs, mirrored where CORE-MATH mirrors them"""
    symmetric = read_manifest()[1][DERIVED.get(name, name)][1] and name in UNARY  # hypot's sign is the square's
    out = []
    for i, (label, rows) in enumerate(blocks(name)):
        if symmetric:
            rows = rows + [-x for x in rows]
        seen, kept = set(), []
        for row in rows:
            if row not in seen and inside(name, row):
                seen.add(row)
                kept.append(row)
        out.append((i, label, kept))
    return out


# ---- the sample ------------------------------------------------------------------------------------------

def _hex(operand) -> str:
    return ','.join(v.hex() for v in operand) if isinstance(operand, tuple) else operand.hex()


def sample_text(name: str) -> str:
    from multiinterval.rounding import DOWN, NEAREST, UP
    value = _oracle()
    commit, files = read_manifest()
    source = DERIVED.get(name, name)
    lines = [f'# CORE-MATH {commit} src/binary64/{source}/{source}.wc (sha256 {files[source][0]}), MIT: LICENSE.core-math',
             f'# written by tools/coremath.py sample: every row of a block of <= {WHOLE}, {PER_BLOCK} seeded rows of a '
             f'bigger one{", sign mirrored" if files[source][1] else ""}'
             f'{", the rows with an integral exponent" if name in DERIVED else ""}; expected values from MPFR',
             '# do not edit: tools/coremath.py sample --check']
    rows = []
    for i, label, kept in inputs(name):
        whole = len(kept) <= WHOLE or any(w in label for w in WHOLE_BLOCKS.get(name, ()))
        chosen = kept if whole else random.Random(f'{name}:{i}').sample(kept, PER_BLOCK)
        if not chosen:
            continue
        lines.append(f'# block {i} ({len(chosen)} of {len(kept)}): {label[:150]}')
        rows += [(operand, i) for operand in chosen]
    lines.append('# x[,y]\tdown\tnearest\tup\tblock')
    for operand, i in rows:
        down, nearest, up = (value(name, operand, d) for d in (DOWN, NEAREST, UP))
        lines.append(f'{_hex(operand)}\t{down.hex()}\t{nearest.hex()}\t{up.hex()}\t{i}')
    return '\n'.join(lines) + '\n'


def sample(check: bool) -> int:
    stale = []
    for name in FUNCTIONS:
        text, path = sample_text(name), DATA / f'{name}.tsv'
        if check:
            if not path.exists() or path.read_text(encoding='utf-8') != text:
                stale.append(name)
        else:
            path.write_text(text, encoding='utf-8', newline='\n')
            print(f'{path.relative_to(ROOT)}: {text.count(chr(10)) - text.count(chr(10) + "#") - 1} rows')
    if stale:
        print(f'the sample is not what the pinned files and the oracle give: {", ".join(stale)}')
    return 1 if stale else 0


# ---- the full check ------------------------------------------------------------------------------------------

def _check_chunk(job):
    name, operands = job
    from multiinterval import backend
    from multiinterval.rounding import DOWN, NEAREST, UP
    value, bad, slow = _oracle(), [], []
    with backend._use('python'):
        for operand in operands:
            for direction in (DOWN, NEAREST, UP):
                start = time.perf_counter()
                try:
                    got = ours(name, operand, direction)
                except Exception as exc:  # noqa: BLE001 - every failure is a finding
                    bad.append(f'{name} {_hex(operand)} {direction}: raises {exc!r}')
                    continue
                spent = time.perf_counter() - start
                if spent > 1:
                    slow.append(f'{name} {_hex(operand)} {direction}: {spent:.1f} s')
                want = value(name, operand, direction)
                if got != want:
                    bad.append(f'{name} {_hex(operand)} {direction}: ours {got.hex()}, MPFR {want.hex()}')
    return name, len(operands), bad, slow


# a part is one chunk of CHUNK inputs of one function. its result is stored as it finishes, under an id of
# the scalar evaluator's source and the CORE-MATH pin, so a stopped run resumes from the parts not done and a
# part of other code or another pin is never counted (the trap of a stale verdict)

def source_id() -> str:
    """12 hex digits of sha256 over the bytes of the scalar evaluator's closure, `ops.py` (pown's descriptors,
    which the closure misses), the manifest (the pin and every file's sha256), the chunk size and the source of
    `ours`, `_oracle` and `inputs`"""
    digest = hashlib.sha256(f'chunk {CHUNK}\n'.encode())
    for rel in sorted({*closure(), 'multiinterval/ops.py'}):
        digest.update(rel.encode() + b'\0' + (ROOT / rel).read_bytes() + b'\0')
    digest.update(MANIFEST.read_bytes())
    for fn in (ours, _oracle, inputs):  # the harness and the oracle too: a fix to them stales the parts
        digest.update(inspect.getsource(fn).encode())
    return digest.hexdigest()[:12]


def parts_dir(sid: str) -> Path:
    return PARTS / f'{read_manifest()[0][:12]}-{sid}'


def _operands_key(operands) -> str:
    return hashlib.sha256('\n'.join(_hex(o) for o in operands).encode()).hexdigest()[:16]


def load_part(folder: Path, name: str, k: int, operands):
    """the stored result of part (name, k) if it is there, whole, and of exactly these operands, else None"""
    path = folder / f'{name}-{k}.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if (not isinstance(data, dict) or data.get('key') != _operands_key(operands) or data.get('inputs') != len(operands)
            or not isinstance(data.get('bad'), list) or not isinstance(data.get('slow'), list)):
        return None
    return data


def save_part(folder: Path, name: str, k: int, operands, bad, slow, seconds: float) -> None:
    """write part (name, k) whole or not at all: a temporary file in the same folder, then a rename"""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'{name}-{k}.json'
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps({'key': _operands_key(operands), 'inputs': len(operands), 'bad': bad, 'slow': slow,
                               'finished_after_s': round(seconds, 2)}), encoding='utf-8')
    os.replace(tmp, path)


def cpu_busy(interval: float = 0.5) -> float:
    """the fraction (0..1) of all cores busy over `interval` seconds, any process's, from the standard library
    alone (psutil is not in the env); 0.0 where it cannot be read"""
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes

        def times():
            idle, kernel, user = (wintypes.FILETIME() for _ in range(3))
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
                return None
            return tuple((t.dwHighDateTime << 32) | t.dwLowDateTime for t in (idle, kernel, user))
        before = times()
        time.sleep(interval)
        after = times()
        if before is None or after is None:
            return 0.0
        idle = after[0] - before[0]
        total = (after[1] - before[1]) + (after[2] - before[2])  # kernel time includes idle
        return min(1.0, max(0.0, 1 - idle / total)) if total > 0 else 0.0
    try:
        return min(1.0, os.getloadavg()[0] / (os.cpu_count() or 1))
    except (OSError, AttributeError):
        return 0.0


def pick_jobs(busy: float, cores: int, mine: int) -> int:
    """workers to run now: the cores no one else is using, less one core left for the others. `busy` is
    the machine's busy fraction, `mine` the workers of ours running while it was sampled (their load is not
    others'). at least 1: a busy laptop slows the check, it does not stop it"""
    others = max(0.0, busy * cores - mine)
    return max(1, min(cores - 1, int(cores - others - 1 + 1e-9)))


def check(jobs, only, fresh: bool = False) -> int:
    """`jobs` is a count, or 'auto' (`pick_jobs`, re-sampled every 30 s)"""
    names = only or FUNCTIONS
    started, t0 = datetime.now(), time.perf_counter()
    folder = parts_dir(source_id())
    work = []
    for name in names:
        operands = [o for _, _, kept in inputs(name) for o in kept]
        work += [(name, k, operands[i:i + CHUNK]) for k, i in enumerate(range(0, len(operands), CHUNK))]
    totals, bad, slow, done, resumed, pending = {}, [], [], 0, 0, []
    for name, k, operands in work:
        part = None if fresh else load_part(folder, name, k, operands)
        if part is None:
            pending.append((name, k, operands))
            continue
        totals[name] = totals.get(name, 0) + part['inputs']
        bad += part['bad']
        slow += part['slow']
        done += 1
        resumed += 1
    if resumed:
        print(f'  resuming: {resumed} of {len(work)} parts are stored for this source and pin ({folder.name})', flush=True)

    def finish(name, k, operands, result):
        nonlocal done
        _, n, b, s = result
        save_part(folder, name, k, operands, b, s, time.perf_counter() - t0)
        totals[name] = totals.get(name, 0) + n
        bad.extend(b)
        slow.extend(s)
        done += 1
        if done % 50 == 0 or done == len(work):
            print(f'  {done} of {len(work)} chunks, {sum(totals.values())} inputs, {len(bad)} mismatches, '
                  f'{time.perf_counter() - t0:.0f} s', flush=True)

    cores = os.cpu_count() or 1
    if jobs == 1:  # in this process: no pool to start, and a test can stub the chunk call
        for name, k, operands in pending:
            finish(name, k, operands, _check_chunk((name, operands)))
    elif pending:
        auto = jobs == 'auto'
        workers = cores if auto else jobs
        target, sampled, running = 1 if auto else jobs, -1e9, {}
        todo = list(reversed(pending))
        with multiprocessing.Pool(workers) as pool:
            while todo or running:
                if auto and time.perf_counter() - sampled > 30:
                    target = pick_jobs(cpu_busy(), cores, len(running))
                    sampled = time.perf_counter()
                while todo and len(running) < target:
                    name, k, operands = todo.pop()
                    running[(name, k)] = (operands, pool.apply_async(_check_chunk, ((name, operands),)))
                for key in [key for key, (_, r) in running.items() if r.ready()]:
                    operands, r = running.pop(key)
                    finish(key[0], key[1], operands, r.get())
                time.sleep(0.2)
    seconds = time.perf_counter() - t0
    for name in names:
        print(f'{name}: {totals.get(name, 0)} inputs x3')
    for line in bad[:50] + slow[:20]:
        print('  ' + line)
    inputs_n = sum(totals.values())
    print(f'{inputs_n} inputs, {3 * inputs_n} calls, {len(bad)} mismatches, {len(slow)} over 1 s, {seconds:.0f} s')
    head = _git('rev-parse', '--short', 'HEAD')
    dirty = 'dirty' if _git('status', '--porcelain', '--', *closure()) else 'clean'
    commit = read_manifest()[0]
    with RUNS.open('a', encoding='utf-8', newline='\n') as out:
        out.write(f'{started:%Y-%m-%d %H:%M}\t{head}\t{dirty}\t{commit[:12]}\t{",".join(names) if only else "all"}\t'
                  f'{inputs_n}\t{len(bad)}\t{len(slow)}\t{seconds:.0f}\t{jobs}\t{resumed}\n')
    return 1 if bad else 0


# ---- status ----------------------------------------------------------------------------------------------------

def closure(start: str = 'multiinterval/elementary.py'):
    """the files the scalar evaluator imports, transitively, read from the source (importing
    `multiinterval` would pull in the whole package through its __init__)"""
    seen, todo = set(), [start]
    while todo:
        path = todo.pop()
        if path in seen or not (ROOT / path).exists():
            continue
        seen.add(path)
        for node in ast.walk(ast.parse((ROOT / path).read_text(encoding='utf-8'))):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.split('.')[0] == 'multiinterval':
                parts = node.module.split('.')[1:]
                if parts:
                    todo.append('multiinterval/' + '/'.join(parts) + '.py')
                else:
                    todo += [f'multiinterval/{alias.name}.py' for alias in node.names]
            elif isinstance(node, ast.Import):
                todo += ['multiinterval/' + '/'.join(a.name.split('.')[1:]) + '.py' for a in node.names
                         if a.name.startswith('multiinterval.')]
    return sorted(seen)


def _git(*args) -> str:
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def status() -> int:
    commit, _ = read_manifest()
    print(f'pinned: CORE-MATH {commit[:12]}')
    try:
        line = subprocess.run(['git', 'ls-remote', f'{REPO}.git', 'refs/heads/master'], capture_output=True,
                              text=True, timeout=60).stdout.split()
        upstream = line[0] if line else None
    except (OSError, subprocess.TimeoutExpired):
        upstream = None
    if upstream is None:
        print('upstream: unknown (offline)')
    elif upstream == commit:
        print('upstream: master is the pin')
    else:
        try:
            import json
            diff = json.loads(_get(f'{API}/repository/compare?from={commit}&to={upstream}'))
            touched = sorted({d['new_path'] for d in diff['diffs'] for name in FUNCTIONS
                              if d['new_path'] == f'src/binary64/{name}/{name}.wc'})
            print(f'upstream: master {upstream[:12]}, {len(diff["commits"])} commits past the pin; '
                  f'our .wc files changed: {", ".join(touched) or "none"}')
        except Exception as exc:  # noqa: BLE001
            print(f'upstream: master {upstream[:12]} differs from the pin ({exc!r} comparing them)')
    if PARTS.exists():
        mine = parts_dir(source_id())
        here = sum(1 for _ in mine.glob('*.json')) if mine.exists() else 0
        other = sum(1 for p in PARTS.glob('*/*.json')) - here
        print(f'stored check parts for this source and pin: {here} ({other} under another id, not counted)')
    files = closure()
    runs = [line.split('\t') for line in RUNS.read_text(encoding='utf-8').splitlines()
            if line and not line.startswith('#')] if RUNS.exists() else []
    full = [r for r in runs if r[4] == 'all']
    if not full:
        print('last full check: never')
        return 1
    last = full[-1]
    print(f'last full check: {last[0]} at {last[1]} ({last[2]}), CORE-MATH {last[3]}: {last[5]} inputs, '
          f'{last[6]} mismatches, {last[8]} s')
    # the package was `intervals/` before 2026-10-05 (`c6a4cca`): a pathspec of the new names alone hides
    # every earlier commit to these files, and a diff without rename detection counts them as new
    names = [*files, *(f.replace('multiinterval/', 'intervals/', 1) for f in files)]
    log = _git('log', '--oneline', f'{last[1]}..HEAD', '--', *names)
    stat = _git('diff', '-M', '--shortstat', last[1], '--', *names)
    print(f'the scalar evaluator ({", ".join(Path(f).stem for f in files)}): '
          f'{len(log.splitlines())} commits since, {stat or "no change"}')
    return 0


# ---- pin ------------------------------------------------------------------------------------------------------

def pin(commit: str) -> int:
    import json
    if commit == 'master':
        commit = json.loads(_get(f'{API}/repository/commits/master'))['id']
    lines = [f'# commit {commit}', f'# {REPO}, src/binary64/<name>/<name>.wc, sha256; symmetric: CORE-MATH defines '
             'WORST_SYMMETRIC for it, so its worst cases are checked at -x too', '# name\tsha256\tsymmetric']
    for name in FILES:
        data = _raw(commit, f'src/binary64/{name}/{name}.wc')
        path = CACHE / commit / f'{name}.wc'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        header = _raw(commit, f'src/binary64/{name}/function_under_test.h').decode('utf-8')
        symmetric = any(line.strip().startswith('#define WORST_SYMMETRIC') for line in header.splitlines())
        lines.append(f'{name}\t{hashlib.sha256(data).hexdigest()}\t{"symmetric" if symmetric else "-"}')
        print(f'{name}: {len(data)} bytes{", symmetric" if symmetric else ""}', flush=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    target = CACHE / archive_name(commit)
    with tarfile.open(target, 'w:gz') as archive:
        for path in (*(CACHE / commit / f'{name}.wc' for name in FILES), DATA / 'LICENSE.core-math', MANIFEST):
            archive.add(path, f'{commit}/{path.name}')
    print(f'{target}: attach it to a GitHub release tagged coremath-{commit[:7]}, where `fetch` looks for it')
    return 0


def main(argv=None) -> int:
    sys.path.insert(0, str(ROOT))
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('fetch')
    s = sub.add_parser('sample')
    s.add_argument('--check', action='store_true')
    c = sub.add_parser('check')
    c.add_argument('--jobs', type=lambda t: t if t == 'auto' else int(t), default=1)
    c.add_argument('--fresh', action='store_true')
    c.add_argument('--only', type=lambda t: t.split(','), default=None)
    sub.add_parser('status')
    p = sub.add_parser('pin')
    p.add_argument('commit', nargs='?', default='master')
    args = parser.parse_args(argv)
    if args.command == 'fetch':
        for name in FILES:
            print(f'{name}: {cached(name).stat().st_size} bytes, sha256 ok', flush=True)
        return 0
    if args.command == 'sample':
        return sample(args.check)
    if args.command == 'check':
        return check(args.jobs, args.only, args.fresh)
    if args.command == 'status':
        return status()
    return pin(args.commit)


if __name__ == '__main__':
    sys.exit(main())
