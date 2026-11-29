#!/usr/bin/env python3
"""Build the static website (songs + documentation) into a directory.

Usage: build_site.py [OUT]   (default: _site/ at the repository root)

Needs PyYAML and Markdown (scripts/requirements.txt). The output is a build
artifact deployed by CI and is never committed.
"""

import re
import shutil
import subprocess
import sys
import unicodedata
from html import escape
from pathlib import Path
from urllib.parse import quote

import markdown

import schema_docs

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = 'https://github.com/vaclavblazej/tabs'
CONVERT = ROOT / 'scripts' / 'code' / 'convert.py'
MARKER = '.build_site'

CATEGORIES = [
    ('czech', ROOT / 'songs' / 'czech', 'Czech'),
    ('english', ROOT / 'songs' / 'english', 'English'),
    ('melodies', ROOT / 'melodies', 'Melodies'),
]
DOCS = [
    ('tab_format', 'Tab format', lambda: (ROOT / 'docs' / 'tab_format.md').read_text(encoding='utf-8')),
    ('tab-header', 'Header reference', lambda: schema_docs.generate(schema_docs.load_schema())),
]

STYLE = """
body { font-family: system-ui, sans-serif; max-width: 60rem; margin: 0 auto; padding: 1rem; line-height: 1.5; }
nav { margin-bottom: 1.5rem; }
nav a { margin-right: 1rem; }
pre { overflow-x: auto; }
table { border-collapse: collapse; }
th, td { border: 1px solid #ccc; padding: .25rem .5rem; text-align: left; vertical-align: top; }
"""


def page(title, body, depth):
    up = '../' * depth
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<style>{STYLE}</style>
</head>
<body>
<nav><a href="{up}index.html">Home</a><a href="{up}all.html">All songs</a><a href="{up}docs/index.html">Docs</a></nav>
{body}
</body>
</html>
"""


def sort_key(name):
    return unicodedata.normalize('NFD', name).encode('ascii', 'ignore').decode().casefold()


def link_list(items):
    lis = '\n'.join(f'<li><a href="{href}">{escape(label)}</a></li>' for href, label in items)
    return f'<ul>\n{lis}\n</ul>'


def song_href(slug, stem, prefix=''):
    return f'{prefix}{slug}/{quote(stem)}.html'


def report(name, result, counts):
    lines = result.stderr.decode('utf-8').splitlines()
    if any(line.startswith('warning: ') for line in lines):
        counts['songs'] += 1
    for line in lines:
        m = re.match(r'(warning|error): (\d+): (.*)', line)
        if m:
            kind, no, msg = m.groups()
            counts[kind] += 1
            print(f'warning: {name}:{no}: {msg}' + (' (rendered raw)' if kind == 'error' else ''))
    if result.returncode not in (0, 24):
        counts['error'] += 1
        print(f'warning: {name}: convert.py failed: {"".join(lines[-1:])}')


def build_songs(out):
    songs = {}
    counts = {'warning': 0, 'error': 0, 'songs': 0}
    for slug, src, _ in CATEGORIES:
        (out / slug).mkdir(parents=True)
        stems = sorted((p.stem for p in src.glob('*.tab')), key=sort_key)
        songs[slug] = stems
        for stem in stems:
            with open(src / f'{stem}.tab', 'rb') as f:
                result = subprocess.run([sys.executable, str(CONVERT)], stdin=f,
                                        capture_output=True, check=False)
            report(f'{src.name}/{stem}.tab', result, counts)
            if result.returncode in (0, 24):
                fragment = result.stdout.decode('utf-8')
            else:
                raw = (src / f'{stem}.tab').read_text(encoding='utf-8', errors='replace')
                fragment = f'<p>Could not convert this tab; showing it raw.</p>\n<pre>\n{escape(raw)}</pre>'
            body = f'<h1>{escape(stem)}</h1>\n{fragment}'
            (out / slug / f'{stem}.html').write_text(page(stem, body, 1), encoding='utf-8')
    print(f'{counts["error"]} songs rendered raw, {counts["warning"]} warnings in {counts["songs"]} songs')
    return songs


def build_lists(out, songs):
    for slug, _, label in CATEGORIES:
        body = f'<h1>{escape(label)}</h1>\n' + link_list(
            (quote(stem) + '.html', stem) for stem in songs[slug])
        (out / slug / 'index.html').write_text(page(label, body, 1), encoding='utf-8')

    everything = sorted(((slug, stem) for slug in songs for stem in songs[slug]),
                        key=lambda s: sort_key(s[1]))
    body = '<h1>All songs</h1>\n' + link_list((song_href(slug, stem), stem) for slug, stem in everything)
    (out / 'all.html').write_text(page('All songs', body, 0), encoding='utf-8')

    categories = link_list((f'{slug}/index.html', f'{label} ({len(songs[slug])})')
                           for slug, _, label in CATEGORIES)
    body = f"""<h1>Tabs</h1>
<p>Guitar chords, lyrics and melodies.</p>
<h2>Songs</h2>
{categories}
<p><a href="all.html">All songs</a></p>
<h2>Documentation</h2>
<p><a href="docs/index.html">Tab format and header reference</a></p>
<h2>Source</h2>
<p>The tabs and this website are maintained in the <a href="{REPO_URL}">GitHub repository</a>.</p>
"""
    (out / 'index.html').write_text(page('Tabs', body, 0), encoding='utf-8')


def build_docs(out):
    docs = out / 'docs'
    docs.mkdir()
    shutil.copy(schema_docs.SCHEMA_PATH, docs / schema_docs.SCHEMA_PATH.name)
    for name, title, source in DOCS:
        html = markdown.markdown(source(), extensions=['tables', 'fenced_code', 'toc'])
        html = re.sub(r'href="([^":/#]+)\.md(#[^"]*)?"', r'href="\1.html\2"', html)
        (docs / f'{name}.html').write_text(page(title, html, 1), encoding='utf-8')
    body = '<h1>Documentation</h1>\n' + link_list(
        [(f'{name}.html', title) for name, title, _ in DOCS]
        + [(schema_docs.SCHEMA_PATH.name, 'Header JSON Schema')])
    (docs / 'index.html').write_text(page('Documentation', body, 1), encoding='utf-8')


def prepare(out):
    if out.exists():
        if not (out / MARKER).exists():
            sys.exit(f'{out} exists and was not created by this script; refusing to overwrite it')
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARKER).touch()


def main(argv):
    out = Path(argv[0]).resolve() if argv else ROOT / '_site'
    prepare(out)
    songs = build_songs(out)
    build_lists(out, songs)
    build_docs(out)
    print(f'built {sum(map(len, songs.values()))} songs and {len(DOCS)} docs into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
