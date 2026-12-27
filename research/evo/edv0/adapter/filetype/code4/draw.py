#!/usr/bin/env python3
"""FILETYPE-4 sample, once: 1,800 new packages per registry, judge and rules of FILETYPE-2, no name, owner or author of any earlier sample; then every owner goes
as a whole, by hash, to the pool (which the engine searches without labels) or to the test half.

  python3 draw.py --train DIR --before DIR --out DIR      --train: FILETYPE-3's training; --before: FILETYPE-3's test sample
"""
import argparse
import collections
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code3")]
import sources  # noqa: E402

B = sources.base
three = sources.load("ft3_draw", os.path.join(FT, "code3", "draw.py"))


def half(owner):
    return "pool" if hashlib.sha256(("filetype4half:" + owner).encode()).digest()[0] % 2 else "test"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--before", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--seed", default="filetype4")
    ap.add_argument("--packages", type=int, default=1800)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn: one draw only")
    for k in ("files", "aside"):
        os.makedirs(os.path.join(a.out, k), exist_ok=True)
    key = lambda s: hashlib.sha256((a.seed + ":" + s).encode()).hexdigest()  # noqa: E731
    # FILETYPE-3's test packages, asked again for their authors; their owners also straight from the rows
    k3 = lambda s: hashlib.sha256(("filetype3:" + s).encode()).hexdigest()  # noqa: E731
    banned = set(json.load(open(os.path.join(a.train, "keys.json"))))
    sites = {r["site"] for r in json.load(open(os.path.join(a.before, "rows.json")))}
    banned |= {hashlib.sha256(s.lower().encode()).hexdigest()[:16] for s in sites}
    first = [(s, p) for s, v in B.names(k3).items() for p in v[:450]] + [(s, p) for s, v in sources.names(k3).items() for p in v[:450]]
    with ThreadPoolExecutor(24) as ex:
        for k in ex.map(lambda t: B.keys(t[0], t[1], *sources.meta(*t)[1:]), first):
            banned |= k
    heads = {three.read(os.path.join(d, "files", "%s.bin" % r["id"]))[:B.HEAD] for d in (a.train, a.before) for r in json.load(open(os.path.join(d, "rows.json")))}
    todo = [(s, p) for s, v in B.names(key).items() for p in v[:a.packages]]
    rows, lost, _ = three.collect(three.ask(todo, key, banned), key, a.out, heads, lambda e: True, lambda y: 4 * B.MAXN.get(y, 100), "main")
    for r in rows:
        r["half"] = half(r["site"])
    three.save(a.out, rows, lost)
    print(collections.Counter(r["half"] for r in rows), collections.Counter((r["half"], r["y"]) for r in rows if r["y"] in ("py", "rb", "go", "toml")))


if __name__ == "__main__":
    main()
