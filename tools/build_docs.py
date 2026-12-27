"""build the site into the directory named by argv[1] (default site/): pdoc's API reference with README.md as its front
page, the guide pages as html beside their markdown, and llms.txt and llms-full.txt made from the same files

usage: python tools/build_docs.py [OUTPUT_DIR]; needs the `docs` extra. pdoc renders a package's docstring as its front
page, so this swaps README.md in for it in this process only (nothing is written back), and renders the guide with
pdoc's own markdown renderer and stylesheets (IV-110, IV-117). every page under docs/guide/ is in PAGES, or the build
fails. the workflow docs.yml runs this."""
import posixpath
import re
import sys
from pathlib import Path

import pdoc
import pdoc.render
import pdoc.render_helpers

import multiinterval

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs'
SITE_URL = 'https://averykhoo.github.io/multiinterval/'
# the guide's pages in reading order, each with what llms.txt says it is for
PAGES = {
    'guide.md': 'which page serves which need; install, and why Python 3.12.5 or later',
    'guide/concepts.md': 'what a multi-interval is, open and closed ends, infinity, rounding, comparisons; read first',
    'guide/tutorial.md': 'step by step from a first set to finding a free meeting time',
    'guide/how-to.md': 'recipes: enclose, decimals, tighter bounds, sort, format, save, solve, invert, dates, numpy',
    'guide/reference.md': 'the exact rules, to look up',
    'guide/ieee-1788.md': "IEEE 1788's text forms, decorations and layer, and where this package departs from 1788",
}
# the only hand-written text of llms.txt: the rest is the README's own section and the list of pages
PREFACE = """# multiinterval

> A Python package for interval arithmetic over sets of intervals. A `MultiInterval` is a finite union of disjoint
> intervals on the extended real line (`-inf` and `inf` are points), each end open or closed, with set algebra,
> pointwise comparisons and arithmetic that returns the set of values attained.

Install with `pip install multiinterval` (Python 3.12.5 or later, no dependencies) and import with
`from multiinterval import MultiInterval, OutwardMultiInterval`. Do not assume it behaves like another interval
library: check these first.

* A float is the exact binary number it holds, in both classes: `MultiInterval(0.1)` does not contain 1/10. Pass
  `Fraction('0.1')`. `Decimal` is refused with a `TypeError`.
* `newton(f, X)` returns intervals that hold every zero, not one per zero: several can abut over one zero, and one with
  `unique` `False` may hold none. Give it a bounded `X`.
* Inside `f` for `newton` or `derivative`, call functions as methods (`t.sin()`, `t.exp()`); `math.sin(t)` raises.
"""
PITFALLS_HEADING = '## Things that may surprise you'
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<main class="pdoc">
<div class="docstring">
{body}
</div>
</main>
</body>
</html>
"""
# pdoc leaves room on the left for its navigation panel, which these pages have not; a wide table or block scrolls
LAYOUT = ('body{margin:0} main.pdoc{max-width:56rem;margin:0 auto;padding:1.5rem} '
          'table{display:block;overflow-x:auto} code{overflow-wrap:break-word} pre code{overflow-wrap:normal}')
LINK = re.compile(r'\]\((?![a-z]+:|#)([^)\s#]*)\.md(#[^)\s]*)?\)')


def read(page: str) -> str:
    return (DOCS / page).read_text(encoding='utf-8')


def title(markdown: str) -> str:
    return markdown.split('\n', 1)[0].removeprefix('# ')


def html_links(markdown: str) -> str:
    """links between the pages lead to their html"""
    return LINK.sub(lambda m: f']({m[1]}.html{m[2] or ""})', markdown)


def absolute_links(page: str, markdown: str) -> str:
    """links between the pages as URLs, for a file that is read away from the page"""
    def url(m: 're.Match[str]') -> str:
        target = posixpath.normpath(posixpath.join(posixpath.dirname(page), m[1]))
        return f']({SITE_URL}{target}.md{m[2] or ""})'
    return LINK.sub(url, markdown)


def guide_page(markdown: str) -> str:
    env = pdoc.render.env
    css = '\n'.join(env.get_template(name).render() for name in
                    ('resources/bootstrap-reboot.min.css', 'theme.css', 'syntax-highlighting.css', 'content.css'))
    body = pdoc.render_helpers.to_html(html_links(markdown))
    name = title(markdown)
    if 'multiinterval' not in name:
        name = f'{name} - multiinterval'
    return PAGE.format(title=name, css=css + '\n' + LAYOUT, body=body)


def llms_txt(readme: str) -> str:
    pitfalls = readme.split(PITFALLS_HEADING + '\n', 1)[1].split('\n## ', 1)[0].strip()
    pages = '\n'.join(f'- [{title(read(page))}]({SITE_URL}{page}): {what}' for page, what in PAGES.items())
    return f"""{PREFACE}
{pitfalls}

## Docs

{pages}
- [All of the above and the README in one file]({SITE_URL}llms-full.txt)

## Optional

- [API reference]({SITE_URL}multiinterval.html): every name's signature and docstring
- [Changelog](https://raw.githubusercontent.com/averykhoo/multiinterval/master/CHANGELOG.md): what each release changed
"""


def llms_full_txt(readme: str) -> str:
    return '\n'.join([PREFACE, readme, *(absolute_links(page, read(page)) for page in PAGES)])


def main(out: str = 'site') -> None:
    found = {'guide.md', *(f'guide/{p.name}' for p in (DOCS / 'guide').glob('*.md'))}
    if found != set(PAGES):
        raise SystemExit(f'build_docs: PAGES and docs/ differ: {sorted(found ^ set(PAGES))}')
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    multiinterval.__doc__ = readme.removeprefix('# multiinterval\n')  # pdoc heads the page with the module's name
    pdoc.pdoc('multiinterval', output_directory=Path(out))
    for page in PAGES:
        target = Path(out) / page
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(read(page), encoding='utf-8')
        target.with_suffix('.html').write_text(guide_page(read(page)), encoding='utf-8')
    (Path(out) / 'llms.txt').write_text(llms_txt(readme), encoding='utf-8')
    (Path(out) / 'llms-full.txt').write_text(llms_full_txt(readme), encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[1:2])
