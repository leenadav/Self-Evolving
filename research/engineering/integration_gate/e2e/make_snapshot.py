#!/usr/bin/env python3
"""Write an UNSIGNED Tier 0 snapshot (canonical JSON bytes) for Layer A; the custodian signs the exact bytes.

usage: make_snapshot.py --version N [--prev HEX] --registry registry.json --root ROOT --protect REL [--protect REL ...] > snapshot.json

Sign (custodian, offline; the private key never leaves the custodian's machine):
  openssl genpkey -algorithm ed25519 -out tier0.key            # once
  openssl pkey -in tier0.key -pubout -out tier0.pub            # once; tier0.pub goes to the gate's own config, outside the tree
  openssl pkeyutl -sign -inkey tier0.key -rawin -in snapshot.json -out snapshot.sig
"""
import argparse, hashlib, json, os, sys

CONTEXT = 'self-evolving/tier0-snapshot/v1'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', type=int, required=True)
    ap.add_argument('--prev', default='')
    ap.add_argument('--registry', required=True)
    ap.add_argument('--root', required=True)
    ap.add_argument('--protect', action='append', required=True)
    a = ap.parse_args()
    reg = json.load(open(a.registry))
    man = {}
    for rel in a.protect:
        if os.path.isabs(rel) or '..' in rel.split('/'):
            raise SystemExit('protected path must be relative to --root: ' + rel)
        man[rel] = hashlib.sha256(open(os.path.join(a.root, rel), 'rb').read()).hexdigest()
    snap = {'context': CONTEXT, 'version': a.version, 'prev': a.prev, 'registry': reg, 'manifest': man}
    sys.stdout.write(json.dumps(snap, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
