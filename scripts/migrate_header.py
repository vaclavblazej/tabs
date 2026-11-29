#!/usr/bin/env python3
"""Convert the legacy `key: value` header of .tab files to YAML front matter
(see docs/tab-header.schema.json).

Usage: migrate_header.py [--dry-run] PATH...   (files or directories)

Facts stated by the old header are written as stated. capo, pitch and tuning
that the old header does not state get the defaults 0, 0 and standard, and a
todo item to check them. Every file gets status 'review' ('incomplete' if the
old header lists missing parts) with a todo item to review the whole tab.
Anything else not stated is left out so that check_headers.py flags it.
title/artist come from the filename and files are never renamed. Files that
already start with '---' and symlinks are skipped.
"""

import json
import re
import sys
from pathlib import Path

URL_RE = re.compile(r'https?://[^\s)]+')
KEY_LINE_RE = re.compile(r'^([^\s:\[][^:\[]{0,39}?)\s*:\s+(.*)$')
_CHORD = r"[A-H](?:#|b)?(?:m|mi|maj|min|dim|aug|sus|add)?\d*(?:sus\d|add\d|b\d)?(?:/[A-H](?:#|b)?)?\??[.,']*"
CHORD_TOKEN_RE = re.compile(rf"^(?:{_CHORD})+$|^\[\d+x\]$|^[|?-]$")

SOURCE_KEYS = {
    'source': {}, 'souce': {}, 'soruce': {}, 'source page': {}, 'text source': {},
    'original': {}, 'original tabs': {},
    'original chords': {'used': ['chords']},
    'solo original': {'used': ['solo']},
    'original motive': {'note': 'motive'},
    'awesome original tab': {'note': 'awesome original tab'},
    'source video': {'note': 'video'},
    'source cover': {'note': 'cover'},
    'tab source': {'note': 'tab source'},
    'lyrics': {'used': ['lyrics']},
    'inspiration': {'used': ['inspiration']},
}
MEDIA_KEYS = {
    'audio': {'type': 'audio'},
    'video': {'type': 'video'},
    'song video': {'type': 'video'},
    'live': {'setting': 'live'},
    'live audio': {'type': 'audio', 'setting': 'live'},
    'video live': {'type': 'video', 'setting': 'live'},
    'live video': {'type': 'video', 'setting': 'live'},
    'mixed audio': {'type': 'audio', 'note': 'mixed'},
    'original audio': {'type': 'audio', 'note': 'original'},
    'cover': {'performer': 'other'},
    'video cover': {'type': 'video', 'performer': 'other'},
    'video aucoustic': {'type': 'video', 'note': 'acoustic'},
    'arrangement video': {'type': 'video', 'note': 'arrangement'},
    'lotr video': {'type': 'video', 'note': 'LOTR'},
    'e version': {'note': 'E version'},
    'tutorial': {'content': 'tutorial'},
    'howto': {'content': 'tutorial'},
    'video tutorial': {'type': 'video', 'content': 'tutorial'},
    'original tutorial': {'content': 'tutorial', 'note': 'original'},
}
CREDIT_KEYS = {'source by', 'tabbed by'}
SCALAR_KEYS = {'author': 'composer', 'text': 'lyricist', 'capo': 'capo', 'tuning': 'tuning', 'note': 'notes'}
KNOWN_KEYS = set(SOURCE_KEYS) | set(MEDIA_KEYS) | CREDIT_KEYS | set(SCALAR_KEYS) | {'tutorial & source video'}

DEFAULTS = {'capo': 0, 'pitch': 0, 'tuning': 'standard'}
FIELD_ORDER = ['title', 'artist', 'composer', 'lyricist', 'capo', 'pitch', 'tuning',
               'status', 'source', 'media', 'notes']
SOURCE_ORDER = ['url', 'author', 'used', 'changes', 'note']
MEDIA_ORDER = ['url', 'type', 'setting', 'performer', 'release', 'content',
               'capo', 'pitch', 'tuning', 'note']
STATUS_ORDER = ['state', 'todo']


def split_name(stem):
    if ' - ' in stem:
        artist, title = stem.split(' - ', 1)
        return artist, title
    return None, stem


def is_chord_line(line):
    tokens = line.split()
    return bool(tokens) and all(CHORD_TOKEN_RE.match(t) for t in tokens)


def is_body_start(line):
    return (line.startswith('[') or line.startswith(' ') or line.startswith('\t')
            or re.match(r'^[eBGDAER]\|', line) is not None or is_chord_line(line))


def is_known_key_line(line):
    m = KEY_LINE_RE.match(line.strip())
    if m:
        key = re.sub(r'\([^)]*\)', '', m.group(1)).strip().lower()
        return key in KNOWN_KEYS or key in ('original tuning', 'originally')
    return re.fullmatch(r'(capo|tone|tuning)\s+[+-]?\d+', line.strip(), re.I) is not None


