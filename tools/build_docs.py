"""build the API reference site with pdoc into the directory named by argv[1] (default site/); the front page is README.md

usage: python tools/build_docs.py [OUTPUT_DIR]; needs the `docs` extra. pdoc renders a package's docstring as its front
page, and the package's own docstring is one line, so this swaps README.md in for it in this process only (nothing is
written back). the workflow docs.yml runs this."""
import sys
from pathlib import Path

import pdoc

import multiinterval

ROOT = Path(__file__).resolve().parent.parent


def main(out: str = 'site') -> None:
    multiinterval.__doc__ = (ROOT / 'README.md').read_text(encoding='utf-8')
    pdoc.pdoc('multiinterval', output_directory=Path(out))


if __name__ == '__main__':
    main(*sys.argv[1:2])
