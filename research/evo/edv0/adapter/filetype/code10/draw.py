#!/usr/bin/env python3
"""FILETYPE-10 sample: languages in three roles. *known* ones are in all eight cycles, *new* ones turn up only from cycle 5 on, *never* ones are only in the test.

  python3 draw.py --wili DIR --known SUPPORTED_LANGUAGES.md --set dev|spent|final --out DIR

known and new come in turn from one list of WiLI languages that whatlanggo does not list, never from another:
dev = FILETYPE-9's rehearsal languages, never = those of its run; spent = the other way round; final = the final side's languages that no one has opened, never = the languages whatlanggo does list.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "code3")]
import sources  # noqa: E402

nine = sources.load("ft9_draw", os.path.join(os.path.dirname(HERE), "code9", "draw.py"))
h = nine.h
CYCLES, NEW_FROM, TEST, NEVER = 8, 5, 400, 30              # NEVER: texts per never-met language; as many of each were FILETYPE-9's, see fresh


def when(group, role):
    """'test' or the cycle that sees the group."""
    v = h("filetype10part:" + group) % 1000
    if v < TEST or role == "never":
        return "test"
    first = 1 if role == "known" else NEW_FROM
    return first + (v - TEST) * (CYCLES + 1 - first) // (1000 - TEST)


def fresh(texts):
    """Without the texts that FILETYPE-9's outside.py tried on its engine: their results are known."""
    return set(texts) - set(sorted(texts, key=lambda t: h("filetype9outside:" + t))[:NEVER])


def languages(T, listed, which):
    """T: (label, ISO code) of all. Returns (the languages of known and new, those never met)."""
    un = [x for x, iso in T if not {x, iso} & listed]
    side = {s: sorted((x for x in un if nine.side(x) == s), key=lambda x: h("filetype9pick:" + x)) for s in ("dev", "final")}
    n = nine.LANGUAGES
    return {"dev": (side["dev"][:n], side["final"][:n]), "spent": (side["final"][:n], side["dev"][:n]), "final": (side["final"][n:], [x for x, _ in T if x not in un])}[which]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--wili", "--known", "--set", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn")
    with open(a.known, encoding="utf8") as f:
        listed = set(re.findall(r"\|\s*([a-z]{3})\s*\|", f.read()))
    listed |= {nine.ALIAS[k] for k in listed & set(nine.ALIAS)}
    with open(os.path.join(a.wili, "labels.csv"), encoding="utf8") as f:
        T = [(r["Label"], r["ISO 369-3"], r["English"].strip()) for r in csv.DictReader(f, delimiter=";")]
    main_, never = languages([t[:2] for t in T], listed, a.set)
    if set(main_) & set(never) or set(main_) & nine.RENAMED:
        raise SystemExit("a language in two roles, or a label that the engine renames")
    want = {y: (n, "new" if i % 2 else "known") for i, (y, n) in enumerate(zip(main_, nine.sizes(len(main_))))}
    want.update({y: (NEVER, "never") for y in never})
    texts = collections.defaultdict(set)
    for s in ("train", "test"):
        with open(os.path.join(a.wili, "x_%s.txt" % s), encoding="utf8") as X, open(os.path.join(a.wili, "y_%s.txt" % s), encoding="utf8") as Y:
            for x, y in zip(X, Y):
                if y.strip() in want:
                    texts[y.strip()].add(x.strip())
    if a.set == "final":
        before = sum(len(texts[y]) for y in never)
        texts.update({y: fresh(texts[y]) for y in never})
        print("texts of never-met languages left out because FILETYPE-9 tried them:", before - sum(len(texts[y]) for y in never), "of", before)
    os.makedirs(os.path.join(a.out, "files"))
    drawn, note = [], []
    for y, (n, role) in want.items():
        v = sorted(texts[y], key=lambda t: h("filetype10text:" + t))[:n]
        G, more = nine.pages(v)
        name = [hashlib.sha256(("filetype10group:%s:%d" % (y, g)).encode()).hexdigest()[:16] for g in G]
        W = [when(g, role) for g in name]
        drawn += list(zip(v, [y] * len(v), name, [role] * len(v), W))
        test, rest = [t for t, w in zip(v, W) if w == "test"], [t for t, w in zip(v, W) if w != "test"]
        note.append((y, role, len(v), len(set(G)), max(collections.Counter(G).values()), len(test), *[len({x for x, _ in nine.alike(test, least, rest)}) for least in (.8, .5, .3)]))
    drawn.sort(key=lambda d: h("filetype10id:" + d[0] + d[1]))
    rows = []
    for t, y, g, role, w in drawn:
        rows.append({"id": "%05d" % len(rows), "y": y, "group": g, "role": role, "when": w})
        with open(os.path.join(a.out, "files", rows[-1]["id"] + ".bin"), "wb") as f:
            f.write(t.encode())
    with open(os.path.join(a.out, "rows.json"), "w") as f:
        json.dump(rows, f)
    print(len(rows), "texts;", {r: len({x["y"] for x in rows if x["role"] == r}) for r in ("known", "new", "never")}, "languages")
    print("texts per role and cycle", sorted(collections.Counter((r["role"], str(r["when"])) for r in rows).items()))
    print("language, role, texts, groups, largest, test texts, of these alike to a text of the cycles by .8, .5, .3")
    name = {t[0]: t[2] for t in T}
    for c in note:
        if c[1] != "never":
            print("%-24s %-6s" % (name[c[0]], c[1]), *["%5d" % x for x in c[2:]])


if __name__ == "__main__":
    main()
