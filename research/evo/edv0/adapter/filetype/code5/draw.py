#!/usr/bin/env python3
"""FILETYPE-5 sample, once: new packages, judge and rules of FILETYPE-2, no name, owner or author of any earlier sample. Linked packages stay together and go,
by hash, to one of four streams (one per cycle, without labels for the engine) or to the test part.

  python3 draw.py --train DIR --before DIR,DIR --out DIR      --train: FILETYPE-3's training; --before: the samples of FILETYPE-3 and FILETYPE-4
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
three = sources.load("ft3_draw", os.path.join(FT, "code3", "draw.py"))
four = sources.load("ft4_draw", os.path.join(FT, "code4", "draw.py"))
CYCLES, TEST_SHARE = 4, 0.4


def part(group):
    """'test' for two fifths of the groups, else the cycle that sees them: 1 to 4."""
    h = int(hashlib.sha256(("filetype5part:" + group).encode()).hexdigest(), 16) % 1000
    return "test" if h < 1000 * TEST_SHARE else 1 + (h - int(1000 * TEST_SHARE)) * CYCLES // (1000 - int(1000 * TEST_SHARE))


def names(key):
    """As code/draw.py, but the three registries that list only a slice are asked for other and more slices: the old ones are nearly used up."""
    out = {"pypi": [x["name"] for x in B.js("https://pypi.org/simple/", "application/vnd.pypi.simple.v1+json")["projects"]],
           "gem": [x for x in B.get("https://index.rubygems.org/names").decode().split("\n") if x and x != "---"]}
    with ThreadPoolExecutor(4) as ex:
        got = ex.map(lambda t: json.loads(B.get("https://registry.npmjs.org/-/v1/search?text=%s&size=250&from=%d" % t) or b'{"objects":[]}'),
                     [(w, k) for w in B.WORDS for k in (0, 500, 750, 1000)])
        out["npm"] = sorted({o["package"]["name"] for j in got for o in j["objects"]})
        days = ["%d-%02d-%02dT%02d:00:00Z" % (y, m, 3 + int(key("day%d-%d" % (y, m)), 16) % 24, int(key("hour%d-%d" % (y, m)), 16) % 24) for y in range(2020, 2026) for m in range(1, 13)]
        mods = {}
        for b in ex.map(lambda d: (B.get("https://index.golang.org/index?since=%s&limit=600" % d) or b"").decode(), days):
            for ln in b.split("\n"):
                if ln:
                    j = json.loads(ln)
                    mods["/".join(j["Path"].split("/")[:2])] = j["Path"] + " " + j["Version"]
    out["go"] = sorted(mods.values())
    c = set()
    for k in range(120):
        h = int(key("crates%d" % k), 16)
        j = B.js("https://crates.io/api/v1/crates?letter=%s&page=%d&per_page=50&sort=alphabetical" % ("abcdefghijklmnopqrstuvwxyz"[h % 26], 1 + h // 26 % 40))
        c |= {x["id"] + " " + x["max_version"] for x in j.get("crates", [])}
        time.sleep(1)
    out["crate"] = sorted(c)
    return {k: sorted(v, key=lambda n: key(k + n)) for k, v in out.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--before", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--seed", default="filetype5")
    ap.add_argument("--packages", type=int, default=4000)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn: one draw only")
    for k in ("files", "aside"):
        os.makedirs(os.path.join(a.out, k), exist_ok=True)
    key = lambda s: hashlib.sha256((a.seed + ":" + s).encode()).hexdigest()  # noqa: E731
    k3 = lambda s: hashlib.sha256(("filetype3:" + s).encode()).hexdigest()  # noqa: E731
    k4 = lambda s: hashlib.sha256(("filetype4:" + s).encode()).hexdigest()  # noqa: E731
    before = a.before.split(",")
    banned = set(json.load(open(os.path.join(a.train, "keys.json"))))
    sites = {r["site"] for d in before for r in json.load(open(os.path.join(d, "rows.json")))}
    hashed = {s: hashlib.sha256(s.lower().encode()).hexdigest()[:16] for s in sites}
    banned |= set(hashed.values())
    first = [(s, p) for s, v in B.names(k3).items() for p in v[:450]] + [(s, p) for s, v in sources.names(k3).items() for p in v[:450]]
    first += [(s, p) for s, v in B.names(k4).items() for p in v[:1800]]
    again = set()
    with ThreadPoolExecutor(24) as ex:
        for k in ex.map(lambda t: B.keys(t[0], t[1], *sources.meta(*t)[1:]), first):
            again |= k
    banned |= again
    print("owners of the FILETYPE-3 and -4 files: %d, given back by asking again: %d (all are excluded from the rows)" % (len(sites), sum(h in again for h in hashed.values())), flush=True)
    heads = {three.read(os.path.join(d, "files", "%s.bin" % r["id"]))[:B.HEAD] for d in [a.train] + before for r in json.load(open(os.path.join(d, "rows.json")))}
    listed = names(key)
    print("names listed", {k: len(v) for k, v in listed.items()}, flush=True)
    got = three.ask([(s, p) for s, v in listed.items() for p in v[:a.packages]], key, banned)
    group, split = four.groups([(g[0], g[1]) for _, g in got if not isinstance(g, str)])
    rows, lost, _ = three.collect(got, key, a.out, heads, lambda e: True, lambda y: 10 * B.MAXN.get(y, 100), "main")
    for r in rows:
        r["group"] = group[r["site"]]
        r["half"] = part(r["group"])
    three.save(a.out, rows, lost)
    print("groups split for holding over 5%% of the packages: %d, packages in them %s" % (len(split), split))
    print("largest groups, files:", collections.Counter(r["group"] for r in rows).most_common(5))
    print(collections.Counter(r["half"] for r in rows))
    print(sorted(collections.Counter((str(r["half"]), r["y"]) for r in rows if r["y"] in ("py", "rb", "go", "toml")).items()))


if __name__ == "__main__":
    main()
