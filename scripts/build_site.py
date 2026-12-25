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
import sys
import unicodedata
from html import escape, unescape
from math import ceil
from pathlib import Path
from urllib.parse import quote

import check_headers
import i18n
import markdown
import schema_docs
import song_header
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent / 'code'))
import convert  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = 'https://github.com/vaclavblazej/tabs'
RAW_URL = 'https://raw.githubusercontent.com/vaclavblazej/tabs/main'
SCRIPTS = ROOT / 'scripts'
SONG_SCRIPTS = ('chords.js', 'transpose.js', 'textsize.js', 'beats.js', 'bars.js', 'metronome.js', 'overlay.js', 'fit.js')
LIST_SCRIPTS = ('search.js',)
REVIEW_SCRIPTS = ('review.js',)
TEMPO_SCRIPTS = ('metronome.js', 'tempo.js')
CHORD_SCRIPTS = ('chords.js',)
ASSETS = ('style.css', 'theme.js', 'notation.js', 'keys.js', 'offline.js', 'suggest.js', 'sw.js', 'manifest.webmanifest', 'favicon.svg')
SITE_URL = 'https://vaclavblazej.github.io/tabs/'
MARKER = '.build_site'
SONG_CACHE = {}

# slug, folder, string key of the category name (strings.json)
CATEGORIES = [
    ('czech', ROOT / 'songs' / 'czech', 'category.czech'),
    ('english', ROOT / 'songs' / 'english', 'category.english'),
    ('extras-czech', ROOT / 'extras' / 'czech', 'category.extras-czech'),
    ('extras-english', ROOT / 'extras' / 'english', 'category.extras-english'),
    ('melodies', ROOT / 'extras' / 'melodies', 'category.melodies'),
]
# each song is tagged with the folders of its path (extras/czech: extras, czech);
# the search on the home page filters by these tags
EXTRAS = 'extras'
# folder: (lang attribute of its songs, string key of the search choice)
LANGUAGES = {'czech': ('cs', 'list.czech'), 'english': ('en', 'list.english')}
DESCRIPTIONS = {'melodies': 'song.descriptionMelody'}
DOCS = [
    ('tab_format', 'docs.tabFormat', lambda: (ROOT / 'docs' / 'tab_format.md').read_text(encoding='utf-8')),
    ('tab-header', 'docs.header', lambda: schema_docs.generate(schema_docs.load_schema())),
]


def page(title, body, depth, scripts=(), *, title_key=None, song=False, wide=False, description=None, base='', heading=''):
    """A whole page, with the heading in the top bar if given; title is the text, or title_key its string key. description: (key, args)."""
    up = '../' * depth
    base_tag = f'<base href="{base}">\n' if base else ''
    title_tag = i18n.tag('title', title_key) if title_key else f'<title>{escape(title)}</title>'
    description_tag = ''
    if description:
        key, args = description
        description_tag = f'<meta name="description"{i18n.attrs(args=args, content=key)}>\n'
    script_tag = ''.join(f'<script src="{up}{name}" defer></script>\n' for name in scripts)
    # with a song open, its name stands in the place of the site's
    note = ('<svg class="note" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
            '<ellipse cx="9" cy="18" rx="4.5" ry="3.5" transform="rotate(-20 9 18)"/>'
            '<path d="M11.5 2h2c.3 3.5 6 4.5 5 11-.8-3-2.8-4.3-5-4.8V18h-2z"/></svg>')
    home = (f'<a class="site-title" href="{up}index.html"{i18n.attrs(title="nav.songs", aria_label="nav.songs")}>{note}</a>' if song
            else f'<a class="site-title" href="{up}index.html">{note}Tabs</a>')
    body_attr = ' class="song-page"' if song else ' class="wide"' if wide else ''
    return f"""<!doctype html>
<html lang="{i18n.LANGS['en']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
{base_tag}{title_tag}
{description_tag}<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{up}manifest.webmanifest">
<meta name="theme-color" content="#fbf4e8" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1f1a16" media="(prefers-color-scheme: dark)">
<link rel="stylesheet" href="{up}style.css">
<script src="{up}i18n.js"></script>
<script src="{up}theme.js"></script>
<script src="{up}notation.js"></script>
<script src="{up}keys.js" defer></script>
<script src="{up}offline.js" defer></script>
<script src="{up}suggest.js" defer></script>
{script_tag}</head>
<body{body_attr}>
<header class="bar"><div class="bar-in">
<nav{i18n.attrs(aria_label='nav.label')}>{home}</nav>{heading}
<nav class="pages"{i18n.attrs(aria_label='nav.pages')}>{i18n.tag('a', 'nav.chords', f' href="{up}chords.html"')}{i18n.tag('a', 'nav.tempo', f' href="{up}tempo.html"')}{i18n.tag('a', 'nav.docs', f' href="{up}docs/index.html"')}</nav>
<div class="tools"></div>
</div></header>
{body}
</body>
</html>
"""


