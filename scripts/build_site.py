#!/usr/bin/env python3
"""Build the static website (songs + documentation) into a directory.

Usage: build_site.py [OUT]   (default: _site/ at the repository root)

Needs PyYAML and Markdown (scripts/requirements.txt). The output is a build
artifact deployed by CI and is never committed.
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from html import escape, unescape
from math import ceil
from pathlib import Path
from urllib.parse import quote

import check_headers
import markdown
import schema_docs
import song_header
import yaml

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = 'https://github.com/vaclavblazej/tabs'
RAW_URL = 'https://raw.githubusercontent.com/vaclavblazej/tabs/main'
CONVERT = ROOT / 'scripts' / 'code' / 'convert.py'
SCRIPTS = ROOT / 'scripts'
SONG_SCRIPTS = ('transpose.js', 'textsize.js', 'beats.js')
LIST_SCRIPTS = ('search.js',)
REVIEW_SCRIPTS = ('review.js',)
ASSETS = ('style.css', 'theme.js', 'notation.js', 'stage.js', 'keys.js', 'offline.js', 'suggest.js', 'sw.js', 'manifest.webmanifest', 'favicon.svg')
SITE_URL = 'https://vaclavblazej.github.io/tabs/'
MARKER = '.build_site'

CATEGORIES = [
    ('czech', ROOT / 'songs' / 'czech', 'Czech'),
    ('english', ROOT / 'songs' / 'english', 'English'),
    ('extras-czech', ROOT / 'extras' / 'czech', 'Extras: Czech'),
    ('extras-english', ROOT / 'extras' / 'english', 'Extras: English'),
    ('melodies', ROOT / 'extras' / 'melodies', 'Extras: Melodies'),
]
# each song is tagged with the folders of its path (extras/czech: extras, czech);
# the search on the home page filters by these tags
EXTRAS = 'extras'
LANGUAGES = {'czech': 'Czech', 'english': 'English'}
KINDS = {'melodies': 'guitar melody tab'}
DOCS = [
    ('tab_format', 'Tab format', lambda: (ROOT / 'docs' / 'tab_format.md').read_text(encoding='utf-8')),
    ('tab-header', 'Header reference', lambda: schema_docs.generate(schema_docs.load_schema())),
]


def page(title, body, depth, scripts=(), *, song=False, wide=False, description='', base=''):
    up = '../' * depth
    base_tag = f'<base href="{base}">\n' if base else ''
    description_tag = f'<meta name="description" content="{escape(description)}">\n' if description else ''
    script_tag = ''.join(f'<script src="{up}{name}" defer></script>\n' for name in scripts)
    stage_tag = f'<script src="{up}stage.js"></script>\n' if song else ''
    body_attr = ' class="song-page"' if song else ' class="wide"' if wide else ''
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
{base_tag}<title>{escape(title)}</title>
{description_tag}<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{up}manifest.webmanifest">
<meta name="theme-color" content="#fbf4e8" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1f1a16" media="(prefers-color-scheme: dark)">
<link rel="stylesheet" href="{up}style.css">
<script src="{up}theme.js"></script>
<script src="{up}notation.js"></script>
<script src="{up}keys.js" defer></script>
<script src="{up}offline.js" defer></script>
<script src="{up}suggest.js" defer></script>
{stage_tag}{script_tag}</head>
<body{body_attr}>
<header class="bar">
<nav aria-label="Site"><a class="site-title" href="{up}index.html">Tabs</a><a href="{up}docs/index.html">Docs</a></nav>
<div class="tools"></div>
</header>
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


def tags(src):
    return src.relative_to(ROOT).parts


def faceted_list(songs):
    """All songs with their tags, extras in a second list; search.js filters them by the facet
    controls and shows extras below the other songs only when few of those match."""
    everything = sorted(((slug, src, stem) for slug, src, _ in CATEGORIES for stem in songs[slug]),
                        key=lambda s: sort_key(s[2]))

    def lis(extras):
        return '\n'.join(f'<li data-tags="{escape(" ".join(tags(src)))}">'
                         f'<a href="{song_href(slug, stem)}">{escape(stem)}</a></li>'
                         for slug, src, stem in everything if (EXTRAS in tags(src)) == extras)
    main = sum(EXTRAS not in tags(src) for _, src, _ in everything)
    present = {tag for _, src, _ in everything for tag in tags(src)}
    languages = '\n'.join(f'<label><input type="radio" name="lang" value="{code}"> {escape(label)}</label>'
                          for code, label in LANGUAGES.items() if code in present)
    return f"""<form class="search" role="search" hidden>
