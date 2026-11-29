# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`) to
  https://vaclavblazej.github.io/tabs/.
- All 186 tabs use YAML headers: 180 have status `review`, 6 `incomplete`,
  each with todo items; capo/pitch/tuning not stated before are defaults to
  check.
- `check_headers.py`: 31 tabs miss `source`; 5 Czech tabs without an artist
  in the filename (Bláznova ukolébavka, Montgomery, Niagára, Okoř, Řekni, kde
  ty kytky jsou) miss `artist` (owner to decide: real artist or
  `traditional`).
- Format rules for repeats, `+`, label lines and counts are settled in
  `docs/tab_format.md`; the site shows label lines as written.
- 9 tabs fail `convert.py` (text before the first label: old songbook layout,
  melodies without a label, chord lines before the first label) and are shown
  raw on the site. The build log also lists 142 format warnings on 57 pages
  (lines after `[repeat X]` without `+`, counts not written as `[Nx]`, unknown
  repeat targets, `+` inside the indent, label chords aligned above lyrics).
- The LaTeX songbook is archived. Restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## Next

1. Push the header migration and check the live site.
2. Fix the 9 parse failures and the build warnings in the tabs by the rules in
   `docs/tab_format.md`.
3. Owner reviews songs one by one, driven by each song's `todo`.

## Later

- Website features: transpose, search, mobile layout.
- Site: show the todo as a list and mark default (unchecked) header values.
- Maybe the songbook again.
