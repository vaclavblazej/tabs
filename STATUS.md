# Status

## Now

- Website builds and deploys in CI (`.github/workflows/pages.yml`) to
  https://vaclavblazej.github.io/tabs/.
- YAML header schema, checker and migration script exist; no tab has been
  migrated yet (all use the legacy header).
- 32 tabs fail `convert.py` and are shown raw on the site (listed as warnings in
  the build log).

## Next

1. Run `scripts/migrate_header.py songs melodies`, review the diff, commit.
2. Fill in missing header fields reported by `scripts/check_headers.py`.
3. Reduce `convert.py` parse failures.