def sort_key(name):
    return unicodedata.normalize('NFD', name).encode('ascii', 'ignore').decode().casefold()


def link_list(items, cls=''):
    """items: (href, string key)"""
    lis = '\n'.join('<li>' + i18n.tag('a', key, f' href="{href}"') + '</li>' for href, key in items)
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
    languages = '\n'.join(f'<label><input type="radio" name="lang" value="{code}"> {i18n.tag("span", key)}</label>'
                          for code, (_, key) in LANGUAGES.items() if code in present)
    search = i18n.attrs(placeholder='list.searchPlaceholder', aria_label='list.searchLabel')
    return f"""<form class="search" role="search" hidden>
<input type="search" name="q"{search} aria-keyshortcuts="/" autocomplete="off" spellcheck="false" enterkeyhint="go">
<div class="facets">
<label class="toggle"><input type="checkbox" name="{EXTRAS}" data-tag="{EXTRAS}"> {i18n.tag('span', 'list.extras')}</label>
<fieldset class="choice">{i18n.tag('legend', 'list.language', ' class="visually-hidden"')}
<label><input type="radio" name="lang" value="" checked> {i18n.tag('span', 'list.all')}</label>
{languages}
</fieldset>
</div>
</form>
<p class="count" aria-live="polite">{i18n.tag('span', 'list.count', n=main)}</p>
<ul class="songs">
{lis(False)}
</ul>
<hr class="more">
<ul class="songs more"{i18n.attrs(aria_label='list.extras')}>
{lis(True)}
</ul>
{i18n.tag('p', 'list.empty', ' class="empty" hidden')}"""


def redirect(title_key, target, depth):
    """A page kept so old links work; it sends the reader to the home page with the matching facets."""
    up = '../' * depth
    url = escape(up + target)
    body = f'{i18n.tag("h1", title_key)}\n{i18n.markup("p", "redirect.text", url=up + target)}'
    html = page(None, body, depth, title_key=title_key)
    charset = '<meta charset="utf-8">\n'
    return html.replace(charset, f'{charset}<meta http-equiv="refresh" content="0; url={url}">\n', 1)


def fit_tabs(fragment, lang=None):
    """Mark each tab with the dimensions needed for responsive columns, and the song's language."""
    lang = f' lang="{lang}"' if lang else ''

    def mark(m):
        content = m.group(1)
        lines = unescape(re.sub(r'<[^>]*>', '', content)).splitlines()
        width = max(map(len, lines), default=0)
        sections = content.count('<span class="tab-section"')
        columns = max(1, min(sections, ceil(len(lines) / 24)))
        return (f'<pre class="tab" tabindex="0" role="region"{i18n.attrs(aria_label="song.tab")}{lang} '
                f'style="--cols:{width};--columns:{columns}">{content}</pre>')
    return re.sub(r'<pre>(.*?)</pre>', mark, fragment, flags=re.DOTALL)


def song_href(slug, stem, prefix=''):
    return f'{prefix}{slug}/{quote(stem)}.html'


def report(name, fragment, lines, counts):
    found = []
    if any(line.startswith('warning: ') for line in lines):
        counts['songs'] += 1
    for line in lines:
        m = re.match(r'(warning|error): (\d+): (.*)', line)
        if m:
            kind, no, msg = m.groups()
            counts[kind] += 1
            print(f'warning: {name}:{no}: {msg}' + (' (rendered raw)' if kind == 'error' else ''))
            found.append(f'line {no}: {msg}')
    if fragment is None:
        counts['error'] += 1
        print(f'warning: {name}: convert.py failed: {"".join(lines[-1:])}')
        found.append(f'convert.py failed: {"".join(lines[-1:])}')
    return found


