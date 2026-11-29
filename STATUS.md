# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`) to
  https://vaclavblazej.github.io/tabs/.
- All 186 tabs use YAML headers: 178 have status `review`, 9 `incomplete`,
  each with todo items; capo/pitch/tuning not stated before are defaults to
  check.
- `check_headers.py`: 31 tabs miss `source`; 5 Czech tabs without an artist
  in the filename (Bláznova ukolébavka, Montgomery, Niagára, Okoř, Řekni, kde
  ty kytky jsou) miss `artist` (owner to decide: real artist or
  `traditional`).
- A song page shows capo/pitch/tuning first (unchecked values muted), the
  status badge with the todo list, then sources, media and notes.
- Song pages have transpose buttons (`scripts/transpose.js`); the offset is
  kept per song in the browser.
- The home page lists all songs; it and the category pages have a search
  box. `all.html` is not linked but still built for old links. The site has
  a phone layout and dark mode; tabs shrink to fit the screen (down to 10px,
  then scroll inside) and have A−/A+ buttons.
- Format rules for `+`, label lines and counts are settled in
  `docs/tab_format.md`; the site shows label lines as written. Every lyric line
  needs chords (a chord line above, `-` where none play, or label chords);
  every `[repeat X]` has the text of X written out in full below it, except
  where X is ASCII tab.
- All tabs parse. The build log lists the format warnings, each with a todo:
    - 202 sections in 73 tabs have lyrics without chords;
    - Jim Croce - Time in a bottle: `[2x] (1x)` after a tab line, notation for
      "once on the repeat" still to settle;
    - 12 chord lines are not transposed because of an odd chord (`Fm#` in
      Amaranthe - Hunger ×10, `Cad2` in Limp Bizkit - Behind Blue Eyes, `g` in
      Znám jednu starou zahradu).
- In 44 tabs chords were copied automatically from an earlier section of the
  same kind; a todo in each names the sections to check.
- The LaTeX songbook is archived. Restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## Next

Owner reviews songs one by one alongside, driven by each song's `todo`.

## Later

- Maybe the songbook again.
- Keep the screen awake on song pages (Wake Lock API) and/or auto-scroll.
- Show chords in a color (light and dark) so they stand out from lyrics.
- Search the lyrics too (needs a small index built with the site).
- Song page on phones: collapse todo/sources so the tab starts higher.
