"""written by tools/sabotage.py for one run: at the end of the pytest session, list every imported
module that did not come from the copy under test (see the engine's docstring)"""
import os
import sys


def _norm(p):
    return os.path.normcase(os.path.realpath(p))


def _under(p, root):
    return p == root or p.startswith(root.rstrip(os.sep) + os.sep)


def pytest_sessionfinish(session, exitstatus):
    live, run, tree = (_norm(os.environ[k]) for k in ('SABOTAGE_LIVE', 'SABOTAGE_RUN', 'SABOTAGE_TREE'))
    provided = set()
    for entry in os.listdir(tree):
        full = os.path.join(tree, entry)
        if entry.endswith('.py'):
            provided.add(entry[:-3])
        elif not entry.startswith('.') and os.path.isdir(full) and any(f.endswith('.py') for f in os.listdir(full)):
            provided.add(entry)
    leaks = []
    for name, module in list(sys.modules.items()):
        f = getattr(module, '__file__', None)
        if not f:
            continue
        p = _norm(f)
        if _under(p, tree) or _under(p, run):
            continue
        if _under(p, live) or name.split('.')[0] in provided:
            leaks.append(name + ' ' + f)
    with open(os.environ['SABOTAGE_LEAKS'], 'w', encoding='utf-8') as fh:
        fh.write(''.join(line + '\n' for line in sorted(leaks)))