def source_links(path):
    rel = quote(path.resolve().relative_to(ROOT).as_posix())
    edit = i18n.tag('a', 'song.edit', f' href="{REPO_URL}/edit/main/{rel}"')
    raw = i18n.tag('a', 'song.raw', f' href="{RAW_URL}/{rel}"')
    return f'<p class="source-links">{edit}{raw}</p>\n'


def same_as(path, pages):
    if not path.is_symlink():
        return ''
    target = pages.get(path.resolve())
    if target is None:
        return ''
    slug, stem = target
    return i18n.markup('p', 'song.sameAs', ' class="same-as"', href=song_href(slug, stem, '../'), title=stem) + '\n'


def review_record(slug, stem, path, data, build_warnings, header_problems):
    status = data.get('status') if isinstance(data.get('status'), dict) else {}
    todo = status.get('todo')
    todo = [str(t) for t in todo] if isinstance(todo, list) else []
    header_warnings = [f'{field}: {problem}' for field, problem, _, _ in header_problems]
    return {
        'slug': slug, 'stem': stem, 'state': str(status.get('state', 'unknown')), 'todo': todo,
        'build': build_warnings, 'header': header_warnings,
        'unchecked': [k for k in song_header.PLAYING if k in song_header.unchecked_fields(data, todo)],
    }


def song_heading(stem, attrs):
    """The song name, then the artist (a link to their songs), which gives way when the top bar is narrow."""
    artist, _, name = stem.rpartition(' - ')
    search = i18n.attrs(title='song.byArtist', args={'artist': artist})
    by = f' <a class="artist" href="../index.html?q={quote(artist, safe="")}"{search}>{escape(artist)}</a>' if artist else ''
    return f'\n<h1{attrs}><a class="name" href="{quote(stem)}.html" title="{escape(stem)}">{escape(name)}</a>{by}</h1>'


def read_song(path, schema):
    """(text, HTML fragment or None if convert.py failed, its messages, header data, header problems), kept until the file changes (for preview.py)"""
    source = path.read_bytes()
    known = SONG_CACHE.get(path)
    if known and known[0] == source:
        return known[1]
    text = path.read_text(encoding='utf-8', errors='replace')
    try:
        fragment, messages = convert.convert(source.decode('utf-8'))
    except Exception as e:  # one broken song must not stop the build
        fragment, messages = None, [f'{type(e).__name__}: {e}']
    try:
        data = song_header.front_matter(text)
    except yaml.YAMLError:
        data = {}
    song = text, fragment, messages, data, check_headers.check_file(path, schema)
    SONG_CACHE[path] = source, song
    return song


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
        lang = next((LANGUAGES[tag][0] for tag in tags(src) if tag in LANGUAGES), None)
        lang_attr = f' lang="{lang}"' if lang else ''
        for stem in songs[slug]:
            path = src / f'{stem}.tab'
            text, fragment, messages, data, header_problems = read_song(path, schema)
            warnings = report(f'{src.name}/{stem}.tab', fragment, messages, counts)
            if not path.is_symlink():
                records.append(review_record(slug, stem, path, data, warnings, header_problems))
            header = ''
            if fragment is not None:
                header = song_header.render(data, chords='<span class="chord' in fragment)
            else:
                fragment = f'{i18n.tag("p", "song.convertFailed")}\n<pre>\n{escape(text)}</pre>'
            rel = path.resolve().relative_to(ROOT).as_posix()
            key = f' data-key="{escape(str(data["key"]))}"' if 'key' in data else ''
            if isinstance(data.get('tempo'), int):
                key += f' data-tempo="{data["tempo"]}"' + (f' data-time="{escape(str(data["time"]))}"' if 'time' in data else '')
            body = f'''<main data-source="{escape(rel)}"{key}>
{same_as(path, pages)}<div class="song-toolbar">
{header}
<div class="song-controls"></div>
</div>
{fit_tabs(fragment, lang)}{source_links(path)}</main>'''
            description = (DESCRIPTIONS.get(slug, 'song.description'), {'title': stem})
            (out / slug / f'{stem}.html').write_text(
                page(stem, body, 1, SONG_SCRIPTS, song=True, description=description, heading=song_heading(stem, lang_attr)), encoding='utf-8')
    print(f'{counts["error"]} songs rendered raw, {counts["warning"]} warnings in {counts["songs"]} songs')
    return songs, records


