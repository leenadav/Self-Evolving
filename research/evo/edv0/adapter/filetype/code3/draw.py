#!/usr/bin/env python3
"""FILETYPE-3 samples. Same judge, exclusions and one-file-per-format-and-owner rule as FILETYPE-2 (code/draw.py).

  python3 draw.py train --old DIR,DIR --out DIR          earlier files (now training) plus files of foreign formats from four more sources
  python3 draw.py test --train DIR --dump F --out DIR    new packages, none sharing a name, owner or author with any earlier sample; once
"""
import argparse
import collections
import hashlib
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import sources  # noqa: E402
import strings  # noqa: E402

B = sources.base


def read(p):
    with open(p, "rb") as f:
        return f.read()


def save(out, rows, lost):
    json.dump(rows, open(os.path.join(out, "rows.json"), "w"))
    json.dump(lost, open(os.path.join(out, "dropped.json"), "w"), indent=1, sort_keys=True)
    print(len(rows), "files", dict(collections.Counter(r["y"] for r in rows)))
    print("dropped", dict(lost))


def ask(todo, key, banned):
    with ThreadPoolExecutor(24) as ex:
        got = list(ex.map(lambda t: sources.package(t[0], t[1], lambda p: key(t[1] + p), banned), todo))
    return sorted(zip(todo, got), key=lambda t: key("take" + t[0][0] + t[0][1]))


def near(a, b):
    """Jaccard similarity of two heads' byte sequences (3/5/8) is at least one half: the same template, not a second example."""
    return 3 * len(a & b) >= len(a) + len(b)


def collect(got, key, out, heads, keep, cap, part, templates=False):
    """At most one file per format and owner, at most cap(format) files, in hash order. templates: also drop a near copy of an earlier file of its format."""
    shapes = collections.defaultdict(list)
    rows, lost, seen, n, used = [], collections.Counter(), set(), collections.Counter(), set()
    for (src, p), g in got:
        if isinstance(g, str):
            lost["package: " + g] += 1
            continue
        used |= g[1]
        for ext, (path, b) in sorted(g[2].items()):
            y0 = {"yaml": "yml", "tsx": "ts"}.get(ext, ext)
            if not keep(ext) or (g[0], y0) in seen or n[y0] >= cap(y0):
                continue
            i = key(src + p + path)[:16]
            dst = os.path.join(out, "files", i + ".bin")
            with open(dst, "wb") as f:
                f.write(b)
            y = B.judge(ext, dst)
            if y is None or b[:B.HEAD] in heads:
                lost["%s: %s" % (ext, "judge says no" if y is None else "same head")] += 1
                if y is None and ext in ("txt", "csv", "cfg", "ini", "conf", "properties"):
                    os.replace(dst, os.path.join(out, "aside", i + ".bin"))
                else:
                    os.unlink(dst)
                continue
            if templates:
                g_ = strings.grams(b[:B.HEAD])
                if any(near(g_, h) for h in shapes[y]):
                    lost["%s: near copy of an earlier one" % ext] += 1
                    os.unlink(dst)
                    continue
                shapes[y].append(g_)
            heads.add(b[:B.HEAD])
            seen.add((g[0], y))
            n[y] += 1
            rows.append({"id": i, "y": y, "site": g[0], "src": src, "name": os.path.basename(path) if y == "toml" else "", "unseen": y in sources.HELD_OUT, "part": part})
    return rows, lost, used


def train(a):
    key = lambda s: hashlib.sha256(("filetype3train:" + s).encode()).hexdigest()  # noqa: E731
    rows, heads, banned = [], set(), set()
    for d in a.old.split(","):
        for r in json.load(open(os.path.join(d, "rows.json"))):
            if r["y"] in sources.HELD_OUT:
                continue                                # a held-out format never enters training
            b = read(os.path.join(d, "files", "%s.bin" % r["id"]))
            if b[:B.HEAD] in heads:
                continue
            heads.add(b[:B.HEAD])
            shutil.copy(os.path.join(d, "files", "%s.bin" % r["id"]), os.path.join(a.out, "files"))
            rows.append({"id": r["id"], "y": r["y"], "site": r["site"], "part": "old"})
        if os.path.exists(os.path.join(d, "keys.json")):
            banned |= set(json.load(open(os.path.join(d, "keys.json"))))
        banned |= {hashlib.sha256(r["site"].lower().encode()).hexdigest()[:16] for r in json.load(open(os.path.join(d, "rows.json")))}
    # FILETYPE-2 kept only the owner of a test package; ask again who made them, so that their authors are excluded too
    k2 = lambda s: hashlib.sha256(("filetype2:" + s).encode()).hexdigest()  # noqa: E731
    old = [(s, p) for s, v in B.names(k2).items() for p in v[:450]]
    with ThreadPoolExecutor(24) as ex:
        for k in ex.map(lambda t: B.keys(t[0], t[1], *sources.meta(*t)[1:]), old):
            banned |= k
    todo = [(s, p) for s, v in sources.names(key).items() for p in v[:a.packages]]
    got = ask(todo, key, set())
    new, lost, used = collect(got, key, a.out, heads, lambda e: e in sources.RARE or e in sources.FOREIGN and e not in sources.HELD_OUT, lambda y: 60, "foreign")
    dev = os.path.join(a.out, "heldout_dev")            # files of the held-out formats, for development checks only; never trained on
    for k in ("files", "aside"):
        os.makedirs(os.path.join(dev, k))
    save(dev, *collect(got, key, dev, set(heads), lambda e: e in sources.HELD_OUT, lambda y: 40, "foreign")[:2])
    json.dump(sorted(banned | used), open(os.path.join(a.out, "keys.json"), "w"))
    save(a.out, rows + new, lost)


