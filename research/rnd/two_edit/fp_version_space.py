#!/usr/bin/env python3
"""Descriptive: the version space of one tightening atom for the false-positive tasks still open (math lane, M12).
Training probes only. For each task whose training errors are all false positives of one label L, and each simple
byte atom (a: _u8(m, o) == v; b: _u8(m, o) in S, |S| <= 3; c: lo <= _u8(m, o) <= hi, the tightest range), with o in
0..31 and the constants read off the positive probes of L, an atom is CONSISTENT when it holds on every training
probe the engine labels L correctly and fails on every false positive of L. Prints the number of consistent atoms
and the number of distinct offsets they use. One consistent atom means the fix is identified by training; many mean
training cannot choose (M12 section 4c).

  python3 -B fp_version_space.py --pool DIR --anatomy results/open_anatomy.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import library as L  # noqa: E402

TA = L.TA


def byte(m, o):
    return m[o] if o < len(m) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--anatomy")
    a = ap.parse_args()
    out = {}
    for tid, r in sorted(json.load(open(a.anatomy)).items()):
        if r["fn"] or r["conf"]:
            continue
        t = TA.task(os.path.join(a.pool, tid))
        fn = TA._classify(t.src)
        for lab in sorted({k[5:] for k in r["by"]}):
            pos = [m for m, y in t.probes if y == lab and fn(m) == lab]
            neg = [m for m, y in t.probes if y == "unknown" and fn(m) == lab]
            cons, offs = 0, set()
            for o in range(32):
                pv = [byte(m, o) for m in pos]
                if not pv or None in pv:
                    continue
                nv = [byte(m, o) for m in neg]
                S = set(pv)
                tests = []
                if len(S) == 1:
                    tests.append(lambda x, S=S: x in S)
                elif len(S) <= 3:
                    tests.append(lambda x, S=S: x in S)
                lo, hi = min(pv), max(pv)
                if (lo, hi) != (0, 255) and len(S) > 1:
                    tests.append(lambda x, lo=lo, hi=hi: x is not None and lo <= x <= hi)
                for f in tests:
                    if all(not f(x) for x in nv):
                        cons += 1
                        offs.add(o)
            out["%s:%s" % (tid, lab)] = {"pos": len(pos), "neg": len(neg), "consistent": cons,
                                         "offsets": sorted(offs)}
            print(tid, lab, json.dumps(out["%s:%s" % (tid, lab)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