def build_lists(out, songs):
    # the song lists of old links, now home page searches
    for slug, src, label in CATEGORIES:
        query = '&'.join([f'{EXTRAS}=1'] * (EXTRAS in tags(src))
                         + [f'lang={tag}' for tag in tags(src) if tag in LANGUAGES])
        (out / slug / 'index.html').write_text(redirect(label, 'index.html' + '?' * bool(query) + query, 1),
                                               encoding='utf-8')
    (out / 'all.html').write_text(redirect('category.all', 'index.html', 0), encoding='utf-8')
    (out / 'extras').mkdir()
    (out / 'extras' / 'index.html').write_text(redirect('category.extras', f'index.html?{EXTRAS}=1', 1),
                                               encoding='utf-8')

    all_songs = faceted_list(songs)
    body = f"""<h1 class="visually-hidden">Tabs</h1>
{all_songs}
{i18n.tag('h2', 'home.docsHeading')}
<p>{i18n.tag('a', 'home.docsLink', ' href="docs/index.html"')}</p>
{i18n.tag('h2', 'home.sourceHeading')}
{i18n.markup('p', 'home.source', repo=REPO_URL)}
"""
    (out / 'index.html').write_text(
        page('Tabs', body, 0, LIST_SCRIPTS, description=('site.description', None)), encoding='utf-8')

    # GitHub Pages serves this for any missing path, so links resolve against <base>
    body = f"""{i18n.tag('h1', 'notFound.title')}
{i18n.markup('p', 'notFound.text')}
{all_songs}
"""
    (out / '404.html').write_text(page(None, body, 0, LIST_SCRIPTS, title_key='notFound.title', base=SITE_URL),
                                  encoding='utf-8')


def issue_cell(items, what):
    """what: string key; the items are in English"""
    if not items:
        return '<td data-sort="0">0</td>'
    lis = ''.join(f'<li>{escape(i)}</li>' for i in items)
    summary = f'<span aria-hidden="true">{len(items)}</span>' + i18n.tag('span', what, ' class="visually-hidden"', n=len(items))
    return f'<td data-sort="{len(items)}"><details><summary>{summary}</summary><ul lang="en">{lis}</ul></details></td>'


def build_review(out, records):
    states = sorted({r['state'] for r in records})
    order = {state: i for i, state in enumerate(song_header.STATES)}
    categories = {slug: key for slug, _, key in CATEGORIES}
    rows = []
    for r in sorted(records, key=lambda r: sort_key(r['stem'])):
        state = r['state']
        unchecked = ', '.join(i18n.tag('span', f'play.{k}') for k in r['unchecked'])
        rows.append(
            f'<tr data-state="{escape(state)}" data-build="{len(r["build"])}" data-header="{len(r["header"])}" '
            f'data-todo="{len(r["todo"])}" data-unchecked="{len(r["unchecked"])}">'
            f'<td><a href="{song_href(r["slug"], r["stem"])}">{escape(r["stem"])}</a></td>'
            + i18n.tag('td', categories[r['slug']])
            + f'<td data-sort="{order.get(state, len(order))}">{song_header.badge(state)}</td>'
            + issue_cell(r['todo'], 'review.todoItems') + issue_cell(r['build'], 'review.buildWarnings')
            + issue_cell(r['header'], 'review.headerWarnings')
            + f'<td data-sort="{len(r["unchecked"])}">{unchecked}</td></tr>')

    def option(value, key):
        return i18n.tag('option', key, f' value="{escape(value)}"') if i18n.has(key) else \
            f'<option value="{escape(value)}">{escape(value)}</option>'
    options = ''.join(option(s, song_header.STATES.get(s, '')) for s in states)
    issues = ''.join(option(value, key) for value, key in [
        ('', 'review.anyIssue'), ('todo', 'review.withTodo'), ('build', 'review.withBuild'),
        ('header', 'review.withHeader'), ('unchecked', 'review.withUnchecked')])
    columns = [('review.song', False), ('review.category', False), ('review.state', True), ('review.todo', True),
               ('review.build', True), ('review.header', True), ('review.unchecked', True)]
    button = ' type="button"'
    head = ''.join(f'<th{" data-numeric" if numeric else ""}>{i18n.tag("button", key, button)}</th>'
                   for key, numeric in columns)
    search = i18n.attrs(placeholder='list.searchPlaceholder', aria_label='list.searchLabel')
    total = len(records)
    body = f"""{i18n.tag('h1', 'review.title')}
{i18n.tag('p', 'review.intro')}
<form class="review-filter" role="search" hidden>
<input type="search" name="q"{search} aria-keyshortcuts="/" autocomplete="off" spellcheck="false">
<select name="state"{i18n.attrs(aria_label='review.state')}>{option('', 'review.anyState')}{options}</select>
<select name="issue"{i18n.attrs(aria_label='review.issue')}>
{issues}
</select>
</form>
{i18n.tag('p', 'list.count', ' class="count" aria-live="polite"', n=total)}
<table class="review">
<thead><tr>{head}</tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
"""
    (out / 'review.html').write_text(page(None, body, 0, REVIEW_SCRIPTS, title_key='review.title', wide=True),
                                     encoding='utf-8')


