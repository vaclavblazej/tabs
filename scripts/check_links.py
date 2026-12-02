#!/usr/bin/env python3
"""Check that every internal link and asset in a built site exists.

Usage: check_links.py [SITE]   (default: _site/ at the repository root)

Checks href and src of every .html file, including #fragments pointing into
pages. External links are not checked. Exits 1 if anything is broken.
"""

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = 'https://vaclavblazej.github.io/tabs/'


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.base = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'base' and attrs.get('href'):
            self.base = attrs['href']
        for name in ('id', 'name') if tag == 'a' else ('id',):
            if attrs.get(name):
                self.ids.add(attrs[name])
        for name in ('href', 'src'):
            if attrs.get(name) is not None:
                self.links.append(attrs[name])


def parse(path):
    page = Page()
    page.feed(path.read_text(encoding='utf-8'))
    return page


def main(argv):
    site = Path(argv[0]).resolve() if argv else ROOT / '_site'
    pages = {path.resolve(): parse(path) for path in site.rglob('*.html')}
    site_url = site.as_uri() + '/'
    broken = 0
    for path, page in sorted(pages.items()):
        # a <base> on the live site maps to the root of the build
        base = page.base.replace(SITE_URL, site_url, 1) if page.base else path.as_uri()
        for link in page.links:
            url = urljoin(base, link).replace(SITE_URL, site_url, 1)
            parts = urlsplit(url)
            if parts.scheme != 'file' or parts.netloc:
                continue
            target = Path(unquote(parts.path)).resolve()
            if target.is_dir():
                target = target / 'index.html'
            problem = None
            if not target.is_relative_to(site):
                problem = 'outside the site'
            elif not target.exists():
                problem = 'missing file'
            elif parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].ids:
                problem = f'no id "{unquote(parts.fragment)}"'
            if problem:
                broken += 1
                print(f'error: {path.relative_to(site)}: {link}: {problem}')
    print(f'{len(pages)} pages checked, {broken} broken links')
    return 1 if broken else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
