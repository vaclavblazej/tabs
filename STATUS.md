# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`) to
  https://vaclavblazej.github.io/tabs/.
- All 186 tabs use YAML headers: 178 have status `review`, 8 `incomplete`,
  each with todo items; capo/pitch/tuning not stated before are defaults to
  check.
- `check_headers.py`: 31 tabs miss `source`; 5 Czech tabs without an artist
  in the filename (Bláznova ukolébavka, Montgomery, Niagára, Okoř, Řekni, kde
  ty kytky jsou) miss `artist` (owner to decide: real artist or
  `traditional`).
- Format rules for repeats, `+`, label lines and counts are settled in
  `docs/tab_format.md`; the site shows label lines as written.
- All tabs parse. The build log lists 1 format warning (Jim Croce - Time in a
  bottle: `2x (1x)` after a tab line, meaning unclear, todo added).
- About 25 tabs still use Czech chord names (`H`, `mi`); convert them when
  touching the file.
- The LaTeX songbook is archived. Restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## Next

1. Convert Czech chord names (`H`, `mi`) in the remaining tabs.
2. Site: show the todo as a list and mark default (unchecked) header values.
3. Site: transpose buttons.
4. Site: search and mobile layout.

Owner reviews songs one by one alongside, driven by each song's `todo`.

## Later

- Maybe the songbook again.
