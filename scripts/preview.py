#!/usr/bin/env python3
"""Serve the website locally and update it when a file changes: preview.py [PORT]

Builds into a temporary directory, so a failed build keeps the last good site.
Open pages reload themselves after each build.
"""

import contextlib
import io
import re
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
WATCHED = ('songs', 'extras', 'docs', 'scripts')
SUFFIXES = {'.tab', '.md', '.py', '.js', '.json', '.css', '.svg', '.webmanifest'}
# read when the build modules are imported
RELOAD_SUFFIXES = {'.py', '.json'}
INTERVAL = 0.2
VERSION_PATH = '/__version'
RELOAD_SCRIPT = f"""<script>
(function () {{
  var seen;
  setInterval(function () {{
    if (document.hidden) return;
    fetch('{VERSION_PATH}').then(function (r) {{ return r.ok ? r.text() : seen; }}).then(function (now) {{
      if (seen && now !== seen) location.reload();
      seen = now;
    }}, function () {{}});
  }}, 300);
}})();
</script>
""".encode()


class Site:
    root = None
    version = ''


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, site, **kwargs):
        self.site = site
        super().__init__(*args, directory=str(site.root), **kwargs)

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def reply(self, data, kind):
        self.send_response(200)
        self.send_header('Content-Type', f'{kind}; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == VERSION_PATH:
            return self.reply(self.site.version.encode(), 'text/plain')
        path = Path(self.translate_path(self.path))
        if path.is_dir() and self.path.split('?')[0].endswith('/'):
            path /= 'index.html'
        if path.suffix == '.html' and path.is_file():
            # the version of the page, so a build during loading is not missed
            script = RELOAD_SCRIPT.replace(b'var seen;', f"var seen = '{self.site.version}';".encode())
            return self.reply(path.read_bytes() + script, 'text/html')
        return super().do_GET()


def snapshot():
    files = {}
    for folder in WATCHED:
        for path in (ROOT / folder).rglob('*'):
            if path.suffix in SUFFIXES:
                with contextlib.suppress(OSError):
                    stat = path.stat()
                    files[path] = (stat.st_mtime_ns, stat.st_size)
    return files


def load_builder():
    for name, module in list(sys.modules.items()):
        if name != '__main__' and Path(getattr(module, '__file__', None) or '/').is_relative_to(SCRIPTS):
            del sys.modules[name]
    return import_module('build_site')


def warnings_in(log):
    """Each warning line by its text without the line number."""
    return {re.sub(r':\d+: ', ': ', line, count=1): line
            for line in log.splitlines() if line.startswith('warning: ')}


def bind(port, site):
    for candidate in range(port, port + 10):
        try:
            return ThreadingHTTPServer(('127.0.0.1', candidate), partial(Handler, site=site))
        except OSError:
            url = f'http://localhost:{candidate}/'
            with contextlib.suppress(OSError), urllib.request.urlopen(url + VERSION_PATH[1:], timeout=2):
                print(f'Already running at {url}')
                webbrowser.open(url)
                sys.exit()
    sys.exit(f'ports {port} to {port + 9} are taken')


def watch(tmp, server, site):
    url = f'http://localhost:{server.server_port}/'
    builder, files, known = None, {}, None
    for number in range(1, sys.maxsize):
        while (now := snapshot()) == files:
            time.sleep(INTERVAL)
        changed = {p for p in now.keys() | files.keys() if now.get(p) != files.get(p)}
        files = now
        start = time.monotonic()
        log = io.StringIO()
        out = Path(tmp, str(number))
        try:
            with contextlib.redirect_stdout(log):
                if builder is None or any(p.suffix in RELOAD_SUFFIXES for p in changed):
                    builder = None
                    builder = load_builder()
                builder.main([str(out)])
        except (Exception, SystemExit):
            traceback.print_exc()
            print('Build failed; still showing the last good site')
            continue
        old, site.root, site.version = site.root, out, str(time.time_ns())
        took = f'{time.monotonic() - start:.1f} s'
        warnings = warnings_in(log.getvalue())
        if known is None:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            count = sum(line.startswith('warning: ') for line in log.getvalue().splitlines())
            print(f'Built in {took}, {count} warnings (see {url}review.html)')
            print(f'Serving at {url} and watching for changes (Ctrl+C to stop)', flush=True)
            webbrowser.open(url)
        else:
            names = ', '.join(sorted(p.name for p in changed)[:3]) + ', …' * (len(changed) > 3)
            print(f'{time.strftime("%H:%M:%S")} updated in {took}: {names}', flush=True)
            for text in warnings.keys() - known:
                print(f'  {warnings[text]}', flush=True)
        known = warnings.keys()
        # a page loading right now may still read the previous build
        if old:
            older = Path(tmp, str(int(old.name) - 1))
            builder.shutil.rmtree(older, ignore_errors=True)


def main(argv):
    site = Site()
    server = bind(int(argv[0]) if argv else 8000, site)
    with tempfile.TemporaryDirectory(prefix='tabs-') as tmp, contextlib.suppress(KeyboardInterrupt):
        watch(tmp, server, site)


if __name__ == '__main__':
    main(sys.argv[1:])
