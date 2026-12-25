# Status

## Now

- The site (https://vaclavblazej.github.io/tabs/) is built and deployed by
  CI: song pages with transpose, English/German chord names, stage mode,
  print and offline use, a song list with search and facets (extras,
  language), a settings menu, the UI in English or Czech (switched live),
  suggesting a change (a diff in a prefilled GitHub issue or email), a
  tap tempo page with a metronome (song pages play their `tempo`), and
  `review.html` with every song's todos and warnings.
  Details of each feature are in `AGENTS.md`.
- 191 tabs, all parse and use YAML headers; 9 are `complete`, 174
  `review`, 8 `incomplete`, so capo/pitch/tuning are mostly defaults.
- Every tab with chords has a `key` except five complete tabs. Guessed keys
  have a todo to check them.
- Missing header data: `time` in 177 tabs, `tempo` in 178, `source` in 31,
  `artist` in 4 Czech folk-like tabs (owner to decide: real artist or
  `traditional`).
- Format warnings: 204 sections in 72 songs have lyrics without chords;
  Jim Croce - Time in a bottle needs a notation for "once on the repeat".
  42 tabs have a todo to check copied chords.

## Next

- Owner reviews songs one by one with the `review-song` skill, driven by
  each song's `todo`, filling in `time` and `tempo`.
- Site work: pick from To decide.
- Add `key` to the 5 `complete` tabs without one (guesses: Zabili, zabili `C`,
  Růže z papíru `Dm`, Píseň proti trudomyslnosti `D`, Mezi Horami `Em`, Proměny
  `Am`); owner to confirm.
- Add a media field for who uploaded a recording (an official recording
  uploaded by a fan), e.g. `upload: official | unofficial`; set it in
  Čechomor - Mezi Horami and Včelín.

## Later

- Maybe the songbook again; restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## To decide

- Status badges and a status filter on song lists (owner: talk later).
- Auto-scroll on song pages.
- Search the lyrics too (needs a small index built with the site).
- Browse by artist on the home page.
- Chord diagrams: the fingering in the chord's hint bubble, and all chords of
  the song in one place (both need a table of fingerings).
- Chord sound: play a chord on click.
- Play along with a video: the tab scrolls in time with the recording (needs
  timing data per song).
- Guitar tuner that uses the microphone.
- Hide chords, to show only the lyrics.
- Print options: columns, margin, font size, with or without chords.
