"""Site texts in English and Czech, from strings.json.

Pages are built in English; each translatable element carries its key, so
i18n.js can switch the language in the browser:

    data-i18n="key"          text content
    data-i18n-html="key"     inner HTML (the string holds markup)
    data-i18n-ATTR="key"     attribute ATTR (title, aria-label, placeholder, content)
    data-i18n-args='{...}'   values for {name} placeholders; n also picks the plural form

A string is text, or an object of plural forms: one/other in English,
one/few/many/other in Czech (as Intl.PluralRules names them).
"""

import json
import re
from html import escape
from pathlib import Path

PATH = Path(__file__).resolve().parent / 'strings.json'
LANGS = {'en': 'en-US', 'cs': 'cs-CZ'}
PLURALS = {'en': {'one', 'other'}, 'cs': {'one', 'few', 'many', 'other'}}
PLACEHOLDER = re.compile(r'\{(\w+)\}')


def load():
    strings = json.loads(PATH.read_text(encoding='utf-8'))
    for key, entry in strings.items():
        if set(entry) != set(LANGS):
            raise ValueError(f'{PATH.name}: {key}: needs exactly the languages {", ".join(LANGS)}')
        names = []
        for lang, value in entry.items():
            forms = value if isinstance(value, dict) else {'': value}
            if isinstance(value, dict) and set(value) != PLURALS[lang]:
                raise ValueError(f'{PATH.name}: {key}.{lang}: plural forms must be {", ".join(sorted(PLURALS[lang]))}')
            names += [set(PLACEHOLDER.findall(form)) for form in forms.values()]
        if any(n != names[0] for n in names):
            raise ValueError(f'{PATH.name}: {key}: every language and form needs the same placeholders')
    return strings


STRINGS = load()


def text(key, **args):
    """The English string, filled in."""
    value = STRINGS[key]['en']
    if isinstance(value, dict):
        value = value['one' if args.get('n') == 1 else 'other']
    return PLACEHOLDER.sub(lambda m: str(args[m.group(1)]), value)


def html(key, **args):
    """The English string as HTML: the markup it holds, with escaped values."""
    return text(key, **{k: escape(str(v)) for k, v in args.items()})


def attrs(key=None, *, args=None, markup=False, **attributes):
    """data-i18n attributes: key for the content, attributes as name=key (aria_label for aria-label);
    each translated attribute is also written in English."""
    out = []
    for name, k in attributes.items():
        name = name.replace('_', '-')
        out.append(f' {name}="{escape(text(k, **(args or {})))}" data-i18n-{name}="{k}"')
    if key:
        out.append(f' data-i18n{"-html" if markup else ""}="{key}"')
    if args:
        out.append(f" data-i18n-args='{escape(json.dumps(args, ensure_ascii=False))}'")
    return ''.join(out)


def tag(name, key, extra='', **args):
    """<name extra data-i18n=key>English</name>"""
    return f'<{name}{extra}{attrs(key, args=args or None)}>{escape(text(key, **args))}</{name}>'


def markup(name, key, extra='', **args):
    """Like tag, for a string that holds markup."""
    return f'<{name}{extra}{attrs(key, args=args or None, markup=True)}>{html(key, **args)}</{name}>'


def has(key):
    return key in STRINGS


def script(template):
    """i18n.js with the strings in place of its placeholder."""
    data = json.dumps(STRINGS, ensure_ascii=False, separators=(',', ':'))
    out = template.replace('{} /* STRINGS */', data, 1)
    if out == template:
        raise ValueError('i18n.js: no "{} /* STRINGS */" placeholder')
    return out
