#!/usr/bin/env python3
"""Descriptive anatomy of the tasks still open after lib_replace_t (math lane, M12). Training probes only; the
holdout is not read. For each open task: how many training probes the unchanged engine gets wrong, split into
false positives (says a label, truth unknown), false negatives (truth a label, says unknown) and confusions
(label for label), and which truth labels the errors involve.

  python3 -B open_anatomy.py --pool DIR --open-from results/lib_replace_t.json --out results/open_anatomy.json
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import library as L  # noqa: E402

TA = L.TA


def anatomy(d):
    t = TA.task(d)
    fn = TA._classify(t.src)
    fp = fnn = conf = 0
    labs = collections.Counter()
    for m, lab in t.probes:
        g = fn(m)
        if g == lab:
            continue
        if lab == "unknown":
            fp += 1
            labs["said:" + g] += 1
        elif g == "unknown":
            fnn += 1
            labs["missed:" + lab] += 1
        else:
            conf += 1
            labs["%s->%s" % (lab, g)] += 1
    return {"n": len(t.probes), "wrong": fp + fnn + conf, "fp": fp, "fn": fnn, "conf": conf, "by": dict(labs)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    a = ap.parse_args()
    rows = {tid: anatomy(os.path.join(a.pool, tid))
            for tid, r in sorted(json.load(open(a.open_from))["tasks"].items()) if not r["all"]}
    for k, v in rows.items():
        print(k, json.dumps(v))
    json.dump(rows, open(a.out, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    sys.exit(main())
