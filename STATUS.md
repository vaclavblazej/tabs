# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`) to
  https://vaclavblazej.github.io/tabs/. A broken internal link fails the
  build and stops the deploy; build or header warnings added by a push or
  PR fail a separate `warnings` job, and the site still deploys.
- All 186 source tabs use YAML headers: 178 have status `review`, 8 `incomplete`,
  each with todo items. The site also lists one linked cover. Default
  capo/pitch/tuning values need checking.
- `check_headers.py`: 31 tabs miss `source`; 5 Czech tabs without an artist
  in the filename (Bláznova ukolébavka, Montgomery, Niagára, Okoř, Řekni, kde
  ty kytky jsou) miss `artist` (owner to decide: real artist or
  `traditional`).
- Song pages show capo/pitch/tuning and status above the tab. Song details
  opens the todo list, sources, media and notes.
- Song pages have transpose buttons (`scripts/transpose.js`); the offset is
  kept per song in the browser.
- The home page lists all songs; it and the category pages have a search
  box. `all.html` is not linked but still built for old links. The site has
  dark mode. Song pages use the window width and flow sections into columns
  on wide screens. Phones use one column with horizontal scroll for long
  lines. A−/A+ buttons adjust the tab text size. Chords are colored.
  ASCII tab is drawn as a staff with solid string lines and bar lines.
  Each chord line sits close to its lyric. Duration marks (`.` `;` `'`) show
  small and gray, with beams above the chord, joined within a beat as in
  notation; hovering or tapping a chord shows a hint, and Song details has
  a key.
- All pages share `style.css` (a paper column on a sand background with rust
  accents, akin to https://vaclavblazej.github.io/) and a favicon, and start
  with a sticky top bar (site title, Docs, and the page's buttons) with an
  Auto/Light/Dark theme menu behind an icon button; song, category and home pages have a meta description.
  Missing pages show `404.html`. Song pages end with "Edit on GitHub" and
  "Raw .tab" links (to the target file for symlinked covers).
- A Stage button on song pages leaves only the tab, a small title and a
  sticky bar with the transpose, text size and Stage buttons, and keeps the
  screen on; the choice is kept in the browser for all songs.
- Keyboard shortcuts (shown in the button tooltips): `+`/`-`/`0` transpose,
  `[`/`]` text size, `s` stage mode on song pages; `/` focuses the search on
  song lists and the review page.
- Printing a song gives black-on-white pages with the title, capo/pitch/
  tuning and the tab only; tab sections are not split across pages.
- A "Download all" button in the top bar saves the whole site for offline
  use and offers an update when the site changed; the site can be added to
  the home screen.
- `review.html` (linked from the home page) lists every song except symlinked
  covers with its state, todos, build and header warnings and unchecked
  capo/pitch/tuning; it can be sorted and filtered.
- `scripts/measure_layout.py` counts tabs that fit at phone, tablet, laptop,
  and desktop sizes in headless Chrome.
- `docs/tab_format.md` defines `+`, label lines, counts, and `;` for a 3/4-beat
  duration. The site shows label lines as written. Every lyric line
  needs chords (a chord line above, `-` where none play, or label chords);
  every `[repeat X]` has the text of X written out in full below it, except
  where X is ASCII tab.
- All tabs parse. The build log lists the format warnings, each with a todo:
    - 205 sections across 74 song pages have lyrics without chords.
    - Jim Croce - Time in a bottle: `[2x] (1x)` after a tab line, notation for
      "once on the repeat" still to settle.
- In 44 tabs, todos name sections with copied chords to check.
- The LaTeX songbook is archived. Restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## Next

Owner reviews songs one by one alongside, driven by each song's `todo`.

Add timing to every song's header: the time signature (`4/4`, `3/4`,
`6/8`, ...) and the tempo (beats per minute; one beat = a chord without a
duration mark). Make both required, so a song without them gets a warning
and shows on the review page until filled in from the recording; show them
next to capo/pitch/tuning on song pages.

## Later

- Maybe the songbook again.

## To decide

- Status badges and a status filter on song lists (owner: talk later).
- Auto-scroll on song pages.
- Search the lyrics too (needs a small index built with the site).
- Browse by artist on the home page.