<input type="search" name="q" placeholder="Search title or artist" aria-label="Search songs by title or artist" aria-keyshortcuts="/" autocomplete="off" spellcheck="false" enterkeyhint="go">
<div class="facets">
<label class="toggle"><input type="checkbox" name="{EXTRAS}" data-tag="{EXTRAS}"> Extras</label>
<fieldset class="choice"><legend class="visually-hidden">Language</legend>
<label><input type="radio" name="lang" value="" checked> All</label>
{languages}
</fieldset>
</div>
</form>
<p class="count" aria-live="polite">{main} song{'' if main == 1 else 's'}</p>
<ul class="songs">
{lis(False)}
</ul>
<hr class="more">
<ul class="songs more" aria-label="Extras">
{lis(True)}
</ul>
<p class="empty" hidden>No song matches the search.</p>"""


def redirect(title, target, depth):
    """A page kept so old links work; it sends the reader to the home page with the matching facets."""
    up = '../' * depth
    url = escape(up + target)
    body = f'<h1>{escape(title)}</h1>\n<p>This list is now on the <a href="{url}">home page</a>.</p>'
    html = page(title, body, depth)
    charset = '<meta charset="utf-8">\n'
    return html.replace(charset, f'{charset}<meta http-equiv="refresh" content="0; url={url}">\n', 1)


def fit_tabs(fragment):
    """Mark each tab with the dimensions needed for responsive columns."""
    def mark(m):
        content = m.group(1)
        lines = unescape(re.sub(r'<[^>]*>', '', content)).splitlines()
        width = max(map(len, lines), default=0)
        sections = content.count('<span class="tab-section"')
        columns = max(1, min(sections, ceil(len(lines) / 24)))
        return (f'<pre class="tab" tabindex="0" role="region" aria-label="Tab" '
                f'style="--cols:{width};--columns:{columns}">{content}</pre>')
    return re.sub(r'<pre>(.*?)</pre>', mark, fragment, flags=re.DOTALL)


def song_href(slug, stem, prefix=''):
    return f'{prefix}{slug}/{quote(stem)}.html'


def report(name, result, counts):
    found = []
    lines = result.stderr.decode('utf-8').splitlines()
    if any(line.startswith('warning: ') for line in lines):
        counts['songs'] += 1
    for line in lines:
        m = re.match(r'(warning|error): (\d+): (.*)', line)
        if m:
            kind, no, msg = m.groups()
            counts[kind] += 1
            print(f'warning: {name}:{no}: {msg}' + (' (rendered raw)' if kind == 'error' else ''))
            found.append(f'line {no}: {msg}')
    if result.returncode not in (0, 24):
        counts['error'] += 1
        print(f'warning: {name}: convert.py failed: {"".join(lines[-1:])}')
        found.append(f'convert.py failed: {"".join(lines[-1:])}')
    return found


def source_links(path):
    rel = quote(path.resolve().relative_to(ROOT).as_posix())
    return (f'<p class="source-links"><a href="{REPO_URL}/edit/main/{rel}">Edit on GitHub</a>'
            f'<a href="{RAW_URL}/{rel}">Raw .tab</a></p>\n')


def same_as(path, pages):
    if not path.is_symlink():
        return ''
    target = pages.get(path.resolve())
    if target is None:
        return ''
    slug, stem = target
    return f'<p class="same-as">Same tab as <a href="{song_href(slug, stem, "../")}">{escape(stem)}</a>.</p>\n'


def review_record(slug, stem, path, data, build_warnings, schema):
    status = data.get('status') if isinstance(data.get('status'), dict) else {}
    todo = status.get('todo')
    todo = [str(t) for t in todo] if isinstance(todo, list) else []
    header_warnings = [f'{field}: {problem}' for field, problem, _, _ in check_headers.check_file(path, schema)]
    return {
        'slug': slug, 'stem': stem, 'state': str(status.get('state', 'unknown')), 'todo': todo,
        'build': build_warnings, 'header': header_warnings,
        'unchecked': [k for k in song_header.PLAYING if k in song_header.unchecked_fields(data, todo)],
    }


def build_songs(out):
    schema = json.loads(check_headers.SCHEMA_PATH.read_text(encoding='utf-8'))
    records = []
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
            warnings = report(f'{src.name}/{stem}.tab', result, counts)
            text = path.read_text(encoding='utf-8', errors='replace')
            try:
                data = song_header.front_matter(text)
            except yaml.YAMLError:
                data = {}
            if not path.is_symlink():
                records.append(review_record(slug, stem, path, data, warnings, schema))
            header = ''
            if result.returncode == 0:
                fragment = result.stdout.decode('utf-8')
                header = song_header.render(data, beats='class="dur"' in fragment)
            elif result.returncode == 24:
                fragment = result.stdout.decode('utf-8')
            else:
                fragment = f'<p>Could not convert this tab; showing it raw.</p>\n<pre>\n{escape(text)}</pre>'
            rel = path.resolve().relative_to(ROOT).as_posix()
            body = f'''<main data-source="{escape(rel)}">
<h1>{escape(stem)}</h1>
{same_as(path, pages)}<div class="song-toolbar">
{header}
<div class="song-controls"></div>
</div>
{fit_tabs(fragment)}{source_links(path)}</main>'''
            description = f'{stem}: {KINDS.get(slug, "guitar chords and lyrics")}.'
            (out / slug / f'{stem}.html').write_text(
                page(stem, body, 1, SONG_SCRIPTS, song=True, description=description), encoding='utf-8')
    print(f'{counts["error"]} songs rendered raw, {counts["warning"]} warnings in {counts["songs"]} songs')
    return songs, records


def build_lists(out, songs):
    # the song lists of old links, now home page searches
    for slug, src, label in CATEGORIES:
        query = '&'.join([f'{EXTRAS}=1'] * (EXTRAS in tags(src))
                         + [f'lang={tag}' for tag in tags(src) if tag in LANGUAGES])
        (out / slug / 'index.html').write_text(redirect(label, 'index.html' + '?' * bool(query) + query, 1),
                                               encoding='utf-8')
    (out / 'all.html').write_text(redirect('All songs', 'index.html', 0), encoding='utf-8')
    (out / 'extras').mkdir()
    (out / 'extras' / 'index.html').write_text(redirect('Extras', f'index.html?{EXTRAS}=1', 1), encoding='utf-8')

    all_songs = faceted_list(songs)
    body = f"""<h1 class="visually-hidden">Tabs</h1>
{all_songs}
<h2>Documentation</h2>
<p><a href="docs/index.html">Tab format and header reference</a></p>
<h2>Source</h2>
<p>The tabs and this website are maintained in the <a href="{REPO_URL}">GitHub repository</a>.
The <a href="review.html">review page</a> lists what is left to check in each song.</p>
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