def split_header(lines):
    """Return (header_lines, body_start_index)."""
    header = []
    blanks = 0
    i = 0
    for i, line in enumerate(lines):
        if not line.strip():
            blanks += 1
            if blanks >= 2 and header:
                nxt = next((l for l in lines[i + 1:] if l.strip()), '')
                if not is_known_key_line(nxt):
                    break
            continue
        if is_body_start(line):
            break
        blanks = 0
        header.append(line.rstrip())
    else:
        i = len(lines)
    while i < len(lines) and not lines[i].strip():
        i += 1
    return header, i


def join_notes(*parts):
    return ', '.join(p for p in parts if p) or None


class Header:
    def __init__(self):
        self.data = {}
        self.todo = []
        self.credits = []
        self.warnings = []

    def note(self, text):
        self.data.setdefault('notes', []).append(text.strip())

    def scalar(self, field, value, raw):
        if field in self.data and self.data[field] != value:
            self.note(raw)
            self.warnings.append(f'conflicting {field}, kept as note: {raw!r}')
        else:
            self.data[field] = value

    def entries(self, field, attrs, value, extra_note):
        """Add one entry per URL in value; text around the URLs becomes the note."""
        value = re.sub(r'\(\s*(https?://[^\s)]+)\s*\)', r' \1 ', value)
        urls = URL_RE.findall(value)
        rest = re.sub(r'\s+and\s+', ' ', URL_RE.sub(' ', value))
        rest = re.sub(r'\s+', ' ', re.sub(r'^[\s:,]+|[\s:,]+$', '', rest)).strip()
        m = re.fullmatch(r'\(([^()]*)\)', rest)
        if m:
            rest = m.group(1).strip()
        base = {k: v for k, v in attrs.items() if k != 'note'}
        if field == 'media':
            rest = self.media_qualifier(rest, base)
        note = join_notes(attrs.get('note'), extra_note, rest)
        targets = urls or [None]
        for url in targets:
            entry = dict(base)
            if url:
                entry['url'] = url
            if note:
                entry['note'] = note
            self.data.setdefault(field, []).append(entry)
        return bool(urls)

    def drop_last(self, field, raw):
        """Undo an entry that has no URL and keep the line as a note instead."""
        self.data[field].pop()
        if not self.data[field]:
            del self.data[field]
        self.note(raw)
        self.warnings.append(f'{field} without URL, kept as note: {raw!r}')

    def media_qualifier(self, qualifier, attrs):
        """Parse '(capo 2)' / '(tuning -1)' style key qualifiers into attrs; return leftover text."""
        if not qualifier:
            return None
        m = re.fullmatch(r'capo (\d+)', qualifier)
        if m:
            attrs['capo'] = int(m.group(1))
            return None
        m = re.fullmatch(r'tun\w* ([+-]?\d+)', qualifier)
        if m:
            attrs['pitch'] = int(m.group(1))
            return None
        return qualifier

    def add_line(self, line):
        raw = line.strip()
        m = KEY_LINE_RE.match(raw)
        if m and not URL_RE.match(raw):
            key, value = m.group(1).strip(), m.group(2).strip()
            qualifier = None
            pm = re.search(r'\(([^)]*)\)', key)
            if pm:
                qualifier = pm.group(1).strip()
                key = (key[:pm.start()] + key[pm.end():]).strip()
            lkey = key.lower()
            if lkey == 'tutorial & source video':
                self.entries('source', {}, value, 'tutorial video')
                self.entries('media', {'type': 'video', 'content': 'tutorial'}, value, None)
            elif lkey in SOURCE_KEYS:
                if not self.entries('source', SOURCE_KEYS[lkey], value, qualifier):
                    self.drop_last('source', raw)
            elif lkey in MEDIA_KEYS:
                attrs = dict(MEDIA_KEYS[lkey])
                leftover = self.media_qualifier(qualifier, attrs)
                if not self.entries('media', attrs, value, leftover):
                    self.drop_last('media', raw)
            elif lkey in CREDIT_KEYS:
                self.credits.append((value, raw))
            elif lkey in SCALAR_KEYS and not qualifier:
                self.add_scalar(SCALAR_KEYS[lkey], value, raw)
            else:
                self.note(raw)
                self.warnings.append(f'unknown key, kept as note: {raw!r}')
            return
        if URL_RE.fullmatch(raw):
            self.entries('media', {}, raw, None)
            self.warnings.append(f'bare URL, added to media with nothing else known: {raw!r}')
            return
        m = re.fullmatch(r'capo\s+(\d+)', raw, re.I)
        if m:
            self.scalar('capo', int(m.group(1)), raw)
            return
        m = re.fullmatch(r'(?:tone|tuning)\s+([+-]?\d+)', raw, re.I)
        if m:
            self.scalar('pitch', int(m.group(1)), raw)
            return
        if re.fullmatch(r'drop [A-G]', raw, re.I):
            self.scalar('tuning', raw, raw)
            return
        if raw.startswith('!'):
            self.todo.append(raw.lstrip('! '))
            return
        self.note(raw)
        self.warnings.append(f'free text, kept as note: {raw!r}')

    def add_scalar(self, field, value, raw):
        if field == 'notes':
            if value.startswith('!') or value.lower().startswith('missing'):
                self.todo.append(value.lstrip('! '))
            else:
                self.note(value)
        elif field == 'capo':
            if re.fullmatch(r'\d+', value):
                self.scalar('capo', int(value), raw)
            else:
                self.note(raw)
                self.warnings.append(f'capo is not a number, kept as note: {raw!r}')
        elif field == 'tuning':
            if re.fullmatch(r'[+-]?\d+', value):
                self.scalar('pitch', int(value), raw)
            else:
                self.scalar('tuning', value, raw)
        else:
            self.scalar(field, value, raw)

    def finish(self):
        sources = [s for s in self.data.get('source', []) if 'url' in s]
        for value, raw in self.credits:
            if len(sources) == 1 and 'author' not in sources[0]:
                sources[0]['author'] = value
            else:
                self.note(raw)
                self.warnings.append(f'credit not attributable to a single source, kept as note: {raw!r}')
        defaulted = [f for f in DEFAULTS if f not in self.data]
        for field in defaulted:
            self.data[field] = DEFAULTS[field]
        todo = list(self.todo)
        if defaulted:
            todo.append(f'check {join_words(defaulted)} against the recording (defaults)')
        todo.append('review the whole tab against the recording')
        self.data['status'] = {'state': 'incomplete' if self.todo else 'review', 'todo': todo}
        return self.data


