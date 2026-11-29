#!/usr/bin/env python3

# Simple script that enables views over tabs and basic operations over guitar tabs.

import re
import sys
from html import escape

class ParseError(Exception):
    def __init__(self, line_no, msg):
        super().__init__(line_no, msg)
        self.line_no, self.msg = line_no, msg

class Input:
    def __init__(self):
        self.lines = []
        try:
            while True:
                self.lines.append(input().rstrip('\r'))
        except EOFError:
            pass

    def get_all_input(self):
        return '\n'.join(self.lines)

inputstream = Input()

REPEAT = 'repeat '
REPEAT_ANY_CASE = re.compile(r'repeat\s', re.I)
COUNT_IN_LABEL = re.compile(r'(?<!\w)(\d+\s*[xX×]|[xX×]\s*\d+)(?!\w)')
COUNT_IN_PARENS = re.compile(r'\(\s*(\d+\s*[xX×]|[xX×]\s*\d+)\s*\)')
CHORD = re.compile(r'[A-G][#b]?\S*|\?')

class Section:
    def __init__(self, label, rest):
        self.label = label
        self.rest = rest
        self.lines = []

class Chord:
    def __init__(self, symbols):
        self.main = ""
        state = 0
        for (i,c) in enumerate(symbols):
            if state == 0:
                # must start with the main chord name
                if c in ['C','D','E','F','G','A','B']:
                    state += 1
                    continue
                break # fail
            elif state == 1:
                # may contain sharp or flat
                if c in ['#','b']:
                    pass
                state += 1
            elif state == 2:
                # may contain minor
                if c in ['m']:
                    pass
                state += 1
            elif state == 3:
                # may contain additional modifiers
                if symbols[i:i+3] in ['maj','add','sus','dim','aug']:
                    pass
                state += 1
            elif state == 4:
                # may contain extra numbers
                if symbols[i:] in ['6','7','6/9','5','11','13']:
                    pass
                state += 1


class ChordLine:
    def __init__(self, line):
        pass

class Song:
    def __init__(self):
        self.properties = {}
        self.sections = []
        self.error = None
        self.warnings = []

    def add_property(self, key, value):
        self.properties[key] = value

    def warn(self, line_no, msg):
        self.warnings.append(f'warning: {line_no}: {msg}')

def is_link(line):
    return line[:4] == 'http'

def make_link(name, link):
    return f'<a href="{escape(link)}">{escape(name)}</a>'

def make_property(name, value):
    return f'<span>{escape(name)}: {escape(value)}</span>'

def print_parse_error(song):
    html_string = []
    html_string.append(f'<p>Could not parse line {song.error.line_no}: {escape(song.error.msg)}; showing the raw tab.</p>')
    html_string.append('<pre>')
    html_string.append(escape(inputstream.get_all_input()))
    html_string.append('</pre>')
    return '\n'.join(html_string)

def song_to_html(song):
    if song.error:
        return print_parse_error(song)
    html_string = []
    html_string.append('<ul>')
    for (k,p) in song.properties.items():
        html_string.append('<li>')
        if is_link(p):
            html_string.append(make_link(k,p))
        else:
            html_string.append(make_property(k,p))
        html_string.append('</li>')
    html_string.append('</ul>')
    html_string.append('<pre>')
    for section in song.sections:
        html_string.append(f'<b>{escape(section.label)}</b>{escape(section.rest)}')
        for line in section.lines:
            html_string.append(escape(line))
    html_string.append('</pre>')
    return '\n'.join(html_string)

def entry_label(field, entry):
    keys = ['type', 'setting', 'performer', 'release', 'content', 'used', 'changes',
            'author', 'capo', 'pitch', 'tuning', 'note']
    parts = []
    for k in keys:
        if k in entry:
            v = entry[k]
            v = ', '.join(map(str, v)) if isinstance(v, list) else str(v)
            parts.append(v if k in ('type', 'setting', 'note', 'author') else f'{k} {v}')
    return f'{field} ({"; ".join(parts)})' if parts else field

def add_front_matter(song, data):
    def put(key, value):
        unique, n = key, 2
        while unique in song.properties:
            unique, n = f'{key} #{n}', n + 1
        song.add_property(unique, value)
    for key, value in data.items():
        if key in ('title', 'artist'):
            continue
        if key == 'status' and isinstance(value, dict):
            todo = value.get('todo') or []
            put('status', str(value.get('state', '?')) + (': ' + '; '.join(todo) if todo else ''))
        elif key in ('source', 'media') and isinstance(value, list):
            for entry in value:
                if isinstance(entry, dict):
                    put(entry_label(key, entry), entry.get('url') or entry.get('note', ''))
        elif isinstance(value, list):
            for item in value:
                put(key, str(item))
        else:
            put(key, str(value))