def build_tempo(out):
    """tempo.html: tap tempo and a metronome (tempo.js)."""
    def choice(cls, label, items):
        buttons = ''.join(i18n.tag('button', text, f' type="button" value="{value}"') if text else
                          f'<button type="button" value="{value}">{value}</button>' for value, text in items)
        heading = i18n.tag('span', label, ' class="choice-label"')
        return f'<div class="{cls}" role="group"{i18n.attrs(aria_label=label)}>{heading}{buttons}</div>'

    def step(value, text, key):
        return f'<button type="button" class="bpm-step" value="{value}"{i18n.attrs(aria_label=key)}>{text}</button>'
    minus = step(-5, '−5', 'tempo.minus5') + step(-1, '−', 'tempo.minus1')
    plus = step(1, '+', 'tempo.plus1') + step(5, '+5', 'tempo.plus5')
    times = choice('time-choice', 'tempo.time', [(t, None) for t in ('2/4', '3/4', '4/4', '5/4', '6/8', '7/8')])
    subs = choice('sub-choice', 'tempo.subdivision', [('1', 'tempo.quarters'), ('2', 'tempo.eighths'),
                                                      ('4', 'tempo.sixteenths'), ('3', 'tempo.triplets')])
    body = f"""{i18n.tag('h1', 'tempo.title')}
{i18n.tag('p', 'tempo.intro', ' class="tempo-intro"')}
<div class="tempo-page" hidden>
<section class="tap"{i18n.attrs(aria_label='tempo.tapHeading')}>
<button type="button" class="tap-pad"><span class="tap-bpm">0</span> <span class="tap-unit">BPM</span>
<span class="tap-count"></span></button>
<p class="tap-actions">{i18n.tag('button', 'tempo.reset', ' type="button" class="tap-reset"')}{i18n.tag('button', 'tempo.send', ' type="button" class="tap-send"')}</p>
</section>
<section class="metronome">
{i18n.tag('h2', 'tempo.metronome')}
<p class="bpm-row">{minus}<label class="bpm-field"><input type="number" name="bpm" min="20" max="400" inputmode="numeric"{i18n.attrs(aria_label='tempo.bpmLabel')}> <span>BPM</span></label>{plus}</p>
<div class="beat-dots" aria-hidden="true"></div>
{times}
{subs}
<p>{i18n.tag('button', 'tempo.start', ' type="button" class="metronome-start" aria-pressed="false"')}</p>
</section>
</div>
"""
    (out / 'tempo.html').write_text(page(None, body, 0, TEMPO_SCRIPTS, title_key='tempo.title',
                                         description=('tempo.description', None)), encoding='utf-8')


