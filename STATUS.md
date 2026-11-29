# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`) to
  https://vaclavblazej.github.io/tabs/.
- All 186 tabs still use the legacy header; the YAML schema, checker and
  migration script exist.
- 32 tabs fail `convert.py` and are shown raw on the site (listed as warnings in
  the build log).
- The LaTeX songbook is archived. Restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## Next

1. Change schema and checker to the agreed header rules, migrate all tabs with
   defaults, commit, push, check the live site.
2. Study the 32 parse failures grouped by error (no fixes); ask the owner the
   open rule questions.
3. Fix the parse failures by the confirmed rules.
4. Owner reviews songs one by one, driven by each song's `todo`.

## Later

- Website features: transpose, search, mobile layout.
- Maybe the songbook again.