def check_line(song, no, line):
    if COUNT_IN_PARENS.search(line):
        song.warn(no, 'write the repeat count as [Nx], not (Nx)')
    if re.match(r' +\+', line):
        song.warn(no, 'write "+" at column 0 in place of the indent: "+   text"')
        return True
    if line.startswith('+'):
        if not line.startswith('+   '):
            song.warn(no, 'put 3 spaces after "+" so the text stays at column 4: "+   text"')
        return True
    return False

def parse_label(song, no, line):
    end = line.find(']')
    if end < 0:
        raise ParseError(no, 'section label without "]"')
    name = line[1:end].strip()
    if COUNT_IN_LABEL.search(name):
        song.warn(no, 'repeat count inside the label; write it after the label as [Nx]: "[repeat Chorus]  [2x]"')
        name = ' '.join(COUNT_IN_LABEL.sub(' ', name).split())
    song.sections.append(Section(line[:end + 1], line[end + 1:]))
    return name

def edit_distance(a, b):
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
    return row[-1]

def repeat_target(song, no, name):
    if REPEAT_ANY_CASE.match(name):
        if not name.startswith(REPEAT):
            song.warn(no, 'write "repeat" in lowercase: "[repeat Chorus]"')
        return name[len(REPEAT):].strip()
    first = name.split(' ', 1)[0].lower()
    if len(first) >= 5 and 0 < edit_distance(first, REPEAT.strip()) <= 2:
        song.warn(no, f'"{name.split(" ", 1)[0]}" looks like a misspelled "repeat"; write "[repeat Chorus]"')
    return None

def looks_aligned(rest):
    # chords spread out to sit above lyric syllables
    tokens = rest.split()
    return (bool(tokens) and all(CHORD.fullmatch(t) for t in tokens)
            and bool(re.match(r' {4}', rest) or re.search(r'\S {4,}\S', rest)))

def parse_body(song, lines, start):
    names = set()
    repeat_of = None
    aligned_at = None
    for no, line in enumerate(lines[start:], start + 1):
        if line.startswith('['):
            name = parse_label(song, no, line)
            check_line(song, no, line)
            aligned_at = no if looks_aligned(song.sections[-1].rest) else None
            repeat_of = repeat_target(song, no, name)
            if repeat_of is not None:
                if repeat_of not in names:
                    song.warn(no, f'[{name}]: no section [{repeat_of}] before this line')
            else:
                names.add(name)
            continue
        if not song.sections:
            if line.strip():
                raise ParseError(no, 'text before the first section label')
            continue
        marked = check_line(song, no, line)
        if aligned_at is not None and line.strip():
            if '|' not in line:
                song.warn(aligned_at, 'chords on the label line seem aligned above the first lyric line; put them on their own line (label chords are a pattern for the whole section)')
            aligned_at = None
        if repeat_of is not None and line.strip() and not marked:
            song.warn(no, f'line after [{REPEAT}{repeat_of}] without "+"; a repeat is played as written, so mark an extra line with "+" or write a new section')
        song.sections[-1].lines.append(line)
    if song.sections:
        last = song.sections[-1].lines
        while last and not last[-1].strip():
            last.pop()

def parse_header(song, lines):
    if not lines or lines[0] != '---':
        return 0
    try:
        end = lines.index('---', 1)
    except ValueError:
        raise ParseError(1, 'header has no closing "---"')
    import yaml
    try:
        data = yaml.safe_load('\n'.join(lines[1:end])) or {}
    except yaml.YAMLError as e:
        raise ParseError(1, 'header is not valid YAML: ' + ' '.join(str(e).split()))
    if not isinstance(data, dict):
        raise ParseError(1, 'header is not a YAML mapping')
    add_front_matter(song, data)
    return end + 1

def parse_song_from_tab():
    song = Song()
    lines = inputstream.lines
    try:
        parse_body(song, lines, parse_header(song, lines))
    except ParseError as e:
        song.error = e
    return song

def main():
    song = parse_song_from_tab()
    print(song_to_html(song))
    for warning in song.warnings:
        print(warning, file=sys.stderr)
    if song.error is not None:
        print(f'error: {song.error.line_no}: {song.error.msg}', file=sys.stderr)
        exit(24)

if __name__ == '__main__':
    main()
    exit(0)
