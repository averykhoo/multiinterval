"""
the package ships its type hints (PEP 561, IV-37): `multiinterval/py.typed` is there and in `[tool.setuptools.package-data]`
(a wheel built without it ships no marker, so no checker reads the hints), and every `def` of the package has every
parameter and its return annotated (`self` and `cls` of a method excepted). mypy itself is not run by the gate: it is
run by hand from a throwaway install, so this is the guard against a def added without its hints
"""
import ast
import pathlib
import tomllib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE = ROOT / 'multiinterval'
MODULES = sorted(PACKAGE.glob('*.py'))


def _unannotated(path: pathlib.Path) -> list:
    tree = ast.parse(path.read_text(encoding='utf-8'))
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        a = node.args
        params = a.posonlyargs + a.args + a.kwonlyargs + [x for x in (a.vararg, a.kwarg) if x is not None]
        # the first parameter of a method is `self` or `cls`; a module-level function that names one still needs it
        missing = [p.arg for p in params if p.annotation is None and p.arg not in ('self', 'cls')]
        if node.returns is None:
            missing.append('<return>')
        if missing:
            out.append(f'{path.name}:{node.lineno} {node.name}: {", ".join(missing)}')
    return out


def test_py_typed_is_shipped():
    assert (PACKAGE / 'py.typed').is_file(), 'multiinterval/py.typed is missing'
    config = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
    assert config['tool']['setuptools']['package-data']['multiinterval'] == ['py.typed']


@pytest.mark.parametrize('path', MODULES, ids=lambda p: p.name)
def test_every_def_is_annotated(path):
    assert _unannotated(path) == []
