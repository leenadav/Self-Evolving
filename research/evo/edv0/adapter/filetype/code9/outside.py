#!/usr/bin/env python3
"""FILETYPE-9, a report beside the verdict: what do the built programs say about texts in languages that the engine never met?

  python3 outside.py --wili DIR --known SUPPORTED_LANGUAGES.md --work DIR --out result.json      --work: the --work folder of code8/run.py after its run

30 texts, by hash, of each WiLI language that whatlanggo does know: none of them is on the dev or the final side. Every name given here is wrong.
"""
import argparse
import collections
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code"), os.path.join(FT, "code3"), HERE]
import sources  # noqa: E402

draw = sources.load("ft9_draw", os.path.join(HERE, "draw.py"))
eight = sources.load("ft8_run", os.path.join(FT, "code8", "run.py"))
EACH = 30


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--wili", "--known", "--work", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    known = set(re.findall(r"\|\s*([a-z]{3})\s*\|", open(a.known, encoding="utf8").read()))
    known |= {draw.ALIAS[k] for k in known & set(draw.ALIAS)}
    with open(os.path.join(a.wili, "labels.csv"), encoding="utf8") as f:
        mine = {r["Label"] for r in csv.DictReader(f, delimiter=";") if {r["Label"], r["ISO 369-3"]} & known}
    texts = collections.defaultdict(set)
    for s in ("train", "test"):
        with open(os.path.join(a.wili, "x_%s.txt" % s), encoding="utf8") as X, open(os.path.join(a.wili, "y_%s.txt" % s), encoding="utf8") as Y:
            for x, y in zip(X, Y):
                if y.strip() in mine:
                    texts[y.strip()].add(x.strip())
    d = os.path.join(a.work, "outside")
    os.makedirs(d, exist_ok=True)
    paths, truth = [], []
    for y in sorted(texts):
        for t in sorted(texts[y], key=lambda t: draw.h("filetype9outside:" + t))[:EACH]:
            paths.append(os.path.join(d, "%05d.bin" % len(paths)))
            truth.append(y)
            with open(paths[-1], "wb") as f:
                f.write(t.encode())
    res = {"languages": len(texts), "texts": len(paths)}
    for b in range(1, eight.BUILDS + 1):
        said = [next((m[13:] for m in c if m.startswith("text/x-found-")), None) for c in eight.host.ask(os.path.join(a.work, "build%d" % b), paths)]
        n = collections.Counter("%s as %s" % p for p in zip(truth, said) if p[1])
        res["build %d" % b] = {"named": sum(n.values()), "most": n.most_common(12)}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