def issue_cell(items, what):
    if not items:
        return '<td data-sort="0">0</td>'
    lis = ''.join(f'<li>{escape(i)}</li>' for i in items)
    summary = f'{len(items)}<span class="visually-hidden"> {what}</span>'
    return f'<td data-sort="{len(items)}"><details><summary>{summary}</summary><ul>{lis}</ul></details></td>'


def build_review(out, records):
    states = sorted({r['state'] for r in records})
    order = {state: i for i, state in enumerate(song_header.STATES)}
    rows = []
    for r in sorted(records, key=lambda r: sort_key(r['stem'])):
        state = r['state']
        label = song_header.STATES.get(state, state)
        unchecked = ', '.join(r['unchecked'])
        rows.append(
            f'<tr data-state="{escape(state)}" data-build="{len(r["build"])}" data-header="{len(r["header"])}" '
            f'data-todo="{len(r["todo"])}" data-unchecked="{len(r["unchecked"])}">'
            f'<td><a href="{song_href(r["slug"], r["stem"])}">{escape(r["stem"])}</a></td>'
            f'<td>{escape(r["slug"])}</td>'
            f'<td data-sort="{order.get(state, len(order))}"><span class="badge state-{escape(state)}">{escape(label)}</span></td>'
            + issue_cell(r['todo'], 'todo items') + issue_cell(r['build'], 'build warnings')
            + issue_cell(r['header'], 'header warnings')
            + f'<td data-sort="{len(r["unchecked"])}">{escape(unchecked)}</td></tr>')
    options = ''.join(f'<option value="{escape(s)}">{escape(song_header.STATES.get(s, s))}</option>' for s in states)
    columns = [('Song', False), ('Category', False), ('State', True), ('Todo', True),
               ('Build warnings', True), ('Header warnings', True), ('Unchecked', True)]
    head = ''.join(f'<th{" data-numeric" if numeric else ""}><button type="button">{name}</button></th>'
                   for name, numeric in columns)
    total = len(records)
    body = f"""<h1>Review</h1>
<p>Every song with its status, todo items, build and header warnings, and the capo, pitch or tuning
values still to check. Click a column heading to sort.</p>
<form class="review-filter" role="search" hidden>
<input type="search" name="q" placeholder="Search title or artist" aria-label="Search songs by title or artist" aria-keyshortcuts="/" autocomplete="off" spellcheck="false">
<select name="state" aria-label="State"><option value="">Any state</option>{options}</select>
<select name="issue" aria-label="Issue">
<option value="">Any issues</option>
<option value="todo">With todo</option>
<option value="build">With build warnings</option>
<option value="header">With header warnings</option>
<option value="unchecked">With unchecked capo, pitch or tuning</option>
</select>
</form>
<p class="count" aria-live="polite">{total} song{'' if total == 1 else 's'}</p>
<table class="review">
<thead><tr>{head}</tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
"""
    (out / 'review.html').write_text(page('Review', body, 0, REVIEW_SCRIPTS, wide=True), encoding='utf-8')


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


def write_offline_list(out):
    """offline.json: every page and asset for "Download all", and a version that changes with the site."""
    skip = {MARKER, 'offline.json', 'sw.js'}
    files = sorted(p for p in out.rglob('*') if p.is_file() and p.name not in skip)
    digest = hashlib.sha256()
    pages = []
    for path in files:
        rel = path.relative_to(out).as_posix()
        digest.update(rel.encode() + b'\0' + path.read_bytes())
        pages.append(quote(rel))
        if path.name == 'index.html':
            # the folder URL serves the same page
            pages.append(quote(rel[:-len('index.html')]) or './')
    data = {'version': digest.hexdigest()[:16], 'pages': pages}
    (out / 'offline.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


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
    songs, records = build_songs(out)
    for name in SONG_SCRIPTS + LIST_SCRIPTS + REVIEW_SCRIPTS + ASSETS:
        shutil.copy(SCRIPTS / name, out / name)
    build_lists(out, songs)
    build_review(out, records)
    build_docs(out)
    write_offline_list(out)
    print(f'built {sum(map(len, songs.values()))} songs and {len(DOCS)} docs into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
