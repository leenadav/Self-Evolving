#!/usr/bin/env python3
"""CI guard (P1): fail if any tracked file is an E0 list (a path matching e0/*.json or <64 hex>.json under an e0 directory). Run from the repository root.
The CI lane wires it; the E0 files must never be committed. Python 3.9, standard library only."""
import re, subprocess, sys
def main():
    out = subprocess.run(['git', 'ls-files'], capture_output=True, text=True).stdout.splitlines()
    bad = [f for f in out if re.search(r'(^|/)e0/[^/]+\.json$', f) or re.search(r'(^|/)[0-9a-f]{64}\.json$', f)]
    if bad: print('E0 file tracked: %d path(s)' % len(bad)); return 1
    print('no E0 file tracked'); return 0
if __name__ == '__main__': sys.exit(main())
