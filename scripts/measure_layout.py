#!/usr/bin/env python3
"""Measure how many song tabs fit on screen in headless Chrome."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

SCRIPTS = Path(__file__).resolve().parent
VIEWPORTS = {
    (360, 680): 'Phone',
    (390, 740): 'Phone',
    (414, 800): 'Phone',
    (800, 1180): 'Tablet portrait',
    (1280, 700): 'Tablet landscape',
    (1366, 650): 'Laptop',
    (1536, 750): 'Laptop',
    (3024, 1964): 'Laptop',
    (1920, 920): 'Desktop',
    (2560, 1280): 'Desktop',
    (3840, 2160): 'Desktop 4K',
}


class QuietHandler(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, format, *args):
        pass


def viewport(value):
    match = re.fullmatch(r'([1-9][0-9]*)x([1-9][0-9]*)', value)
    if not match:
        raise argparse.ArgumentTypeError('use WIDTHxHEIGHT in CSS pixels, such as 1536x750')
    return tuple(map(int, match.groups()))


def measure(site, viewports):
    script = (SCRIPTS / 'measure_layout.js').read_text(encoding='utf-8').strip()
    browser = ['agent-browser', '--headed', 'false', '--hide-scrollbars', 'true',
               '--session', f'tabs-layout-{uuid4().hex[:12]}']
    handler = partial(QuietHandler, directory=str(site))
    rows = []
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/index.html'
            subprocess.run([*browser, 'open', url], check=True, timeout=30, stdout=sys.stderr)
            for width, height in viewports:
                result = subprocess.run([*browser, '--json', 'eval', '--stdin'],
                                        input=f'{script}({width}, {height})', text=True,
                                        stdout=subprocess.PIPE, timeout=60)
                response = json.loads(result.stdout)
                if not response['success']:
                    raise RuntimeError(response['error'])
                rows.append(response['data']['result'])
        finally:
            server.shutdown()
            subprocess.run([*browser, 'close'], stdout=sys.stderr, timeout=30)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, help='measure an existing build directory')
    parser.add_argument('--viewport', type=viewport, action='append', metavar='WIDTHxHEIGHT',
                        help='set a viewport size (repeat for multiple sizes)')
    parser.add_argument('--json', action='store_true', help='print the report as JSON')
    args = parser.parse_args()
    if not shutil.which('agent-browser'):
        parser.error('install agent-browser and run agent-browser install to set up Chrome')
    if args.site is not None and not (args.site / 'index.html').is_file():
        parser.error(f'no index.html in {args.site}')

    try:
        with TemporaryDirectory(prefix='tabs-layout-') as temp:
            site = args.site
            if site is None:
                site = Path(temp) / 'site'
                subprocess.run(['uv', 'run', '--no-project', '--with-requirements',
                                str(SCRIPTS / 'requirements.txt'), 'python', '-B',
                                str(SCRIPTS / 'build_site.py'), str(site)],
                               check=True, stdout=sys.stderr)
            rows = measure(site, args.viewport or VIEWPORTS)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f'{parser.prog}: {error}\n')

    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(f'{"Device":<16}  {"Viewport":<12} {"Fully visible":>13} '
              f'{"Tab scrolls sideways":>20} {"Page scrolls sideways":>21}')
        for row in rows:
            width, height = row['width'], row['height']
            device = VIEWPORTS.get((width, height), 'Custom')
            size = f'{width}x{height}'
            fit = f'{row["fully_visible"]}/{row["songs"]}'
            print(f'{device:<16}  {size:<12} {fit:>13} '
                  f'{row["tab_horizontal_scroll"]:>20} {row["page_horizontal_scroll"]:>21}')


if __name__ == '__main__':
    main()
