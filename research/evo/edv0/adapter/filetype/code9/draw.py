#!/usr/bin/env python3
"""FILETYPE-9 sample: short texts in languages, laid out as FILETYPE-8's files, so that its program runs on them unchanged.

  python3 draw.py --wili DIR --known SUPPORTED_LANGUAGES.md --side dev|final --out DIR

WiLI-2018 (Thoma, Zenodo 841984, ODbL): 235 languages, 1,000 paragraphs of Wikipedia each. Only languages that whatlanggo, a language detector in Go, does not know.
A hash of the name puts a language on one side: dev for trying things out, final for the one run. Nothing of the other side is looked at.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import re

LANGUAGES, MOST, LEAST, TEST = 40, 1000, 150, 400        # languages per side; texts of the commonest and the rarest; test part in thousandths
RARE, SHARED = 4, 2                                      # two texts of a language that share this many words found in at most RARE of its texts are taken to be of one page

ALIAS = {"arb": "ara", "azj": "aze", "cmn": "zho", "pes": "fas", "ydd": "yid"}      # the detector's codes that WiLI writes otherwise


def h(s):
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


def side(lang):
    return "dev" if h("filetype9side:" + lang) % 2 else "final"


def sizes(n=LANGUAGES):
    """Texts per language, falling evenly by ratio from MOST to LEAST: some kinds are common, some rare."""
    return [round(MOST * (LEAST / MOST) ** (i / (n - 1))) for i in range(n)]


def pages(texts):
    """A group number per text: texts linked by rare words they share. WiLI does not say which page a paragraph is from."""
    words = [set(re.findall(r"\w{5,}", t)) for t in texts]
    where = collections.defaultdict(list)
    for i, w in enumerate(words):
        for x in w:
            where[x].append(i)
    pair = collections.Counter((a, b) for v in where.values() if 2 <= len(v) <= RARE for j, a in enumerate(v) for b in v[j + 1:])
    up = list(range(len(texts)))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for (a, b), n in sorted(pair.items()):
        if n >= SHARED:
            up[max(top(a), top(b))] = min(top(a), top(b))
    return [top(i) for i in range(len(texts))]


def part(group):
    v = h("filetype9part:" + group) % 1000
    return "test" if v < TEST else 1 + (v - TEST) * 4 // (1000 - TEST)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--wili", "--known", "--side", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn")
    known = set(re.findall(r"\|\s*([a-z]{3})\s*\|", open(a.known, encoding="utf8").read()))
    known |= {ALIAS[k] for k in known & set(ALIAS)}
    with open(os.path.join(a.wili, "labels.csv"), encoding="utf8") as f:
        T = [(r["Label"], r["ISO 369-3"], r["English"].strip()) for r in csv.DictReader(f, delimiter=";")]
    mine = sorted((x for x in T if x[0] not in known and x[1] not in known and side(x[0]) == a.side), key=lambda x: h("filetype9pick:" + x[0]))
    print("languages in all %d, unknown to the detector and on this side %d" % (len(T), len(mine)))
    want = {x[0]: n for x, n in zip(mine, sizes())}
    texts = collections.defaultdict(set)
    for s in ("train", "test"):
        with open(os.path.join(a.wili, "x_%s.txt" % s), encoding="utf8") as X, open(os.path.join(a.wili, "y_%s.txt" % s), encoding="utf8") as Y:
            for x, y in zip(X, Y):
                if y.strip() in want:
                    texts[y.strip()].add(x.strip())
    os.makedirs(os.path.join(a.out, "files"))
    rows = []
    for y, n in want.items():
        v = sorted(texts[y], key=lambda t: h("filetype9text:" + t))[:n]
        for t, g in zip(v, pages(v)):
            r = {"id": "%05d" % len(rows), "y": y, "group": "%s:%d" % (y, g)}
            r["half"] = part(r["group"])
            rows.append(r)
            with open(os.path.join(a.out, "files", r["id"] + ".bin"), "wb") as f:
                f.write(t.encode())
    with open(os.path.join(a.out, "rows.json"), "w") as f:
        json.dump(rows, f)
    G = collections.Counter(r["group"] for r in rows)
    print(len(rows), "texts,", len(G), "groups, largest", G.most_common(4), collections.Counter(str(r["half"]) for r in rows))
    print([(x[2], want[x[0]], sum(r["y"] == x[0] for r in rows)) for x in mine[:LANGUAGES]])


if __name__ == "__main__":
    main()
