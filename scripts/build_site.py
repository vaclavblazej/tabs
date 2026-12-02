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
from html import escape, unescape
from math import ceil
from pathlib import Path
from urllib.parse import quote

import markdown
import schema_docs
import song_header

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = 'https://github.com/vaclavblazej/tabs'
CONVERT = ROOT / 'scripts' / 'code' / 'convert.py'
SCRIPTS = ROOT / 'scripts'
SONG_SCRIPTS = ('transpose.js', 'textsize.js')
LIST_SCRIPTS = ('search.js',)
ASSETS = ('style.css', 'theme.js', 'favicon.svg')
SITE_URL = 'https://vaclavblazej.github.io/tabs/'
MARKER = '.build_site'

CATEGORIES = [
    ('czech', ROOT / 'songs' / 'czech', 'Czech'),
    ('english', ROOT / 'songs' / 'english', 'English'),
    ('melodies', ROOT / 'melodies', 'Melodies'),
]
KINDS = {'melodies': 'guitar melody tab'}
DOCS = [
    ('tab_format', 'Tab format', lambda: (ROOT / 'docs' / 'tab_format.md').read_text(encoding='utf-8')),
    ('tab-header', 'Header reference', lambda: schema_docs.generate(schema_docs.load_schema())),
]


def page(title, body, depth, scripts=(), *, song=False, description='', base=''):
    up = '../' * depth
    base_tag = f'<base href="{base}">\n' if base else ''
    description_tag = f'<meta name="description" content="{escape(description)}">\n' if description else ''
    script_tag = ''.join(f'<script src="{up}{name}" defer></script>\n' for name in scripts)
    body_attr = ' class="song-page"' if song else ''
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
{base_tag}<title>{escape(title)}</title>
{description_tag}<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}style.css">
<script src="{up}theme.js"></script>
{script_tag}</head>
<body{body_attr}>
<nav><a href="{up}index.html">Home</a><a href="{up}docs/index.html">Docs</a></nav>
{body}
</body>
</html>
"""


def sort_key(name):
    return unicodedata.normalize('NFD', name).encode('ascii', 'ignore').decode().casefold()


def link_list(items, cls=''):
    lis = '\n'.join(f'<li><a href="{href}">{escape(label)}</a></li>' for href, label in items)
    attr = f' class="{cls}"' if cls else ''
    return f'<ul{attr}>\n{lis}\n</ul>'


def song_list(items):
    """The song links with a search box that search.js shows and uses to filter them."""
    items = list(items)
    count = f'{len(items)} song' + ('' if len(items) == 1 else 's')
    return f"""<form class="search" role="search" hidden>
