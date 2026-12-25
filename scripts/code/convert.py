#!/usr/bin/env python3

# Convert a .tab (stdin) to an HTML fragment of its body; validate the YAML header.

import re
import sys
from html import escape
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import i18n  # noqa: E402


class ParseError(Exception):
    def __init__(self, line_no, msg):
        super().__init__(line_no, msg)
        self.line_no, self.msg = line_no, msg

REPEAT = 'repeat '
REPEAT_ANY_CASE = re.compile(r'repeat\s', re.IGNORECASE)
COUNT_IN_LABEL = re.compile(r'(?<!\w)(\d+\s*[xX×]|[xX×]\s*\d+)(?!\w)')
COUNT_IN_PARENS = re.compile(r'\(\s*(\d+\s*[xX×]|[xX×]\s*\d+)\s*\)')
# a chord name: root, quality, optional bass ("C#m7", "Am(maj7)", "D6/9", "F#/C#")
CHORD_NAME = r"[A-G][#b]?(?:maj|min|dim|aug|sus|add|-dim|[mM]|[#b]?\d+)*(?:\((?:maj|add|sus|[#b]|\d)+\))?(?:/(?:[A-G][#b]?|\d+))?"
CHORD_ITEM = re.compile(rf"(?P<chord>{CHORD_NAME})(?![\w#])|[.;'\"*?+]|(?<!\S)\|+(?!\S)|(?<![^\s.;'\"])-+[.;'\"]*(?!\S)|\s+")
SKIPPED_CHORD = re.compile(rf"\[({CHORD_NAME}) skipped\]")
GROUPS = {'(': ')', '[': ']', '{': '}'}
TAB_LINE = re.compile(r'\|-|-\||^\s*\S?\s?\|\S')
FINGERSTYLE = '[Fingerstyle]'
GROUP = re.compile(r'\([^)]*\)|\[[^\]]*\]|\{[^}]*\}')
# a word that starts like a chord, e.g. "Fm#", "Cad2", "g"; not "verse:", "day" or picking "g14,12"
NEAR_CHORD = re.compile(r"(?!.*[a-z]{3})(?![a-z]{2,}$)(?![a-g]\d)[A-Ga-g][\w#/'.;\"+-]*")

