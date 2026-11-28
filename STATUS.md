# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`), but GitHub
  Pages is still in "Deploy from a branch" mode: its Jekyll build deploys right
  after ours and replaces the site with the README.
- YAML header schema, checker and migration script exist; no tab has been
  migrated yet (all use the legacy header).
- 32 tabs fail `convert.py` and are shown raw on the site (listed as warnings in
  the build log).
- `latex.py` copies whole files, so it would print YAML headers into the
  songbook.

## Next

1. Switch Pages to Settings → Pages → Source: GitHub Actions; re-run the
   "Website" workflow; check that https://vaclavblazej.github.io/tabs/all.html loads.
2. Make `latex.py` skip the YAML header.
3. Run `scripts/migrate_header.py songs melodies`, review the diff, commit.
4. Fill in missing header fields reported by `scripts/check_headers.py`.
5. Reduce `convert.py` parse failures.
