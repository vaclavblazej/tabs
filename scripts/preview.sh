#!/usr/bin/env bash
# Preview the website at http://localhost:PORT/ (default 8000), updated on every change. Needs uv.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
exec uv run -q --no-project --with-requirements scripts/requirements.txt python -B scripts/preview.py "$@"
