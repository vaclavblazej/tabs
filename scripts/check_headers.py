#!/usr/bin/env python3
"""Check .tab headers against docs/tab-header.schema.json.

Usage: check_headers.py [--summary] PATH...   (files or directories)

Prints warnings only, each with a suggested fix; always exits 0.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

SCHEMA_PATH = Path(__file__).resolve().parent.parent / 'docs' / 'tab-header.schema.json'


class Checker:
    def __init__(self, schema):
        self.schema = schema
        self.warnings = []

    def resolve(self, node):
        while '$ref' in node:
            node = self.schema['$defs'][node['$ref'].rsplit('/', 1)[-1]]
        return node

    def warn(self, path, problem, fix, kind):
        self.warnings.append((path or '(header)', problem, fix, kind))

    def check(self, value, node, path):
        node = self.resolve(node)
        fix = node.get('x-fix', 'see docs/tab_format.md')
        if 'oneOf' in node and all('const' in o for o in node['oneOf']):
            allowed = [o['const'] for o in node['oneOf']]
            if value not in allowed:
                self.warn(path, f'{value!r} is not one of {", ".join(allowed)}', fix, 'bad value')
            return
        expected = node.get('type')
        if expected and not self.has_type(value, expected):
            self.warn(path, f'should be {expected}, got {type(value).__name__} {value!r}', fix, 'bad type')
            return
        if node.get('format') == 'uri' and not re.match(r'https?://', value):
            self.warn(path, f'{value!r} is not a link',
                      'write the full link starting with https:// (or http://), or move the text to "note:"',
                      'bad url')
        if expected == 'integer' and 'minimum' in node and value < node['minimum']:
            self.warn(path, f'{value} is below {node["minimum"]}', fix, 'bad value')
        if expected == 'integer' and 'maximum' in node and value > node['maximum']:
            self.warn(path, f'{value} is above {node["maximum"]}', fix, 'bad value')
        if expected == 'string' and 'pattern' in node and not re.search(node['pattern'], value):
            self.warn(path, f'{value!r} is not in the expected form', fix, 'bad value')
        if expected == 'array':
            if len(value) < node.get('minItems', 0):
                self.warn(path, 'is empty', fix, 'empty list')
            for i, item in enumerate(value):
                self.check(item, node.get('items', {}), f'{path}[{i}]')
        if expected == 'object':
            self.check_object(value, node, path)

    def check_object(self, value, node, path):
        props = node.get('properties', {})
        prefix = f'{path}.' if path else ''
        label = f' ({value["url"]})' if isinstance(value.get('url'), str) else ''
        for key in node.get('required', []):
            if key not in value:
                fix = self.resolve(props.get(key, {})).get('x-fix', '')
                self.warn(f'{prefix}{key}', f'missing{label}', fix, f'missing {key}')
        one_of = required_one_of(node)
        if one_of and not any(k in value for k in one_of):
            self.warn(path, f'needs one of: {", ".join(one_of)}', node.get('x-fix', ''),
                      f'missing {"/".join(one_of)}')
        for key, item in value.items():
            if key in props:
                self.check(item, props[key], f'{prefix}{key}')
            elif node.get('additionalProperties') is False:
                allowed = ', '.join(props)
                self.warn(f'{prefix}{key}', 'unknown field',
                          f'rename it to one of: {allowed}, or move the text to notes', 'unknown field')

    @staticmethod
    def has_type(value, expected):
        return {
            'string': isinstance(value, str),
            'integer': isinstance(value, int) and not isinstance(value, bool),
            'array': isinstance(value, list),
            'object': isinstance(value, dict),
        }[expected]


def required_one_of(node):
    """Keys from an 'anyOf: [{required: [a]}, {required: [b]}]' rule: at least one must be present."""
    alts = node.get('anyOf', [])
    if alts and all(set(a) == {'required'} and len(a['required']) == 1 for a in alts):
        return [a['required'][0] for a in alts]
    return []


def split_name(stem):
    return stem.split(' - ', 1) if ' - ' in stem else (None, stem)


def check_file(path, schema):
    checker = Checker(schema)
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---\n') or '\n---\n' not in text[3:]:
        checker.warn('', 'no YAML header', 'run scripts/migrate_header.py on this file', 'no header')
        return checker.warnings
    try:
        data = yaml.safe_load(text[4:text.index('\n---\n', 3)])
    except yaml.YAMLError as e:
        mark = getattr(e, 'problem_mark', None)
        where = f' at header line {mark.line + 2}' if mark else ''
        checker.warn('', f'invalid YAML{where}: {getattr(e, "problem", e)}',
                     'fix the syntax; quote values that contain ": " or start with ! [ { * & #',
                     'invalid YAML')
        return checker.warnings
    if not isinstance(data, dict):
        checker.warn('', 'header is not a set of "key: value" fields',
                     'write the header as "key: value" lines', 'invalid YAML')
        return checker.warnings
    checker.check(data, schema, '')

    artist, title = split_name(path.stem)
    if 'title' in data and data['title'] != title:
        checker.warn('title', f'{data["title"]!r} does not match filename title {title!r}',
                     'make the title and the filename agree (rename the file or fix the title)', 'name mismatch')
    if 'artist' in data and data['artist'] != artist and not (artist is None and data['artist'] == 'traditional'):
        checker.warn('artist', f'{data["artist"]!r} does not match filename artist {artist!r}',
                     'make the artist and the filename agree (rename the file or fix the artist)', 'name mismatch')
    status = data.get('status')
    if isinstance(status, dict):
        if status.get('state') in ('incomplete', 'review') and not status.get('todo'):
            checker.warn('status.todo', f'{status["state"]} but nothing listed',
                         'list what is missing or must be checked under "todo:"', f'{status["state"]} without todo')
        if status.get('state') == 'complete' and status.get('todo'):
            checker.warn('status.state', 'complete but todo is not empty',
                         'set "state: review" or "state: incomplete", or remove the finished todo items',
                         'complete with todo')
    return checker.warnings


def iter_tabs(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(f for f in p.rglob('*.tab') if not f.is_symlink())
        elif not p.is_symlink():
            yield p


def main(argv):
    summary = '--summary' in argv
    paths = [a for a in argv if a != '--summary']
    if not paths:
        print(__doc__)
        return 0
    schema = json.loads(SCHEMA_PATH.read_text(encoding='utf-8'))
    counts = Counter()
    files = flagged = 0
    for path in iter_tabs(paths):
        files += 1
        warnings = check_file(path, schema)
        if warnings:
            flagged += 1
        for field, problem, fix, kind in warnings:
            counts[kind] += 1
            if not summary:
                print(f'warning: {path}: {field}: {problem}\n    fix: {fix}')
    print(f'\n{files} files checked, {flagged} with warnings, {sum(counts.values())} warnings')
    for kind, n in counts.most_common():
        print(f'  {n:5}  {kind}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
