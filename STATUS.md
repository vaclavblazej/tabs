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
- 19 tabs fail `convert.py` and are shown raw on the site (listed as warnings
  in the build log).
- The LaTeX songbook is archived. Restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## Next

1. Push the header migration and check the live site.
2. Study the 19 parse failures grouped by error (no fixes); ask the owner the
   open rule questions.
3. Fix the parse failures by the confirmed rules.
4. Owner reviews songs one by one, driven by each song's `todo`.

## Later

- Website features: transpose, search, mobile layout.
- Site: show the todo as a list and mark default (unchecked) header values.
- Maybe the songbook again.
