#!/usr/bin/env python3
"""P2: prints (hash only) the sha256 of every $E0_DIR/<tree>.json and of the interface input list, for commitment before the first gate call.
Usage: e0_commit.py E0_DIR INPUTS_JSONL. Output lines: '<sha256 of file>  <file name>' and 'INPUT_LIST_SHA256 <hash>'."""
import hashlib, os, sys
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def main(a):
    for fn in sorted(os.listdir(a[1])):
        if fn.endswith('.json'): print('%s  %s' % (sha(os.path.join(a[1], fn)), fn))
    print('INPUT_LIST_SHA256 ' + sha(a[2]))
if __name__ == '__main__': main(sys.argv)
