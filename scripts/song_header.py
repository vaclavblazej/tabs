"""Render the YAML header of a .tab file as the block on top of its song page.

A capo, pitch or tuning value is "unchecked" when a status.todo item names
that field as a word. Labels and the fixed values of the schema are
translated (i18n.py); free text, such as notes and todo items, stays as written.
"""

import re
from html import escape
from urllib.parse import urlsplit

import i18n
import yaml

PLAYING = ('capo', 'pitch', 'tuning', 'key', 'time', 'tempo')
SKIP = ('title', 'status') + PLAYING
# shown under How to play; the rest goes to Resources
HOW = ('notes',)
# state: string key of its label
STATES = {'complete': 'state.complete', 'review': 'state.review', 'incomplete': 'state.incomplete'}
PLAIN = ('type', 'setting', 'release', 'content', 'note')


def front_matter(text):
    lines = [line.rstrip('\r') for line in text.split('\n')]
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        return {}
    data = yaml.safe_load('\n'.join(lines[1:lines.index('---', 1)]))
    return data if isinstance(data, dict) else {}


def unchecked_fields(data, todo):
    return {key for key in PLAYING if key in data
            if any(re.search(rf'\b{re.escape(str(key))}\b', item, re.IGNORECASE) for item in todo)}


def text(value):
    return ', '.join(map(str, value)) if isinstance(value, list) else str(value)


def translated(key, value):
    """The value as HTML, each item translated when the schema fixes it (value.KEY.VALUE)."""
    def one(v):
        k = f'value.{key}.{v}'
        return i18n.tag('span', k) if i18n.has(k) else escape(str(v))
    return ', '.join(map(one, value)) if isinstance(value, list) else one(value)


def badge(state):
    key = STATES.get(state)
    label = i18n.tag('span', key) if key else escape(state)
    return f'<span class="badge state-{escape(state)}">{label}</span>'


def link(url):
    url = str(url)
    try:
        host = urlsplit(url).hostname
    except ValueError:
        host = None
    if not url.startswith(('http://', 'https://')) or not host:
        return escape(url)
    return f'<a href="{escape(url)}">{escape(host.removeprefix("www."))}</a>'


def entry(item):
    if not isinstance(item, dict):
        return escape(text(item))
    parts = []
    for key, value in item.items():
        if key == 'url':
            continue
        if key in PLAIN:
            parts.append(translated(key, value))
        elif key == 'author':
            parts.append(i18n.tag('span', 'entry.author', v=text(value)))
        else:
            label = i18n.tag('span', f'entry.{key}') if i18n.has(f'entry.{key}') else escape(str(key))
            parts.append(f'{label} {translated(key, value)}')
    details = ', '.join(parts)
    if 'url' not in item:
        return details
    return link(item['url']) + (f' <span class="muted">{details}</span>' if details else '')


def value_html(value):
    if not isinstance(value, list):
        return escape(text(value))
    items = [entry(item) for item in value]
    if len(items) == 1:
        return items[0]
    return '<ul>' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>'


def playing_value(key, value):
    """The value as HTML."""
    if key == 'pitch' and isinstance(value, int) and value > 0:
        return f'+{value}'
    if key == 'tempo' and isinstance(value, int):
        return i18n.tag('span', 'song.bpm', v=value)
    return translated(key, value)


def render(data, chords=False):
    """chords: the tab has chords; chords.js draws them and bars.js their beats, when time is known."""
    status = data.get('status') if isinstance(data.get('status'), dict) else {}
    todo = [str(t) for t in status.get('todo') or []]
    unchecked = unchecked_fields(data, todo)

    def mark(key):
        return ' ' + i18n.tag('span', 'song.unchecked', ' class="unchecked"') if key in unchecked else ''

    def label(key):
        k = f'field.{key}'
        return i18n.tag('dt', k) if i18n.has(k) else f'<dt>{escape(str(key).capitalize())}</dt>'

    out = ['<div class="song-head">']
    play = []
    for k in PLAYING:
        if k in data:
            play.append(f'<span class="field{" is-unchecked" if k in unchecked else ""}" data-field="{k}">'
                        + i18n.tag('span', f'play.{k}', ' class="key"')
                        + f' <b>{playing_value(k, data[k])}</b>{mark(k)}</span>')
        if k == 'key' and chords:
            play.append('<div class="transpose"></div>')  # filled by transpose.js
    if play:
        out.append('<div class="play">' + '\n'.join(play) + '</div>')

    state_badge = badge(str(status.get('state', 'unknown')))
    def about(keys):
        rows = [f'{label(k)}<dd>{value_html(data[k])}</dd>' for k in keys]
        return ['<dl class="about">\n' + '\n'.join(rows) + '\n</dl>'] if rows else []

    how = ['<div class="song-chords chord-sheet"></div>'] if chords else []
    beats = re.match(r'\d+', str(data.get('time', '')))
    if chords and beats:
        how.append(f'<div class="song-bars" data-beats="{beats.group()}"></div>')
    how += about([k for k in HOW if k in data])
    resources = []
    if todo:
        resources.append('<ul class="todo" lang="en">' + ''.join(f'<li>{escape(t)}</li>' for t in todo) + '</ul>')
    resources += about([k for k in data if k not in SKIP + HOW])

    out.append('<div class="song-details">')
    if how:
        out += [f'<details><summary>{i18n.tag("span", "song.how")}</summary>', *how, '</details>']
    if resources:
        out += [f'<details><summary>{i18n.tag("span", "song.resources")} {state_badge}</summary>', *resources, '</details>']
    else:
        out.append(state_badge)
    out += ['</div>', '</div>']
    return '\n'.join(out)
