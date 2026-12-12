"""fail a CI job whose pytest run passed fewer tests than tools/test-floors.toml expects (D-129).

    python -m pytest -q --junitxml=junit.xml
    python tools/check_test_count.py junit.xml gate      # the job's key in tools/test-floors.toml

owner, 2026-12-12: "just auto accept dependabot changes as long as all tests pass ... We should probably test that the
correct number of tests ran though, just in case dependabot fails open someday". a bumped action (checkout,
setup-python, cache) could leave a job green that ran a fraction of the suite, or none of it; this step turns that red,
and the auto-merge (.github/workflows/dependabot-automerge.yml) needs every check run green. it fails when:

* the junit file is missing or unreadable (pytest never wrote it);
* no test ran, or any failed or errored (pytest's own exit status says so too; this says it again from the file);
* fewer passed than floor(margin * passed) of the job's row in the floors file;
* `multiinterval` imports from anywhere but this checkout's `multiinterval/` (the editable install went elsewhere).
"""
import argparse
import math
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLOORS = ROOT / 'tools' / 'test-floors.toml'


def read_counts(junit):
    """{'tests', 'failures', 'errors', 'skipped', 'passed'} summed over the file's <testsuite> elements"""
    tree = ET.parse(junit)
    root = tree.getroot()
    suites = [root] if root.tag == 'testsuite' else root.findall('testsuite')
    if not suites:
        raise ValueError(f'{junit}: no <testsuite> element')
    counts = dict.fromkeys(('tests', 'failures', 'errors', 'skipped'), 0)
    for suite in suites:
        for key in counts:
            counts[key] += int(suite.get(key, 0))
    counts['passed'] = counts['tests'] - counts['failures'] - counts['errors'] - counts['skipped']
    return counts


def floor_for(job, floors_path=FLOORS):
    """the least number of passed tests the job may report"""
    cfg = tomllib.loads(Path(floors_path).read_text(encoding='utf-8'))
    margin = float(cfg['margin'])
    if not 0 < margin <= 1:
        raise ValueError(f'{floors_path}: margin {margin} is not in (0, 1]')
    passed = cfg['passed']
    if job not in passed:
        raise KeyError(f'{floors_path}: no [passed] row for job {job!r} (rows: {", ".join(sorted(passed))})')
    return math.floor(margin * int(passed[job]))


def package_problem(root=ROOT):
    """None, or why the imported multiinterval is not this checkout's"""
    try:
        import multiinterval
    except Exception as exc:  # noqa: BLE001 any import failure is the finding
        return f'multiinterval does not import: {exc!r}'
    where = Path(multiinterval.__file__).resolve()
    if not where.is_relative_to((Path(root) / 'multiinterval').resolve()):
        return f'multiinterval imports from {where}, not from {Path(root) / "multiinterval"}'
    return None


def check(junit, job, floors_path=FLOORS, root=ROOT):
    """a list of problems, empty when the run is good; prints the counts"""
    try:
        counts = read_counts(junit)
    except (OSError, ET.ParseError, ValueError) as exc:
        return [f'cannot read the junit file: {exc}']
    try:
        need = floor_for(job, floors_path)
    except (OSError, tomllib.TOMLDecodeError, KeyError, ValueError) as exc:
        return [f'no floor for {job!r}: {exc}']
    print(f'check_test_count: {job}: {counts["passed"]} passed, {counts["failures"]} failed, '
          f'{counts["errors"]} errors, {counts["skipped"]} skipped; floor {need}')
    problems = []
    if counts['tests'] == 0:
        problems.append('no test ran')
    if counts['failures'] or counts['errors']:
        problems.append(f'{counts["failures"]} failed and {counts["errors"]} errored')
    if counts['passed'] < need:
        problems.append(f'{counts["passed"]} passed, below the floor {need} '
                        f'(removed tests on purpose? lower `passed` in {Path(floors_path).name})')
    pkg = package_problem(root)
    if pkg:
        problems.append(pkg)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    ap.add_argument('junit', help="pytest's --junitxml file")
    ap.add_argument('job', help='the job key in the floors file')
    ap.add_argument('--floors', default=str(FLOORS))
    ap.add_argument('--root', default=str(ROOT), help='the checkout multiinterval must import from')
    args = ap.parse_args(argv)
    problems = check(args.junit, args.job, args.floors, args.root)
    for p in problems:
        print(f'check_test_count: FAIL: {p}')
    if not problems:
        print('check_test_count: ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
