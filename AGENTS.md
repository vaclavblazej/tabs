# AGENTS.md

A personal collection of guitar songs (chords + lyrics) and melodies stored as
plain-text `.tab` files, plus a few scripts that render them to a static
website (https://vaclavblazej.github.io/tabs/, deployed by CI) and to a
printable LaTeX songbook. The repo is mostly data, not code.

Some songs are symlinks to another file (e.g. a cover pointing to the
original); edit the target, not the link.

## Layout

| Path | Contents |
|---|---|
| `songs/czech/` | Complete Czech/Slovak songs |
| `songs/english/` | Complete English songs |
| `melodies/` | Melody/solo-only arrangements (no full song) |
| `docs/tab_format.md` | Full `.tab` format specification — read this before editing tabs |
| `README.md` | Contributor-facing intro, ASCII-tab symbols, guitar theory notes |
| `scripts/` | Site and LaTeX generators, header tools (see below) |
| `.github/workflows/pages.yml` | CI: checks headers, builds and deploys the site |

`docs/tab_format.md` and `README.md` still mention older directories
(`english/`, `czech-slovak/`, `other/`, `incomplete/`). They don't exist any
more; the table above is the current layout. If a new category directory is
added, also register it in `scripts/build_site.py` (`CATEGORIES`) and, if it should
appear in the songbook, in `scripts/latex.py`.

## `.tab` files

- Filename is `Artist - Song Title.tab` (or just `Song Title.tab` for folk
  songs). Filenames contain UTF-8 diacritics — keep them, and quote paths in
  shell commands. Never rename files as a side effect.
- Header: YAML front matter between `---` lines, defined by
  `docs/tab-header.schema.json` (reference: `docs/tab-header.md`).
  `title`/`artist` must equal the filename. **Omitted = unknown**: never fill a
  field with a guessed or default value; leave it out so the checker flags it.
  Files not yet migrated still have the legacy `key: value` header followed by
  two blank lines.
- Body: each section label is `[Name]` at column 0 and its content is indented
  with 4 spaces. An optional `[Fingerstyle]` block with ASCII tablature goes at
  the very end.
- Chords sit on their own line aligned above the syllable they change on, or on
  the section header line for simple sections (`[Verse] Am G C F  [2x]`).
- Use English chord names (`B` = B natural, `Bb` = B flat). Some older Czech
  files use `H`; convert when touching them.
- `?` = unknown chord, `X?` = uncertain chord, `[repeat Chorus]` = replay a
  section, `[3x]` = repeat count.
- Whitespace is meaningful: chord alignment depends on exact column positions,
  and 2–3 spaces in lyrics mark singing pauses. Never reflow, trim or
  re-indent song content, and don't convert spaces to tabs.

When adding a song, follow an existing file in the same directory as a model and
include a `source` entry pointing to where the tab came from.

## Scripts

**No generated files are committed.** The site, including
`docs/tab-header.md`, is built by CI on every push to `main`. Python deps:
`pip install -r scripts/requirements.txt`.

- `build_site.py [OUT]` — builds the site into `_site/` (gitignored): one page
  per song via `code/convert.py` (tab on stdin → HTML fragment on stdout, exit
  24 on a parse error), category/all-song lists, and `docs/` rendered from
  Markdown plus the schema reference. Runs from any directory.
- `./latex.sh` (run from `scripts/`) — runs `latex.py` (builds `latex/main.tex` from
  `latex/template.tex` using songs in `songs/czech` only, dropping each song's
  `[Fingerstyle]` part) and then `latexmk -pdf`. Requires a TeX distribution.
  If a song introduces a new non-ASCII character, it may need adding to the
  `literate` mapping in `latex/template.tex`.

- `check_headers.py PATH...` — validates headers against the schema; prints
  warnings with a fix for each, always exits 0 (`--summary` for counts only).
- `schema_docs.py [OUT]` — prints the header reference generated from the
  schema; edit the schema, never the generated text.
- `migrate_header.py PATH...` — converts legacy headers to YAML, writing only
  what the old header stated; skips symlinks and already-migrated files. Test it
  on a copy first.

There are no tests. `convert.py` is a minimal, strict parser: about
30 existing tabs fail it (e.g. a header line without `:` such as `drop D`) and
get rendered as a raw `<pre>` fallback page. It reads both YAML and legacy
headers (needs PyYAML). A parse failure is not
necessarily a bug in the tab, but don't introduce new ones. To check a file:
`python3 scripts/code/convert.py < "songs/english/Some - Song.tab" > /dev/null; echo $?`

## Conventions

- Commits are small and descriptive (`Add <song>`, `Fix <song>`).
