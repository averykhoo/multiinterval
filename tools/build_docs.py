"""build the site into the directory named by argv[1] (default site/): pdoc's API reference, with README.md as its front
page, and docs/guide.md as guide.html

usage: python tools/build_docs.py [OUTPUT_DIR]; needs the `docs` extra. pdoc renders a package's docstring as its front
page, so this swaps README.md in for it in this process only (nothing is written back), and renders the guide with
pdoc's own markdown renderer and stylesheets (IV-110). the workflow docs.yml runs this."""
import sys
from pathlib import Path

import pdoc
import pdoc.render
import pdoc.render_helpers

import multiinterval

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / 'docs' / 'guide.md'
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>multiinterval guide</title>
<style>{css}</style>
</head>
<body>
<main class="pdoc">
<p><a href="multiinterval.html">front page and API reference</a></p>
<div class="docstring">
{body}
</div>
</main>
</body>
</html>
"""
# pdoc leaves room on the left for its navigation panel, which this page has not
LAYOUT = 'body{margin:0} main.pdoc{max-width:56rem;margin:0 auto;padding:1.5rem} table{display:block;overflow-x:auto}'


def guide_page() -> str:
    env = pdoc.render.env
    css = '\n'.join(env.get_template(name).render() for name in
                    ('resources/bootstrap-reboot.min.css', 'theme.css', 'syntax-highlighting.css', 'content.css'))
    body = pdoc.render_helpers.to_html(GUIDE.read_text(encoding='utf-8'))
    return PAGE.format(css=css + '\n' + LAYOUT, body=body)


def main(out: str = 'site') -> None:
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    multiinterval.__doc__ = readme.removeprefix('# multiinterval\n')  # pdoc heads the page with the module's name
    pdoc.pdoc('multiinterval', output_directory=Path(out))
    (Path(out) / 'guide.html').write_text(guide_page(), encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[1:2])
