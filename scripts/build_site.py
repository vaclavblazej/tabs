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
:root {
  color-scheme: light dark;
  --bg: #fff; --fg: #000; --muted: #6b6b6b; --soft: #555; --border: #ccc;
  --link: #00e; --visited: #551a8b; --badge: #eee;
  --ok-bg: #d7f0d7; --ok-fg: #1b5e20; --review-bg: #fff1c2; --review-fg: #6d4c00;
  --bad-bg: #fbd9d3; --bad-fg: #8a1c0a; --chord: #b0360f;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #161616; --fg: #e8e8e8; --muted: #a0a0a0; --soft: #c4c4c4; --border: #555;
    --link: #8cb4ff; --visited: #c9a2ff; --badge: #333;
    --ok-bg: #1f3d22; --ok-fg: #a8e0ab; --review-bg: #423600; --review-fg: #ffe28a;
    --bad-bg: #4d1d15; --bad-fg: #ffb4a3; --chord: #ffa66e;
  }
}
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; scroll-padding-top: 4.5rem; }
body { font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; max-width: 60rem; margin: 0 auto; padding: 0 1rem 2rem; line-height: 1.5; background: var(--bg); color: var(--fg); container-type: inline-size; }
body.song-page { box-sizing: border-box; max-width: none; min-height: 100vh; padding: 0 clamp(.5rem, 1.25vw, 1.25rem) 1rem; }
a { color: var(--link); }
a:visited { color: var(--visited); }
[hidden] { display: none !important; }
nav { display: flex; flex-wrap: wrap; gap: 0 1.25rem; margin-bottom: 1rem; }
nav a { display: inline-block; padding: .6rem 0; }
h1 { margin-bottom: .25rem; font-size: clamp(1.5rem, 6vw, 2rem); line-height: 1.2; overflow-wrap: anywhere; }
.song-page nav { margin-bottom: 0; }
.song-page h1 { margin-top: 0; }
pre, code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }
pre { overflow-x: auto; font-size: .875rem; }
code { font-size: .875em; }
pre code { font-size: inherit; }
/* tabs never wrap: shrink the font until the longest line (--cols) fits, then scroll inside */
pre.tab { --tab-size: .875rem; margin: .25rem 0 0; line-height: 1.3; font-size: calc(var(--tab-size) * var(--text-size, 1)); }
@supports (width: 1cqi) {
  pre.tab { font-size: calc(clamp(.6875rem, 100cqi / (var(--cols) + 1) / .61, var(--tab-size)) * var(--text-size, 1)); }
}
.tab-section { display: block; break-inside: avoid; }
.chord { color: var(--chord); }
@media (min-width: 48rem) {
  pre.tab {
    --tab-size: clamp(.8125rem, 1.75vh, .875rem);
    line-height: 1.25;
    column-width: calc((var(--cols) + 1) * 1ch);
    column-count: var(--columns);
    column-gap: 1.5rem;
  }
}
table { display: block; max-width: 100%; overflow-x: auto; border-collapse: collapse; }
th, td { border: 1px solid var(--border); padding: .25rem .5rem; text-align: left; vertical-align: top; }
ul.songs, ul.categories { list-style: none; padding: 0; }
ul.songs a { display: block; padding: .4rem 0; }
ul.categories { display: flex; flex-wrap: wrap; gap: 0 1.25rem; }
ul.categories a { display: inline-block; padding: .4rem 0; }
.search { position: sticky; top: 0; padding: .5rem 0; background: var(--bg); }
.search input { box-sizing: border-box; width: 100%; max-width: 30rem; font: inherit; padding: .6rem .75rem; border: 1px solid var(--border); border-radius: .4rem; background: var(--bg); color: var(--fg); }
.count, .empty { color: var(--muted); margin: .25rem 0; }
.same-as { margin: .25rem 0; }
.song-toolbar, .song-controls { display: flex; flex-wrap: wrap; align-items: flex-start; }
.song-toolbar { gap: .5rem 1.5rem; margin: .5rem 0; }
.song-controls { gap: .25rem .75rem; }
.song-controls:empty { display: none; }
.song-head { font-size: .95rem; }
.song-head ul { margin: 0; padding-left: 1.25rem; }
.play { display: flex; flex-wrap: wrap; gap: .125rem 1rem; margin: 0 0 .25rem; }
.play .key { text-transform: capitalize; }
.muted, .unchecked, .is-unchecked, .is-unchecked b { color: var(--muted); font-weight: normal; }
.unchecked { font-size: .85em; font-style: italic; }
.song-head summary { cursor: pointer; }
.song-head summary .badge { margin-left: .25rem; }
.song-head details > ul { margin-top: .5rem; }
.badge { display: inline-block; padding: 0 .5rem; border-radius: .75rem; font-size: .85rem; font-weight: 600; background: var(--badge); }
.state-complete { background: var(--ok-bg); color: var(--ok-fg); }
.state-review { background: var(--review-bg); color: var(--review-fg); }
.state-incomplete { background: var(--bad-bg); color: var(--bad-fg); }
.todo { color: var(--soft); }
.about { display: grid; grid-template-columns: max-content 1fr; gap: .25rem 1rem; margin: .75rem 0 0; }
.about dt { font-weight: 600; }
.about dd { margin: 0; min-width: 0; overflow-wrap: anywhere; }
.transpose, .textsize { display: inline-flex; align-items: center; gap: .25rem; margin: 0; }
.transpose button, .textsize button { font: inherit; min-width: 2.75rem; min-height: 2.75rem; padding: .25rem .5rem; border: 1px solid var(--border); border-radius: .4rem; background: var(--badge); color: var(--fg); }
.transpose button:disabled, .textsize button:disabled { opacity: .45; }
.visually-hidden { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
"""


def page(title, body, depth, scripts=(), *, song=False):
    up = '../' * depth
    script_tag = ''.join(f'<script src="{up}{name}" defer></script>\n' for name in scripts)
    body_attr = ' class="song-page"' if song else ''
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{escape(title)}</title>
<style>{STYLE}</style>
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
            (out / slug / f'{stem}.html').write_text(page(stem, body, 1, SONG_SCRIPTS, song=True), encoding='utf-8')
    print(f'{counts["error"]} songs rendered raw, {counts["warning"]} warnings in {counts["songs"]} songs')
    return songs


def build_lists(out, songs):
    for slug, _, label in CATEGORIES:
        body = f'<h1>{escape(label)}</h1>\n' + song_list((quote(stem) + '.html', stem) for stem in songs[slug])
        (out / slug / 'index.html').write_text(page(label, body, 1, LIST_SCRIPTS), encoding='utf-8')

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
    (out / 'index.html').write_text(page('Tabs', body, 0, LIST_SCRIPTS), encoding='utf-8')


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
    for name in SONG_SCRIPTS + LIST_SCRIPTS:
        shutil.copy(SCRIPTS / name, out / name)
    build_lists(out, songs)
    build_docs(out)
    print(f'built {sum(map(len, songs.values()))} songs and {len(DOCS)} docs into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
