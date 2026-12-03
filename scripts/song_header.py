"""Render the YAML header of a .tab file as the block on top of its song page.

A capo, pitch or tuning value is "unchecked" when a status.todo item names
that field as a word.
"""

import re
from html import escape
from urllib.parse import urlsplit

import yaml

PLAYING = ('capo', 'pitch', 'tuning', 'time', 'tempo')
SKIP = ('title', 'artist', 'status') + PLAYING
STATES = {'complete': 'complete', 'review': 'needs review', 'incomplete': 'incomplete'}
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
            parts.append(text(value))
        elif key == 'author':
            parts.append(f'by {text(value)}')
        else:
            parts.append(f'{key} {text(value)}')
    details = escape(', '.join(parts))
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
    if key == 'pitch' and isinstance(value, int) and value > 0:
        return f'+{value}'
    if key == 'tempo' and isinstance(value, int):
        return f'{value} bpm'
    return text(value)


BEAT_KEY = ('<p class="beat-key">A chord or rest lasts a whole bar; marks after it: '
            '<b>.</b> 2 beats, <b>;</b> 3 beats, <b>\'</b> 1 beat, <b>"</b> half a beat; '
            'marks add up (<b>\'"</b> 1½ beats). '
            'Point at or tap a chord for its meaning.</p>')


def render(data, beats=False):
    status = data.get('status') if isinstance(data.get('status'), dict) else {}
    todo = [str(t) for t in status.get('todo') or []]
    unchecked = unchecked_fields(data, todo)

    def mark(key):
        return ' <span class="unchecked">(unchecked)</span>' if key in unchecked else ''

    out = ['<div class="song-head">']
    play = [f'<span class="field{" is-unchecked" if k in unchecked else ""}">'
            f'<span class="key">{k}</span> <b>{escape(playing_value(k, data[k]))}</b>{mark(k)}</span>'
            for k in PLAYING if k in data]
    if play:
        out.append('<p class="play">' + '\n'.join(play) + '</p>')

    state = str(status.get('state', 'unknown'))
    badge = f'<span class="badge state-{escape(state)}">{escape(STATES.get(state, state))}</span>'
    rows = [f'<dt>{escape(str(k).capitalize())}</dt><dd>{value_html(v)}</dd>'
            for k, v in data.items() if k not in SKIP]
    if todo or rows or beats:
        out.append(f'<details><summary>Song details {badge}</summary>')
        if todo:
            out.append('<ul class="todo">' + ''.join(f'<li>{escape(t)}</li>' for t in todo) + '</ul>')
        if rows:
            out.append('<dl class="about">\n' + '\n'.join(rows) + '\n</dl>')
        if beats:
            out.append(BEAT_KEY)
        out.append('</details>')
    else:
        out.append(badge)
    out.append('</div>')
    return '\n'.join(out)