def chord_spans(text):
    """Spans of the chord names if text is only chords and fillers, else None.

    Fillers: duration suffixes (. ; ' "), ?, *, +, standalone | and -, and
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

SUFFIX = re.compile(r"[.;'\"]+")
HALF_BEATS = {'.': 4, ';': 6, "'": 2, '"': 1}
REST = re.compile(r"(?<![^\s.;'\"])-+(?=[.;'\"]*(?!\S))")

class Item:
    """A chord or rest of a chord line with its duration suffix, if any."""
    def __init__(self, text, a, b, kind):
        self.a, self.b, self.kind = a, b, kind
        m = SUFFIX.match(text, b)
        self.suffix = m.group() if m else ''
        self.end = m.end() if m else b
        # the marks add up, in half beats; 1 beam from 2 beats, 2 from 1 beat, 3 below
        self.units = sum(HALF_BEATS[c] for c in self.suffix)
        self.beams = 0 if not self.units else 1 if self.units >= 4 else 2 if self.units >= 2 else 3

def beam_groups(text, items, size=4):
    """Split the beamed items into groups like beamed notes: neighbours with only
    spaces between them, up to size half beats (one bar) in total."""
    groups, group, total = [], [], 0
    for item in items:
        joins = (group and item.units and total + item.units <= size
                 and not text[group[-1].end:item.a].strip())
        if not joins:
            if group:
                groups.append(group)
            group, total = [], 0
        if item.units:
            group.append(item)
            total += item.units
            if total == size:
                groups.append(group)
                group, total = [], 0
    if group:
        groups.append(group)
    return groups

def mark_chords(text, beam_size=8):
    """Escaped text of a chord line: chord names in <span class="chord">, rests
    ("-") in <span class="rest">, duration suffixes in <span class="dur">, and
    beams (data-beams) on the chords and rests with a duration and on the
    <span class="gap"> after each, which holds its suffix and joins it to the
    next one in the beam group."""
    spans = chord_spans(text)
    if spans is None:
        return escape(text)
    items = [Item(text, a, b, 'chord') for a, b in spans]
    items += [Item(text, *m.span(1), 'skipped-chord') for m in SKIPPED_CHORD.finditer(text)]
    items += [Item(text, m.start(), m.end(), 'rest') for m in REST.finditer(text)]
    items.sort(key=lambda item: item.a)
    following, first, last = {}, set(), {}
    for group in beam_groups(text, items, beam_size):
        for item, nxt in zip(group, group[1:]):
            following[id(item)] = nxt
        first.add(id(group[0]))
        # a lone 3 or 1½ beats gets a beam and a dot, like a dotted note
        last[id(group[-1])] = ' be dot' if len(group) == 1 and group[0].units in (3, 6) else ' be'
    out, pos = [], 0
    for item in items:
        beams = f' data-beams="{item.beams}"' if item.units else ''
        start = ' bs' if id(item) in first else ''
        dur = f'<span class="dur">{escape(item.suffix)}</span>' if item.suffix else ''
        out += [escape(text[pos:item.a]),
                f'<span class="{item.kind}{start}"{beams}>', escape(text[item.a:item.b]), '</span>']
        nxt = following.get(id(item))
        if nxt:
            out += [f'<span class="gap" data-beams="{min(item.beams, nxt.beams)}">', dur,
                    escape(text[item.end:nxt.a]), '</span>']
            pos = nxt.a
        elif item.units:
            out += [f'<span class="gap{last[id(item)]}"{beams}>', dur, '</span>']
            pos = item.end
        else:
            out.append(dur)
            pos = item.end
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
        self.beam_size = 8
        self.warnings = []

    def warn(self, line_no, msg):
        self.warnings.append(f'warning: {line_no}: {msg}')

def print_parse_error(song, lines):
    html_string = []
    html_string.append(i18n.tag('p', 'song.parseError', line=song.error.line_no, msg=song.error.msg))
    html_string.append('<pre>')
    html_string.append(escape('\n'.join(lines)))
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

STAFF_PART = re.compile(r'(-+)|(\|)')

def staff_line(text, edge):
    """ASCII tab line with its dashes drawn as a staff line and its bars as bar lines."""
    def part(m):
        if m.group(1):
            return f'<span class="st">{m.group(1)}</span>'
        a, b = m.start(), m.end()
        joins = (' l' if text[a - 1:a] == '-' else '') + (' r' if text[b:b + 1] == '-' else '')
        return f'<span class="bl{edge}{joins}">|</span>'
    out, pos = [], 0
    for m in STAFF_PART.finditer(text):
        out += [escape(text[pos:m.start()]), part(m)]
        pos = m.end()
    out.append(escape(text[pos:]))
    return ''.join(out)

def song_to_html(song, lines):
    if song.error:
        return print_parse_error(song, lines)
    parts = ['<pre>']
    for section, rows in groupby(body_lines(song), key=lambda row: row[0]):
        parts.append(f'<span class="tab-section" data-line="{section.line_no}">')
        rows = list(rows)
        staff = [no != section.line_no and bool(TAB_LINE.search(text)) for _, no, text, _ in rows]
        for i, (_, no, text, transposable) in enumerate(rows):
            if staff[i]:
                top = i == 0 or not staff[i - 1]
                bottom = i == len(rows) - 1 or not staff[i + 1]
                edge = ' top bottom' if top and bottom else ' top' if top else ' bottom' if bottom else ''
                line = staff_line(text, edge)
            elif transposable and no != section.line_no and text.strip() and chord_spans(text) is not None:
                below = rows[i + 1][2] if i + 1 < len(rows) else ''
                lyric = below.strip() and not staff[i + 1] and chord_spans(below) is None
                line = f'<span class="above{" lyric" if lyric else ""}">{mark_chords(text, song.beam_size)}</span>'
            else:
                line = mark_chords(text, song.beam_size) if transposable else escape(text)
            if no == section.line_no:
                line = f'<b>{escape(section.label)}</b>{line}'
            if transposable and no != section.line_no and is_chord_line(text):
                # with its line break, so the whole line can be hidden
                parts.append(f'<span class="chord-line">{line}\n</span>')
            else:
                parts.append(line + '\n')
        parts.append('</span>')
    parts.append('</pre>')
    return ''.join(parts)

def check_chords(song):
    for _, no, text, transposable in body_lines(song):
        token = transposable and unknown_chord(text)
        if token:
            song.warn(no, f'chord line not transposed: unknown token "{token}"')

def is_chord_line(text):
    # a lone "-" means no chords play over the lyric line below
    spans = chord_spans(text)
    if spans is None:
        return bool(unknown_chord(text))
    return bool(spans) or bool(re.search(r'(?<!\S)(?:-+|\?)(?!\S)', GROUP.sub(' ', text)))

def check_lyrics(song):
    for section in song.sections:
        if section.label == FINGERSTYLE:
            return
        if is_chord_line(section.rest):
            continue
        missing, prev = [], None
        for i, line in enumerate(section.lines):
            if not line.strip():
                kind = None
            elif TAB_LINE.search(line) or above_tab(section.lines, i):
                kind = 'tab'
            elif is_chord_line(line):
                kind = 'chord'
            elif chord_spans(line) is not None:
                kind = 'note'
            else:
                kind = 'lyric' if prev in ('chord', 'tab') else 'missing'
                if kind == 'missing':
                    missing.append(section.line_no + 1 + i)
            prev = kind
        if missing:
            song.warn(missing[0], f'{section.label}: {len(missing)} lyric line(s) without a chord line above; add the chords, or "-" where no chords play')

def content(lines):
    lines = [line for line in lines if not line.startswith('+')]
    while lines and not lines[-1].strip():
        lines.pop()
    return lines

def check_repeats(song):
    sections = {}
    for section in song.sections:
        name = section.label[1:-1].strip()
        if not name.startswith(REPEAT):
            sections[name] = section
            continue
        target = name[len(REPEAT):].strip()
        if target not in sections:
            song.warn(section.line_no, f'[{name}]: no section [{target}] before this line')
        elif any(TAB_LINE.search(line) for line in sections[target].lines):
            if content(section.lines):
                song.warn(section.line_no, f'[{name}]: [{target}] has ASCII tab, which is not copied; leave only the label (and "+" lines)')
        elif content(section.lines) != content(sections[target].lines):
            song.warn(section.line_no, f'[{name}]: the text differs from [{target}]; repeat it word for word with its chords (extra lines marked "+"), or name the section differently')

def check_line(song, no, line):
    if COUNT_IN_PARENS.search(line):
        song.warn(no, 'write the repeat count as [Nx], not (Nx)')
    if re.match(r' +\+', line):
        song.warn(no, 'write "+" at column 0 in place of the indent: "+   text"')
    elif line.startswith('+') and not line.startswith('+   '):
        song.warn(no, 'put 3 spaces after "+" so the text stays at column 4: "+   text"')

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

def looks_aligned(rest):
    # chords spread out to sit above lyric syllables
    return (bool(chord_spans(rest))
            and bool(re.match(r' {4}', rest) or re.search(r'\S {4,}\S', rest)))

def parse_body(song, lines, start):
    aligned_at = None
    for no, line in enumerate(lines[start:], start + 1):
        if line.startswith('['):
            name = parse_label(song, no, line)
            check_line(song, no, line)
            aligned_at = no if looks_aligned(song.sections[-1].rest) else None
            if REPEAT_ANY_CASE.match(name) and not name.startswith(REPEAT):
                song.warn(no, 'write "repeat" in lowercase: "[repeat Chorus]"')
            continue
        if not song.sections:
            if line.strip():
                raise ParseError(no, 'text before the first section label')
            continue
        check_line(song, no, line)
        if aligned_at is not None and line.strip():
            if '|' not in line:
                song.warn(aligned_at, 'chords on the label line seem aligned above the first lyric line; put them on their own line (label chords are a pattern for the whole section)')
            aligned_at = None
        song.sections[-1].lines.append(line)
    if song.sections:
        last = song.sections[-1].lines
        while last and not last[-1].strip():
            last.pop()

def parse_header(lines):
    if not lines or lines[0] != '---':
        return 0, {}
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
    return end + 1, data

def parse_song_from_tab(lines):
    song = Song()
    try:
        start, header = parse_header(lines)
        # a beam group holds one bar
        m = re.match(r'(\d+)/', str(header.get('time', '')))
        if m:
            song.beam_size = 2 * int(m.group(1))
        parse_body(song, lines, start)
        check_chords(song)
        check_lyrics(song)
        check_repeats(song)
    except ParseError as e:
        song.error = e
    return song

def convert(source):
    """(HTML fragment, warning and error lines) of the text of a .tab file"""
    lines = [line.rstrip('\r') for line in source.split('\n')]
    if lines[-1] == '':
        lines.pop()
    song = parse_song_from_tab(lines)
    messages = list(song.warnings)
    if song.error is not None:
        messages.append(f'error: {song.error.line_no}: {song.error.msg}')
    return song_to_html(song, lines) + '\n', messages

def main():
    html, messages = convert(sys.stdin.read())
    print(html, end='')
    for message in messages:
        print(message, file=sys.stderr)

if __name__ == '__main__':
    main()
    sys.exit()