<input type="search" name="q" placeholder="Search title or artist" aria-label="Search songs by title or artist" aria-keyshortcuts="/" autocomplete="off" spellcheck="false" enterkeyhint="go">
</form>
<p class="count" aria-live="polite">{count}</p>
{link_list(items, 'songs')}
<p class="empty" hidden>No song matches the search.</p>"""


def fit_tabs(fragment):
    """Mark each tab with the dimensions needed for responsive columns."""
    def mark(m):
        content = m.group(1)
        lines = unescape(re.sub(r'<[^>]*>', '', content)).splitlines()
        width = max(map(len, lines), default=0)
        sections = content.count('<span class="tab-section">')
        columns = max(1, min(sections, ceil(len(lines) / 24)))
        return (f'<pre class="tab" tabindex="0" role="region" aria-label="Tab" '
                f'style="--cols:{width};--columns:{columns}">{content}</pre>')
    return re.sub(r'<pre>(.*?)</pre>', mark, fragment, flags=re.DOTALL)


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


def same_as(path, pages):
    if not path.is_symlink():
        return ''
    target = pages.get(path.resolve())
    if target is None:
        return ''
    slug, stem = target
    return f'<p class="same-as">Same tab as <a href="{song_href(slug, stem, "../")}">{escape(stem)}</a>.</p>\n'


def build_songs(out):
    songs = {}
    counts = {'warning': 0, 'error': 0, 'songs': 0}
    for slug, src, _ in CATEGORIES:
        songs[slug] = sorted((p.stem for p in src.glob('*.tab')), key=sort_key)
    pages = {(src / f'{stem}.tab').resolve(): (slug, stem)
             for slug, src, _ in CATEGORIES for stem in songs[slug]
             if not (src / f'{stem}.tab').is_symlink()}
    for slug, src, _ in CATEGORIES:
        (out / slug).mkdir(parents=True)
        for stem in songs[slug]:
            path = src / f'{stem}.tab'
            with open(path, 'rb') as f:
                result = subprocess.run([sys.executable, str(CONVERT)], stdin=f,
                                        capture_output=True, check=False)
            report(f'{src.name}/{stem}.tab', result, counts)
            text = path.read_text(encoding='utf-8', errors='replace')
            header = ''
            if result.returncode == 0:
                header = song_header.render(song_header.front_matter(text))
                fragment = result.stdout.decode('utf-8')
            elif result.returncode == 24:
                fragment = result.stdout.decode('utf-8')
            else:
                fragment = f'<p>Could not convert this tab; showing it raw.</p>\n<pre>\n{escape(text)}</pre>'
            body = f'''<main>
<h1>{escape(stem)}</h1>
{same_as(path, pages)}<div class="song-toolbar">
{header}
<div class="song-controls"></div>
</div>
{fit_tabs(fragment)}</main>'''
            description = f'{stem}: {KINDS.get(slug, "guitar chords and lyrics")}.'
            (out / slug / f'{stem}.html').write_text(
                page(stem, body, 1, SONG_SCRIPTS, song=True, description=description), encoding='utf-8')
    print(f'{counts["error"]} songs rendered raw, {counts["warning"]} warnings in {counts["songs"]} songs')
    return songs


def build_lists(out, songs):
    for slug, _, label in CATEGORIES:
        body = f'<h1>{escape(label)}</h1>\n' + song_list((quote(stem) + '.html', stem) for stem in songs[slug])
        description = f'{label}: guitar tabs.' if slug in KINDS else f'{label} songs with guitar chords and lyrics.'
        (out / slug / 'index.html').write_text(page(label, body, 1, LIST_SCRIPTS, description=description),
                                               encoding='utf-8')

    everything = sorted(((slug, stem) for slug in songs for stem in songs[slug]),
                        key=lambda s: sort_key(s[1]))
    all_songs = song_list((song_href(slug, stem), stem) for slug, stem in everything)
    # not linked any more (home lists all songs); kept so old links work
    (out / 'all.html').write_text(page('All songs', '<h1>All songs</h1>\n' + all_songs, 0, LIST_SCRIPTS),
                                  encoding='utf-8')

    categories = link_list(((f'{slug}/index.html', f'{label} ({len(songs[slug])})')
                            for slug, _, label in CATEGORIES), 'categories')
    body = f"""<h1>Tabs</h1>
<p>Guitar chords, lyrics and melodies.</p>
{categories}
<h2>Songs</h2>
{all_songs}
<h2>Documentation</h2>
<p><a href="docs/index.html">Tab format and header reference</a></p>
<h2>Source</h2>
<p>The tabs and this website are maintained in the <a href="{REPO_URL}">GitHub repository</a>.</p>
"""
    (out / 'index.html').write_text(
        page('Tabs', body, 0, LIST_SCRIPTS, description='Guitar chords, lyrics and melodies of Czech and English songs.'),
        encoding='utf-8')

    # GitHub Pages serves this for any missing path, so links resolve against <base>
    body = f"""<h1>Page not found</h1>
<p>This page does not exist. Find the song below or go to the <a href="index.html">home page</a>.</p>
{all_songs}
"""
    (out / '404.html').write_text(page('Page not found', body, 0, LIST_SCRIPTS, base=SITE_URL), encoding='utf-8')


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
    for name in SONG_SCRIPTS + LIST_SCRIPTS + ASSETS:
        shutil.copy(SCRIPTS / name, out / name)
    build_lists(out, songs)
    build_docs(out)
    print(f'built {sum(map(len, songs.values()))} songs and {len(DOCS)} docs into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
