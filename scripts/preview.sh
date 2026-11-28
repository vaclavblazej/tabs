#!/usr/bin/env bash
# Build the website and serve it at http://localhost:PORT/ (default 8000). Needs uv.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${1:-8000}"
RUN=(uv run --no-project --with-requirements scripts/requirements.txt python -B)
"${RUN[@]}" scripts/build_site.py
echo "Serving at http://localhost:$PORT/ (Ctrl+C to stop)"
exec "${RUN[@]}" -m http.server --directory _site --bind 127.0.0.1 "$PORT"
