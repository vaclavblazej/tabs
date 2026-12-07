# Status

## Now

- The site (https://vaclavblazej.github.io/tabs/) is built and deployed by
  CI: song pages with transpose, English/German chord names, stage mode,
  print and offline use, song lists with search, a settings menu,
  suggesting a change (prefilled GitHub issue or email), and
  `review.html` with every song's todos and warnings.
  Details of each feature are in `AGENTS.md`.
- 191 tabs, all parse and use YAML headers; 2 are `complete`, 180
  `review`, 9 `incomplete`, so capo/pitch/tuning are mostly defaults.
- Missing header data: `time` in 182 tabs, `tempo` in 183, `source` in 31,
  `artist` in 4 Czech folk-like tabs (owner to decide: real artist or
  `traditional`).
- Format warnings: 205 sections in 74 songs have lyrics without chords;
  Jim Croce - Time in a bottle needs a notation for "once on the repeat".
  44 tabs have a todo to check copied chords.

## Next

- Owner reviews songs one by one with the `review-song` skill, driven by
  each song's `todo`, filling in `time` and `tempo`.
- Site work: pick from To decide.

## Later

- Maybe the songbook again; restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## To decide

- Status badges and a status filter on song lists (owner: talk later).
- Auto-scroll on song pages.
- Search the lyrics too (needs a small index built with the site).
- Browse by artist on the home page.
