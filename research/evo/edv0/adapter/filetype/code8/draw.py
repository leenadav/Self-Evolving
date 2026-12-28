#!/usr/bin/env python3
"""FILETYPE-8 sample, once: as FILETYPE-5 to -7 (same lists, judge, limits, four streams and test part), with a new seed, and the packages of all three excluded too.

  python3 draw.py --train DIR --before DIR,DIR --out DIR      --train: FILETYPE-3's training; --before: the samples of FILETYPE-3 to -7
"""
import argparse
import collections
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code3")]
import sources  # noqa: E402

B = sources.base


def patient(ask):
    """ask, where a reply cut off on the way is asked for again (the first try of this draw stopped on one, before any file was chosen)."""
    def js(*a):
        for k in range(4):
            try:
                return ask(*a)
            except (ValueError, EOFError):
                if k == 3:
                    raise
                time.sleep(2)
    return js


B.js, sources.js = patient(B.js), patient(sources.js)
three = sources.load("ft3_draw", os.path.join(FT, "code3", "draw.py"))
four = sources.load("ft4_draw", os.path.join(FT, "code4", "draw.py"))
five = sources.load("ft5_draw", os.path.join(FT, "code5", "draw.py"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--before", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--seed", default="filetype8")
    ap.add_argument("--packages", type=int, default=4000)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn: one draw only")
    for k in ("files", "aside"):
        os.makedirs(os.path.join(a.out, k), exist_ok=True)
    key = lambda s: hashlib.sha256((a.seed + ":" + s).encode()).hexdigest()  # noqa: E731
    k3 = lambda s: hashlib.sha256(("filetype3:" + s).encode()).hexdigest()  # noqa: E731
    k4 = lambda s: hashlib.sha256(("filetype4:" + s).encode()).hexdigest()  # noqa: E731
    k5 = lambda s: hashlib.sha256(("filetype5:" + s).encode()).hexdigest()  # noqa: E731
    k6 = lambda s: hashlib.sha256(("filetype6:" + s).encode()).hexdigest()  # noqa: E731
    k7 = lambda s: hashlib.sha256(("filetype7:" + s).encode()).hexdigest()  # noqa: E731
    before = a.before.split(",")
    banned = set(json.load(open(os.path.join(a.train, "keys.json"))))
    sites = {r["site"] for d in before for r in json.load(open(os.path.join(d, "rows.json")))}
    hashed = {s: hashlib.sha256(s.lower().encode()).hexdigest()[:16] for s in sites}
    banned |= set(hashed.values())
    first = [(s, p) for s, v in B.names(k3).items() for p in v[:450]] + [(s, p) for s, v in sources.names(k3).items() for p in v[:450]]
    first += [(s, p) for s, v in B.names(k4).items() for p in v[:1800]]
    first += [(s, p) for s, v in five.names(k5).items() for p in v[:4000]]
    first += [(s, p) for s, v in five.names(k6).items() for p in v[:4000]]
    first += [(s, p) for s, v in five.names(k7).items() for p in v[:4000]]
    again = set()
    with ThreadPoolExecutor(24) as ex:
        for k in ex.map(lambda t: B.keys(t[0], t[1], *sources.meta(*t)[1:]), first):
            again |= k
    banned |= again
    print("owners of the FILETYPE-3 to -7 files: %d, given back by asking again: %d (all are excluded from the rows)" % (len(sites), sum(h in again for h in hashed.values())), flush=True)
    heads = {three.read(os.path.join(d, "files", "%s.bin" % r["id"]))[:B.HEAD] for d in [a.train] + before for r in json.load(open(os.path.join(d, "rows.json")))}
    listed = five.names(key)
    print("names listed", {k: len(v) for k, v in listed.items()}, flush=True)
    got = three.ask([(s, p) for s, v in listed.items() for p in v[:a.packages]], key, banned)
    group, split = four.groups([(g[0], g[1]) for _, g in got if not isinstance(g, str)])
    rows, lost, _ = three.collect(got, key, a.out, heads, lambda e: True, lambda y: 10 * B.MAXN.get(y, 100), "main")
    for r in rows:
        r["group"] = group[r["site"]]
        r["half"] = five.part(r["group"])
    three.save(a.out, rows, lost)
    print("groups split for holding over 5%% of the packages: %d, packages in them %s" % (len(split), split))
    print("largest groups, files:", collections.Counter(r["group"] for r in rows).most_common(5))
    print(collections.Counter(r["half"] for r in rows))
    print(sorted(collections.Counter((str(r["half"]), r["y"]) for r in rows if r["y"] in ("py", "rb", "go", "toml")).items()))


if __name__ == "__main__":
    main()
