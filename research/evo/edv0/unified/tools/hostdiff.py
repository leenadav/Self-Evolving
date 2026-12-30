#!/usr/bin/env python3
"""Byte-diff of the hosted learner files against the originals (UNI-REPAIR). For every file in a plug-in's PINS.json: the working-tree bytes,
the bytes at the base commit (Self-Evolving main cb935d2c, `git show`), and the pinned sha256. Prints one line per file with its sha;
exit 0 only if every file is byte-identical to the base commit and to its pin.
    python3 -B unified/tools/hostdiff.py learners/repair/PINS.json learners/synth/PINS.json"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, EDV0)
from learners import hosting as H  # noqa: E402


def at_commit(rel, commit):
    r = subprocess.run(["git", "-C", H.REPO, "show", "%s:%s" % (commit, rel)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return r.stdout if r.returncode == 0 else None


def diff_bytes(a, b):
    if a is None or b is None:
        return None
    n = sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))
    return n


def check(pins_path):
    pins = H.read_pins(pins_path)
    bad = 0
    for rel, want in sorted(pins["files"].items()):
        with open(os.path.join(H.REPO, rel), "rb") as f:
            have = f.read()
        base = at_commit(rel, pins["base_commit"])
        n = diff_bytes(have, base)
        sha = hashlib.sha256(have).hexdigest()
        ok = n == 0 and sha == want
        bad += not ok
        print("%s %s  %s bytes differ from %s; pin %s" % (sha[:8], rel, "?" if n is None else n, pins["base_commit"], "ok" if sha == want else "MISMATCH " + want[:8]))
    return bad


def main(argv):
    bad = sum(check(p) for p in argv)
    print("hostdiff: %s" % ("ok, every hosted file is byte-identical to the base commit" if not bad else "%d file(s) differ" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or [os.path.join(EDV0, "learners", "repair", "PINS.json"), os.path.join(EDV0, "learners", "synth", "PINS.json")]))
