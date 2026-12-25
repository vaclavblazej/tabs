# AGENTS.md

A personal collection of guitar songs (chords + lyrics) and melodies stored as
plain-text `.tab` files, plus a few scripts that render them to a static
website (https://vaclavblazej.github.io/tabs/, deployed by CI). The repo is
mostly data, not code.

Some songs are symlinks to another file (e.g. a cover pointing to the
original); edit the target, not the link.

**`STATUS.md`** holds the current state and the plan for what to do next. Read
it first; update it when the state or plan changes. Keep it very short.

Both files describe only what is true now — no history, no "used to be",
nothing that is no longer the case. Remove statements that stop being true.

## Layout

| Path | Contents |
|---|---|
| `songs/czech/` | Complete Czech/Slovak songs |
| `songs/english/` | Complete English songs |
| `extras/czech/` | Czech/Slovak songs the owner likes that few others would look for |
| `extras/english/` | English songs the owner likes that few others would look for |
| `extras/melodies/` | Melody/solo-only arrangements (no full song), for practicing; any song fits |
| `docs/tab_format.md` | Full `.tab` format specification — read this before editing tabs |
| `README.md` | Contributor-facing intro, ASCII-tab symbols, guitar theory notes |
| `scripts/` | Site generator, header tools (see below) |
| `.claude/skills/review-song/` | Skill for reviewing a song with the owner: researches suggestions for its todos, applies the confirmed ones |
| `.github/workflows/pages.yml` | CI: checks headers and links, builds and deploys the site, fails on new warnings |

`songs/` holds only songs well known in Czechia (Czech/Slovak songs, and
English songs popular among Czechs); songs the owner likes but the general public
wouldn't look for go to `extras/`.

An extras song in another language gets an `extras/<language>/` directory.
If a new category directory is added, also register it in `scripts/build_site.py` (`CATEGORIES`);
a new language directory also goes in `LANGUAGES` there.

## `.tab` files

- Filename is `Artist - Song Title.tab` (or just `Song Title.tab` for folk
  songs, which have `artist: traditional`). Filenames contain UTF-8
  diacritics — keep them, and quote paths in shell commands. Never rename
  files as a side effect.
- Header: YAML front matter between `---` lines, defined by
  `docs/tab-header.schema.json` (field reference: `scripts/schema_docs.py`).
  `title`/`artist` must equal the filename. Required: `title`, `artist`,
  `capo`, `pitch`, `tuning`, `time` (time signature, `4/4`), `tempo`
  (beats per minute), `status`, `source`. Optional `key`: the key the
  chords are written in (`G`, `Em`). Never guess a value; if a
  field is unknown, leave it out so the checker flags it. Only exceptions:
  the defaults `capo: 0`, `pitch: 0`, `tuning: standard`, and a `key`
  guessed from the chords, are allowed while `status.state` is `review` or
  `incomplete` and a `todo` item says to check that field.
- `status.state`: `review` = filled with defaults or not yet checked by a
  human; `incomplete` = parts missing; both need a non-empty `todo`.
  `complete` = checked, with no `todo`.
- Each `source` entry needs a `url` or a `note` (e.g.
  `note: by ear from the studio recording`); its other fields are optional.
- Body: each section label is `[Name]` at column 0 (any line starting with `[`
  starts a section) and its chord/lyric lines are indented with 4 spaces; ASCII
  tab lines start at column 0. An optional `[Fingerstyle]` block with ASCII
  tablature goes at the very end.
- Chords sit on their own line aligned above the syllable they change on, or on
  the label line as a pattern for the whole section (`[Verse] Am G C F  [2x]`),
  never as an aligned chord line there. Every lyric line has chords: a chord
  line directly above it (a lone `-` where no chords play) or label-line
  chords.
- `[repeat Chorus]` = the section is played again exactly as the earlier
  `[Chorus]`; its text and chords are still written out in full below the label
  (word for word, checked by the build), so the player never jumps back.
  Exception: a section with ASCII tab is not copied; its `[repeat X]` is only
  the label.
- Use English chord names (`B` = B natural, `Bb` = B flat); convert `H` to
  `B` and `mi` to `m` (`Hmi` → `Bm`) when adding or touching a file, padding
  with spaces so later chords keep their columns. A plain `B` in a Czech file
  may mean B flat: convert it to `Bb` only when the key shows it; otherwise
  keep it and add a todo to check it.
- `?` = unknown chord, `X?` = uncertain chord, `[3x]` = repeat count (only this
  spelling, after the label or after a chord sequence:
  `[repeat Chorus]  [2x]`).
- `+` at column 0 (`+   extra line`) marks an extra line or extra chords
  compared to the other occurrences of a section, and is the only way to add
  lines to a `[repeat X]`. Details: `docs/tab_format.md`.
- Whitespace is meaningful: chord alignment depends on exact column positions,
  and 2–3 spaces in lyrics mark singing pauses. Never reflow, trim or
  re-indent song content, and don't convert spaces to tabs.

When adding a song, follow an existing file in the same directory as a model and
include a `source` entry pointing to where the tab came from.

## Scripts

**No generated files are committed.** The site, including the header
reference, is built by CI on every push to `main`. Python deps:
`pip install -r scripts/requirements.txt`.

- `build_site.py [OUT]` — builds the site into `_site/` (gitignored): one page
  per song via `code/convert.py` (tab on stdin → HTML fragment on stdout,
  `warning: LINE: msg` lines on stderr, exit 24 on a parse error) with the
  header block from `song_header.py` (playing fields with the transpose controls
  and the tempo button among them; How to play: chords,
  beats, notes; Resources: state, todos, authors, source, media) and "Edit on GitHub"/"Raw .tab" links
  (to the symlink target for covers),
  the home page with every song, each tagged with the folders of its path
  (`data-tags="extras czech"`) for the search facets and extras in a second
  list below a line, pages that redirect old list links (one per category,
  `extras/index.html`, `all.html`) to the home page with the facets of
  their folders (`?extras=1&lang=czech`; melodies only get `?extras=1`), a `404.html` with the home page's song list
  (its links resolve against `<base href>` = `SITE_URL`, so in a local
  preview it loads the live site), `review.html` (every non-symlink song with state,
  todos, build warnings, `check_headers.py` warnings and unchecked
  capo/pitch/tuning; linked from the home page), `tempo.html` (tap tempo
  and a metronome; in the top bar's nav), and `docs/` rendered from
  Markdown plus the schema reference. Marks each tab `<pre>` with its longest
  line (`--cols`) so CSS shrinks the font to fit narrow screens (tabs never
  wrap). Runs from any directory.
- `style.css`, `favicon.svg` — copied to the site root; every page links them.
  Every page starts with the same sticky top bar (`<header class="bar">`),
  whose content (`.bar-in`) is at most `60rem` wide, however wide the page
  is (on song pages everything but the tab lines up with it; only the tab
  uses the whole width): `♪ Tabs`, on the right the links Chords, Tempo and Docs (`.pages`) and
  a `.tools` box that the scripts fill with their buttons. When the bar is
  too narrow for the links beside the song name on one line, `theme.js`
  moves them into the first section of the Settings menu. On song pages the `♪` leads back to the
  song list, the song name and the artist (which moves below it or is cut
  off first on narrow screens; it links to the list searched for the
  artist, `?q=`) stand in place of `Tabs`.
  `style.css` ends with the print rules.
- `strings.json`, `i18n.py`, `i18n.js` — the site in English (US) or
  Czech. `strings.json` holds every UI text under a key, in both languages
  (plural forms as `Intl.PluralRules` names them; `i18n.py` checks it on
  every build). Pages are built in English and each text carries its key
  (`data-i18n`, `data-i18n-html`, `data-i18n-title`, … with
  `data-i18n-args`; use `i18n.tag()`, `i18n.markup()`, `i18n.attrs()`).
  `build_site.py` writes `i18n.js` with the strings filled in; it is loaded
  first, without `defer`, and translates the page while it is parsed. Its
  Language section of the Settings menu (Auto/English/Čeština; Auto is
  Czech for Czech or Slovak browsers) switches every text at once and fires
  `langchange`; scripts make their texts with `i18n.t()` or `i18n.bind()`.
  Song content, todos, notes, build warnings and the docs text stay as
  written (the docs pages say so in Czech); tabs of Czech/English songs
  get `lang="cs"`/`lang="en"`. A new UI text goes into `strings.json` in
  both languages.
- `theme.js` — the Settings menu on every page: the gear in the top bar
  opens it over the shaded page, like the pages of `overlay.js` but only as
  tall as its content, so changes show in the song below. The gear, the
  shade, Escape, Back and the song name close it. `setOver()` keeps what is
  open (`"settings"` or a page address) in one history entry
  (`history.state.overlay`) and fires `overlaychange`; `coverPage()` makes the
  page below inert.
  `settingItem()`, `settingChoices()`, `settingGroup()` add sections to
  it, each titled left of its options; `settingIcon()` draws the icon that
  each option has. Has the theme section (Auto/Light/Dark); loaded
  without `defer` so the saved choice (`data-theme` on `<html>`) applies
  before the first paint.
- `notation.js` — Show and Chord names sections of the Settings menu, loaded without
  `defer` like `theme.js`. Chord names Auto/English/German: German shows
  `B` as `H` and `Bb` as `B` (minor stays `m`); Auto picks German when the
  site is in Czech or the browser's first language is German. `transpose.js`
  renders it; the files stay in English. Show is Text (hides all
  chords; ASCII tab stays), Chords (no beams above them) or Beat bars
  (everything, the default): `data-display` on `<html>`.
- `offline.js`, `sw.js`, `manifest.webmanifest` — offline use: a "Download
  all" button in the Settings menu saves every file listed in
  `offline.json`
  (written by `build_site.py`, with their size and a version hash of the whole site) into
  the browser cache, straight from the network (the `X-Tabs-Save` header
  makes `sw.js` let those requests through). The service worker serves
  pages from the network and falls back to that cache (and to `404.html`
  for unsaved pages; a saved copy also answers after 4 s for a page or 1 s
  for other files on a slow connection), refreshing saved
  entries as they are visited. The button offers an update when the site's
  version changed; Delete drops the saved copy; beside them a line tells the space the saved copy takes or
  the download size, with a progress bar while saving (files and MB); a dot on the gear shows that, a running save or a
  failure.
- `overlay.js` — on song pages: opens the links Chords, Tempo and Docs over the song in an
  `<iframe name="overlay">` below the bar, with the song shaded behind it.
  The song name, the shade, Escape and Back close it, and opening
  the settings replaces it; a link in it to any other page replaces the
  song. In the frame `theme.js` sets `class="embedded"` on `<html>`, which
  hides the page's own bar, and the page follows the settings changed in
  the song's bar (`storage` events). Also points the `♪` at the list as it
  was left.
- `keys.js` — keyboard shortcuts on every page: a key clicks the button (or
  focuses the input) whose `aria-keyshortcuts` lists it. Keys: `+`/`=`, `-`,
  `0` transpose; `[`, `]` text size; `m` song tempo; `/` search.
- `transpose.js` — transpose controls on song pages, after the key in
  the header block (`.transpose` in `.play`): −1/+1 and a key menu
  (−5 to +6 from left to right, in one row or two on narrow screens; the
  button that opens it shows the key, and the one joined to its left shows
  the shift and resets it to 0; both keep their width in every key; named from the header's `key`, which
  `build_site.py` puts in `data-key` on `<main>`, or else from the first
  chord), each key's button colored green to red by how hard the
  song is in it (chord levels from `chord_difficulty.json`, which
  `build_site.py` writes into the script: 0.6 × average level, each chord
  weighted by the fourth root of its uses, + 0.4 × the hardest chord; a
  chord missing from the table counts as its plain triad). Rewrites the
  `<span class="chord">` that `convert.py` puts around the chords of chord
  lines and label patterns (not above ASCII tab or in `[Fingerstyle]`).
- ASCII tab lines are drawn like a typeset staff: `convert.py` wraps their
  dashes (`.st`) and bars (`.bl`, with `top`/`bottom` on the outer strings)
  in spans, and `style.css` hides those characters and draws lines instead;
  the text stays the same for copying.
- Chord lines: `convert.py` wraps each with its line break in `.chord-line`
  (hidden when only the text is shown) and in `<span class="above">` (CSS
  puts the space above it; with `lyric`, when a lyric line follows, it also
  moves down toward it), rests (`-`) in
  `.rest` and duration suffixes in `.dur` (shown small and gray). Chords and
  rests with a suffix get beams above (`data-beams`, like note beams) that
  also cover the suffix: it sits in a `.gap` span, which also joins
  neighbours within one bar (the first number of `time`; 4 if unset).
  A plain chord lasts a whole bar; `.` = 2 beats, `;` = 3, `'` = 1,
  `"` = ½, and the marks of one chord add up (`E'"` = 1½).
- `beats.js` — hint bubble on song pages for chords and rests (hover with a
  mouse, tap on touch): the chord, what its duration mark means and its
  diagram (`chordHint()` in `chords.js`).
- `bars.js` — under How to play on songs with a `time`: each section as bars
  with counted beats, every chord as wide as it lasts. Equal sections share
  one table, `[repeat X]` is left out and repeated rows get a count (`3×`).
- `suggest.js` — "Suggest a change" on every page: selecting text shows a
  button that opens a dialog with the selection (read-only, numbered), an
  edit box below it in the same columns, and the changes as a diff; it
  then opens a prefilled GitHub issue or email (to the owner) with that
  unified diff (the selected text when nothing changed). In a tab it uses
  the whole selected lines of the `.tab` file, with line numbers
  (`data-line` on each `.tab-section` from `convert.py`, the file path in
  `data-source` on `<main>`), as written before `transpose.js` changes the
  chords, so it must load before that script. Song pages also have the button among the
  source links, for a suggestion without a selection.
- `textsize.js` — Text size section (A−/A+ and an Auto switch) of the Settings menu on
  song pages; scales only the tab's font size, kept in the browser. With Auto
  (the default) the chosen size is the smallest one and `fit.js` may enlarge
  it; off (`data-autosize="off"` on `<html>`) it is used exactly.
- `fit.js` — Columns section (Auto, 1–4) of the Settings menu on song pages,
  and the layout of the tab. Auto picks the fewest columns with which the tab
  overflows the window (below the song's header, unscrolled) the least; a
  chosen number is reduced when the columns would be empty or not fit side by
  side. If the tab then fits, the font grows by up to 4 px (`GROW`) while it
  still fits, unless Auto in the Text size section is off. The columns are
  centered (`.fitted` in `style.css`). Runs again when the window, the text
  size, the key or the shown parts change. In print and without scripts,
  `style.css` alone sets the layout.
- `metronome.js` — metronome clicks timed by the Web Audio clock
  (`window.Metronome`: bpm, time signature, subdivision; accents bar 1 and,
  in `6/8`-like times, each group). On song pages with an integer `tempo`
  (`data-tempo`, `data-time` on `<main>`) it turns the tempo
  in the header block into a button that plays two bars of that tempo, flashing on each beat, then stops.
- `tempo.js` — `tempo.html`: tap any key or the pad (a pause over 2.5 s
  starts over; bpm = taps − 1 over the time from the first tap), and a
  metronome (−5/−1/+1/+5 or typed bpm, time signature, subdivision) that
  the tapped tempo can be sent to; `?bpm=120&time=3/4` presets it.
- `review.js` — sorting and filters on `review.html`.
- `search.js` — search box on the song list; filters by title and artist,
  ignoring case and diacritics, and by the facets: an Extras toggle (with it
  off, extras are hidden, but when fewer than 10 other songs match, matching
  extras are listed below them after a line) and a language choice
  (All/Czech/English; a language hides songs without one, like melodies).
  The search and the facets are kept in the address
  (`?q=nohavica&extras=1&lang=czech`) and, for the `♪` of song pages, in
  `sessionStorage`. Focused on load where there is a mouse
  (not on touch screens, where the keyboard would cover the list).
- `chord_difficulty.json` — hand-made rating 1–5 of how hard each chord
  used in the songs is to play (no capo, usual hold), with easier holds
  for some barre chords (not used yet). Rate a new chord when a song adds
  one.
- `chords.js`, `chord_shapes.json` — `chords.html` (in the top bar's nav): a
  diagram of each common chord type on all 12 roots plus the slash chords of
  the songs, with finger numbers in the dots. Two switches: the level
  (`levels`: hand-made lists of beginner and intermediate chords, the rest is
  advanced) and the tag, worked out by `chords.js` from the shape (open:
  has an open string; barre: one finger on more strings) or the chord type
  (power, jazz). A search also finds chords of the other levels, listed
  below a label. `chordDiagram()` draws one as an SVG from its shape
  (`x32010 x32010`: frets, then fingers, from low E; easier holds follow the
  usual one). `build_site.py` writes the shapes into the script. Each chord
  is there once: `C#` also stands for `Db`, `sus4` for `4`, `add9` for
  `add2`, `dim` for `-dim`. On song pages it draws the song's chords under
  How to play, in the current key (`transpose.js` sends them in a
  `songchords` event); a chord without a shape shows a simpler one (`Bb/A` →
  `Bb`). Add a shape when a song adds a chord that is
  missing.
- `measure_layout.py` — counts tabs that fit at phone, tablet, laptop and
  desktop sizes in headless Chrome.
- `preview.sh [PORT]` (`./run` in the repo root links to it), `preview.py` —
  serves the site at http://localhost:8000/ and opens it; watches the files,
  rebuilds after a change (only changed songs are converted again) and
  reloads the open pages. Prints new warnings; a failed build keeps the last
  good site. Use it to check how the site looks before pushing.
- `check_links.py [SITE]` — fails (exit 1) on internal links, assets or
  `#fragments` in the built site that don't exist; CI runs it after the
  build.
- `new_warnings.py OLD_LOG NEW_LOG` — compares `check_headers.py` +
  `build_site.py` output, matching warnings by file name and message (not directory or line);
  exits 1 on new ones. CI's `warnings` job runs it against the commit
  before the push, or the main a PR merges into.
- `check_headers.py PATH...` — validates headers against the schema; prints
  warnings with a fix for each, always exits 0 (`--summary` for counts only).
- `schema_docs.py [OUT]` — prints the header reference generated from the
  schema; edit the schema, never the generated text.
- `migrate_header.py PATH...` — converts a song written with the old
  `key: value` header (lines, then two blank lines) to YAML, adding the
  defaults and a `review` status with todo items; skips symlinks and files
  that already have YAML. All tabs in the repo already use YAML.

There are no tests. `convert.py` is a minimal, strict parser of the YAML header
(needs PyYAML) and the body; a tab it can't parse is rendered as a raw `<pre>`
page. The build log lists parse failures and format warnings with file and
line, then a summary count. A parse failure or warning is not necessarily a bug
in the tab, but don't introduce new ones. To check a file (warnings and errors
on stderr):
`python3 scripts/code/convert.py < "songs/english/Some - Song.tab" > /dev/null; echo $?`

## Conventions

- Commits are small and use Conventional Commits: `type: desc`, imperative
  lowercase (`feat: add <song>`, `fix: <song> chords`, `docs: ...`,
  `chore: ...`).
- Work directly on `main`; use a branch only for risky experiments. Push only
  to test a big change on the live site.