def join_words(words):
    return words[0] if len(words) == 1 else f'{", ".join(words[:-1])} and {words[-1]}'


PLAIN_SAFE = re.compile(r'^[A-Za-z0-9À-ž(][^#]*$')
YAML_RESERVED = {'yes', 'no', 'true', 'false', 'on', 'off', 'null', 'y', 'n', '~'}


def yaml_scalar(value):
    if isinstance(value, int):
        return str(value)
    s = str(value)
    needs_quote = (not PLAIN_SAFE.match(s) or ': ' in s or s.endswith(':')
                   or ' #' in s or s.lower() in YAML_RESERVED
                   or re.fullmatch(r'[+-]?[\d.]+(e[+-]?\d+)?', s, re.I)
                   or s != s.strip())
    return json.dumps(s, ensure_ascii=False) if needs_quote else s


def emit_mapping(mapping, order, indent, first_prefix=None):
    out = []
    for i, key in enumerate(k for k in order if k in mapping):
        lead = first_prefix if (i == 0 and first_prefix) else ' ' * indent
        value = mapping[key]
        if isinstance(value, list) and all(not isinstance(v, (dict, list)) for v in value) \
                and key in ('used',):
            out.append(f'{lead}{key}: [{", ".join(yaml_scalar(v) for v in value)}]')
        elif isinstance(value, list):
            out.append(f'{lead}{key}:')
            for item in value:
                out.extend(emit_item(item, key, indent + 2))
        elif isinstance(value, dict):
            out.append(f'{lead}{key}:')
            out.extend(emit_mapping(value, STATUS_ORDER, indent + 2))
        else:
            out.append(f'{lead}{key}: {yaml_scalar(value)}')
    return out


def emit_item(item, field, indent):
    if isinstance(item, dict):
        order = SOURCE_ORDER if field == 'source' else MEDIA_ORDER
        return emit_mapping(item, order, indent + 2, first_prefix=' ' * indent + '- ')
    return [f'{" " * indent}- {yaml_scalar(item)}']


def emit_yaml(data):
    return '\n'.join(['---'] + emit_mapping(data, FIELD_ORDER, 0) + ['---']) + '\n'


def migrate_text(text, stem):
    lines = text.split('\n')
    header_lines, body_idx = split_header(lines)
    hdr = Header()
    artist, title = split_name(stem)
    hdr.data['title'] = title
    if artist:
        hdr.data['artist'] = artist
    for line in header_lines:
        hdr.add_line(line)
    data = hdr.finish()
    body = '\n'.join(lines[body_idx:])
    return emit_yaml(data) + '\n' + body, header_lines, hdr.warnings


def iter_tabs(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(p.rglob('*.tab'))
        else:
            yield p


def main(argv):
    dry = '--dry-run' in argv
    paths = [a for a in argv if a != '--dry-run']
    if not paths:
        print(__doc__)
        return 1
    for path in iter_tabs(paths):
        if path.is_symlink():
            print(f'{path}: symlink, skipped (its target is migrated under its own name)')
            continue
        text = path.read_text(encoding='utf-8')
        if text.startswith('---\n'):
            continue
        new_text, _, warnings = migrate_text(text, path.stem)
        for w in warnings:
            print(f'{path}: {w}')
        if not dry:
            path.write_text(new_text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
