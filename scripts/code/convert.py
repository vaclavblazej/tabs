#!/usr/bin/env python3

# Convert a .tab (stdin) to an HTML fragment of its body; validate the YAML header.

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
REPEAT_ANY_CASE = re.compile(r'repeat\s', re.IGNORECASE)
COUNT_IN_LABEL = re.compile(r'(?<!\w)(\d+\s*[xX×]|[xX×]\s*\d+)(?!\w)')
COUNT_IN_PARENS = re.compile(r'\(\s*(\d+\s*[xX×]|[xX×]\s*\d+)\s*\)')
# a chord name: root, quality, optional bass ("C#m7", "Am(maj7)", "D6/9", "F#/C#")
CHORD_NAME = r"[A-G][#b]?(?:maj|min|dim|aug|sus|add|-dim|[mM]|[#b]?\d+)*(?:\((?:maj|add|sus|[#b]|\d)+\))?(?:/(?:[A-G][#b]?|\d+))?"
CHORD_ITEM = re.compile(rf"(?P<chord>{CHORD_NAME})(?![\w#])|[.,'*?+]|(?<!\S)(?:\|+|-+[.,']*)(?!\S)|\s+")
GROUPS = {'(': ')', '[': ']', '{': '}'}
TAB_LINE = re.compile(r'\|-|-\||^\s*\S?\s?\|\S')
FINGERSTYLE = '[Fingerstyle]'
GROUP = re.compile(r'\([^)]*\)|\[[^\]]*\]|\{[^}]*\}')
# a word that starts like a chord, e.g. "Fm#", "Cad2", "g"; not "verse:", "day" or picking "g14,12"
NEAR_CHORD = re.compile(r"(?!.*[a-z]{3})(?![a-z]{2,}$)(?![a-g]\d)[A-Ga-g][\w#/'.,+-]*")

def chord_spans(text):
    """Spans of the chord names if text is only chords and fillers, else None.

    Fillers: duration suffixes (. , '), ?, *, +, standalone | and -, and
    notes in (), [] or {} such as (quietly) or [2x]; a group holding only
    chords, like (Am B7), is scanned as chords.
    """
    spans, pos = [], 0
    while pos < len(text):
        end = text.find(GROUPS[text[pos]], pos) if text[pos] in GROUPS else -1
        if end > pos:
            inner = chord_spans(text[pos + 1:end])
            spans += [(pos + 1 + a, pos + 1 + b) for a, b in inner or []]
            pos = end + 1
            continue
        m = CHORD_ITEM.match(text, pos)
        if not m:
            return None
        if m.group('chord'):
            spans.append(m.span('chord'))
        pos = m.end()
    return spans

def mark_chords(text):
    """Escaped text with each chord name of a chord line in <span class="chord">."""
    spans = chord_spans(text)
    if not spans:
        return escape(text)
    out, pos = [], 0
    for a, b in spans:
        out += [escape(text[pos:a]), '<span class="chord">', escape(text[a:b]), '</span>']
        pos = b
    out.append(escape(text[pos:]))
    return ''.join(out)

def unknown_chord(text):
    """The odd token of a line that is chords except for chord-like typos, else None."""
    if chord_spans(text) is not None:
        return None
    chords, unknown = 0, []
    for token in GROUP.sub(' ', text).split():
        spans = chord_spans(token)
        if spans is None:
            if not NEAR_CHORD.fullmatch(token):
                return None
            unknown.append(token)
        elif spans:
            chords += 1
    if unknown and (chords or re.search(r'[#\d/]', unknown[0])):
        return unknown[0]
    return None

def above_tab(lines, i):
    # chord names above ASCII tab name the fixed frets below; they are not transposed
    following = next((line for line in lines[i + 1:] if line.strip()), '')
    return bool(TAB_LINE.search(following))

class Section:
    def __init__(self, line_no, label, rest):
        self.line_no = line_no
        self.label = label
        self.rest = rest
        self.lines = []

class Song:
    def __init__(self):
        self.sections = []
        self.error: ParseError | None = None
        self.warnings = []

    def warn(self, line_no, msg):
        self.warnings.append(f'warning: {line_no}: {msg}')

def print_parse_error(song):
    html_string = []
    html_string.append(f'<p>Could not parse line {song.error.line_no}: {escape(song.error.msg)}; showing the raw tab.</p>')
    html_string.append('<pre>')
    html_string.append(escape(inputstream.get_all_input()))
    html_string.append('</pre>')
    return '\n'.join(html_string)

def body_lines(song):
    """(section, line number, text, transposable) of each label line rest and body line."""
    fingerstyle = False
    for section in song.sections:
        fingerstyle = fingerstyle or section.label == FINGERSTYLE
        yield section, section.line_no, section.rest, not fingerstyle
        for i, line in enumerate(section.lines):
            plain = fingerstyle or TAB_LINE.search(line) or above_tab(section.lines, i)
            yield section, section.line_no + 1 + i, line, not plain

def song_to_html(song):
    if song.error:
        return print_parse_error(song)
    html_string = []
    html_string.append('<pre>')
    for section, no, text, transposable in body_lines(song):
        line = mark_chords(text) if transposable else escape(text)
        if no == section.line_no:
            line = f'<b>{escape(section.label)}</b>{line}'
        html_string.append(line)
    html_string.append('</pre>')
    return '\n'.join(html_string)

def check_chords(song):
    for _, no, text, transposable in body_lines(song):
        token = transposable and unknown_chord(text)
        if token:
            song.warn(no, f'chord line not transposed: unknown token "{token}"')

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
    song.sections.append(Section(no, line[:end + 1], line[end + 1:]))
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
    return (bool(chord_spans(rest))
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

def parse_header(lines):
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
    return end + 1

def parse_song_from_tab():
    song = Song()
    lines = inputstream.lines
    try:
        parse_body(song, lines, parse_header(lines))
        check_chords(song)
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
        sys.exit()

if __name__ == '__main__':
    main()
    sys.exit()