def build_chords(out):
    """chords.html: diagrams of the chords of one level or all, with a search (chords.js)."""
    search = i18n.attrs(placeholder='diagrams.search', aria_label='diagrams.search')
    tag_choices = '\n'.join(f'<label><input type="radio" name="tag" value="{tag}"> {i18n.tag("span", f"diagrams.{tag}")}</label>'
                            for tag in ('open', 'barre', 'power', 'jazz'))
    body = f"""{i18n.tag('h1', 'diagrams.title')}
<form class="search chord-search" role="search" autocomplete="off" hidden>
<input type="search" name="q"{search} aria-keyshortcuts="/" autocomplete="off" autocapitalize="off" spellcheck="false">
<div class="facets">
<fieldset class="choice">{i18n.tag('legend', 'diagrams.show', ' class="visually-hidden"')}
<label><input type="radio" name="show" value="beginner" checked> {i18n.tag('span', 'diagrams.beginner')}</label>
<label><input type="radio" name="show" value="intermediate"> {i18n.tag('span', 'diagrams.intermediate')}</label>
<label><input type="radio" name="show" value="advanced"> {i18n.tag('span', 'diagrams.advanced')}</label>
<label><input type="radio" name="show" value="all"> {i18n.tag('span', 'diagrams.all')}</label>
</fieldset>
<fieldset class="choice">{i18n.tag('legend', 'diagrams.tag', ' class="visually-hidden"')}
<label><input type="radio" name="tag" value="" checked> {i18n.tag('span', 'diagrams.anyTag')}</label>
{tag_choices}
</fieldset>
</div>
</form>
{i18n.tag('p', 'diagrams.intro')}
<div class="chord-sheet"></div>
{i18n.tag('p', 'diagrams.empty', ' class="empty" hidden')}
"""
    (out / 'chords.html').write_text(page(None, body, 0, CHORD_SCRIPTS, title_key='diagrams.title',
                                          description=('diagrams.description', None)), encoding='utf-8')


def build_docs(out):
    docs = out / 'docs'
    docs.mkdir()
    shutil.copy(schema_docs.SCHEMA_PATH, docs / schema_docs.SCHEMA_PATH.name)
    # the documents are only in English
    note = i18n.tag('p', 'docs.englishOnly', ' class="lang-note"')
    for name, title, source in DOCS:
        html = markdown.markdown(source(), extensions=['tables', 'fenced_code', 'toc'])
        html = re.sub(r'href="([^":/#]+)\.md(#[^"]*)?"', r'href="\1.html\2"', html)
        body = f'{note}\n<div lang="en">\n{html}\n</div>'
        (docs / f'{name}.html').write_text(page(None, body, 1, title_key=title), encoding='utf-8')
    body = i18n.tag('h1', 'docs.title') + '\n' + note + '\n' + link_list(
        [(f'{name}.html', title) for name, title, _ in DOCS]
        + [(schema_docs.SCHEMA_PATH.name, 'docs.schema')])
    (docs / 'index.html').write_text(page(None, body, 1, title_key='docs.title'), encoding='utf-8')


def write_offline_list(out):
    """offline.json: every page and asset for "Download all", their size in bytes, and a version that changes with the site."""
    skip = {MARKER, 'offline.json', 'sw.js'}
    files = sorted(p for p in out.rglob('*') if p.is_file() and p.name not in skip)
    digest = hashlib.sha256()
    pages = []
    size = 0
    for path in files:
        rel = path.relative_to(out).as_posix()
        digest.update(rel.encode() + b'\0' + path.read_bytes())
        pages.append(quote(rel))
        size += path.stat().st_size
        if path.name == 'index.html':
            # the folder URL serves the same page
            pages.append(quote(rel[:-len('index.html')]) or './')
            size += path.stat().st_size
    data = {'version': digest.hexdigest()[:16], 'size': size, 'pages': pages}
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
    for name in dict.fromkeys(SONG_SCRIPTS + LIST_SCRIPTS + REVIEW_SCRIPTS + TEMPO_SCRIPTS + CHORD_SCRIPTS + ASSETS):
        shutil.copy(SCRIPTS / name, out / name)
    transpose = (SCRIPTS / 'transpose.js').read_text(encoding='utf-8')
    difficulty = json.dumps(json.loads((SCRIPTS / 'chord_difficulty.json').read_text(encoding='utf-8')), ensure_ascii=False)
    (out / 'transpose.js').write_text(transpose.replace('null /* chord_difficulty.json */', difficulty), encoding='utf-8')
    chords = (SCRIPTS / 'chords.js').read_text(encoding='utf-8')
    shapes = json.dumps(json.loads((SCRIPTS / 'chord_shapes.json').read_text(encoding='utf-8')), ensure_ascii=False)
    (out / 'chords.js').write_text(chords.replace('null /* chord_shapes.json */', shapes), encoding='utf-8')
    (out / 'i18n.js').write_text(i18n.script((SCRIPTS / 'i18n.js').read_text(encoding='utf-8')), encoding='utf-8')
    build_lists(out, songs)
    build_review(out, records)
    build_chords(out)
    build_tempo(out)
    build_docs(out)
    write_offline_list(out)
    print(f'built {sum(map(len, songs.values()))} songs and {len(DOCS)} docs into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
