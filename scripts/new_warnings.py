#!/usr/bin/env python3
"""List warnings in NEW that are not in OLD; exit 1 if there are any.

Usage: new_warnings.py OLD_LOG NEW_LOG

The logs are the output of build_site.py and check_headers.py. A warning is
matched by file name and message, ignoring the directory and the line
number, so moving a song or editing it above an existing warning does not
make it new. A renamed file makes all of its warnings new.
"""

import re
import sys
from collections import Counter


def warnings(path):
    with open(path, encoding='utf-8') as f:
        return Counter(re.sub(r'^warning: (?:[^:]*/)?([^/:]+\.tab)(?::\d+)?:', r'warning: \1:', line.rstrip('\n'))
                       for line in f if line.startswith('warning: '))


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    old, new = map(warnings, argv)
    added = new - old
    for line in sorted(added.elements()):
        print(line)
    fixed = sum((old - new).values())
    print(f'{sum(added.values())} new warnings, {fixed} fixed')
    return 1 if added else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