def gov(a, key, heads):
    """New GovDocs1 text and csv files: ids and heads never used before, at most 3 per site."""
    import re

    ft1 = sources.load("ft1_draw", os.path.join(os.path.dirname(HERE), "draw.py"))
    with open(a.dump, "rb") as f:
        urls = {int(m[1]): m[2].decode("latin1") for m in re.finditer(rb"\((\d+),'((?:[^'\\]|\\.)*)','", f.read())}
    with ThreadPoolExecutor(40) as ex:
        fs = [x for part in ex.map(ft1.directory, sorted(range(1000), key=lambda z: key("zip%d" % z))[:120]) for x in part]
    rows, lost = [], collections.Counter()
    for e in ("txt", "csv"):
        c, n = collections.Counter(), 0
        for f in sorted((f for f in fs if f[0].endswith("." + e) and 0 < f[3] <= ft1.CAP), key=lambda f: key(f[0])):
            i = int(os.path.basename(f[0]).split(".")[0])
            s = ft1.site(urls.get(i, ""))
            if n >= 60 or c[s] >= 3:
                continue
            dst = os.path.join(a.out, "files", "g%d.bin" % i)
            ft1.fetch(f, dst)
            h = read(dst)[:B.HEAD]
            if h in heads or B.judge(e, dst) is None:
                lost["gov " + e] += 1
                os.unlink(dst)
                continue
            heads.add(h)
            c[s] += 1
            n += 1
            rows.append({"id": "g%d" % i, "y": e, "site": "gov:" + s, "src": "gov", "name": "", "unseen": False, "part": "main"})
    return rows, lost


def drop_near(a, rows, lost):
    """Held-out files at least half like a training file or a held-out development file are not new: drop and count them."""
    import rivals

    old = [os.path.join(d, "files", "%s.bin" % r["id"]) for d in (a.train, os.path.join(a.train, "heldout_dev")) for r in json.load(open(os.path.join(d, "rows.json")))]
    new = [r for r in rows if r["unseen"]]
    path = lambda r: os.path.join(a.out, "files", "%s.bin" % r["id"])  # noqa: E731
    gone = {r["id"] for r, (s, _) in zip(new, rivals.nearest([read(p)[:B.HEAD] for p in old], [read(path(r))[:B.HEAD] for r in new])) if s >= .5}
    for r in new:
        if r["id"] in gone:
            lost["%s: held out, but near an earlier file" % r["y"]] += 1
            os.unlink(path(r))
    return [r for r in rows if r["id"] not in gone]


def test(a):
    key = lambda s: hashlib.sha256((a.seed + ":" + s).encode()).hexdigest()  # noqa: E731
    banned = set(json.load(open(os.path.join(a.train, "keys.json"))))
    heads = {read(os.path.join(a.train, "files", "%s.bin" % r["id"]))[:B.HEAD] for r in json.load(open(os.path.join(a.train, "rows.json")))}
    todo = [(s, p) for s, v in B.names(key).items() for p in v[:a.packages]]
    main_, lost, _ = collect(ask(todo, key, banned), key, a.out, heads, lambda e: True, lambda y: B.MAXN.get(y, 100), "main")
    g, l2 = gov(a, key, heads)
    todo = [(s, p) for s, v in sources.names(key).items() for p in v[:a.packages]]
    extra, l3, _ = collect(ask(todo, key, banned), key, a.out, heads, lambda e: e in sources.FOREIGN, lambda y: 60, "foreign", True)
    lost = lost + l2 + collections.Counter({"foreign " + k: v for k, v in l3.items()})
    save(a.out, drop_near(a, main_ + g + extra, lost), lost)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("train", "test"))
    for k in ("--old", "--train", "--dump"):
        ap.add_argument(k)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", default="filetype3")
    ap.add_argument("--packages", type=int, default=450)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn: one draw only")
    for k in ("files", "aside"):
        os.makedirs(os.path.join(a.out, k), exist_ok=True)
    {"train": train, "test": test}[a.mode](a)


if __name__ == "__main__":
    main()
