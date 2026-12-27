#!/usr/bin/env python3
"""FILETYPE-1: train once on the development sample, test once on files from sites the format was never trained on.

  python3 run.py --train DIR --test DIR --out result.json [--formats ppt,xml,doc]
A DIR holds rows.json ([{id, y, site}]) and files/<id>.bin. Prints and writes counts only.
"""
import argparse
import hashlib
import json
import os
import random
from multiprocessing import Pool

import simple
import strings

HEAD = 4096
SIB = {"doc": ("xls", "ppt"), "ppt": ("doc", "xls"), "xml": ("kml", "html")}
MAX_FP, MAX_SIB, MIN_REC, MARGIN = 0.02, 0.05, 0.90, 0.05
_D = {}


def load(d):
    R = json.load(open(os.path.join(d, "rows.json")))
    X = []
    for r in R:
        with open(os.path.join(d, "files", "%s.bin" % r["id"]), "rb") as f:
            X.append(f.read(HEAD))
    return R, X


def score(pred, Y, label):
    p = [h for h, y in zip(pred, Y) if y == label]
    n = [h for h, y in zip(pred, Y) if y != label]
    s = [h for h, y in zip(pred, Y) if y in SIB[label]]
    o = {"tp": sum(p), "n": len(p), "fp": sum(n), "neg": len(n), "sib_fp": sum(s), "sib": len(s)}
    o["clean"] = o["fp"] <= MAX_FP * o["neg"] and o["sib_fp"] <= MAX_SIB * o["sib"]
    o["solved"] = o["clean"] and o["tp"] >= MIN_REC * o["n"]
    return o


def learned(label, permute=None):
    (R, X), _ = _D["d"]
    ys = [r["y"] for r in R]
    if permute is not None:
        random.Random(permute).shuffle(ys)
    pos = sum(1 << i for i, y in enumerate(ys) if y == label)
    return strings.learn_vote(X, [r["site"] for r in R], pos, ((1 << len(R)) - 1) & ~pos)


def job(a):
    label, method = a
    (R, X), (_, Z) = _D["d"]
    Y = [r["y"] for r in R]
    if method == "engine_new" or method.startswith("shuffled"):
        rules = learned(label, int(method[8:]) if method != "engine_new" else None)
        return label, method, [strings.vote(rules, z) for z in Z], [[[(p, s.hex()) for p, s in c] for c in r] for r in rules]
    if method == "engine_unchanged":
        import bench
        T = _D["d"][1][0]
        b = bench.FileBench([dict(r, msg=x, fold=0) for r, x in zip(R, X)] + [dict(r, msg=z, fold=1) for r, z in zip(T, Z)])
        rule = bench.learn(b, (1 << len(R)) - 1, label)
        m = b.U.rule_mask(rule) if rule else 0
        return label, method, [bool(m >> (len(R) + i) & 1) for i in range(len(Z))], None
    f = simple.ALL[method](X, Y, range(len(R)), label, SIB[label])
    return label, method, [f(z) for z in Z], None


def boot(a, b, sites, reps=2000):
    """90% interval of recall(a) - recall(b), resampling whole sites."""
    by = {}
    for x, y, s in zip(a, b, sites):
        t = by.setdefault(s, [0, 0])
        t[0] += x - y
        t[1] += 1
    v, r, out = [by[s] for s in sorted(by)], random.Random(20261227), []
    for _ in range(reps):
        g = [v[r.randrange(len(v))] for _ in v]
        out.append(sum(x for x, _ in g) / sum(n for _, n in g))
    out.sort()
    return [out[int(0.05 * reps)], out[int(0.95 * reps)]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--test", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--formats", default="ppt,xml,doc")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    _D["d"] = (load(a.train), load(a.test))
    T = _D["d"][1][0]
    Y = [r["y"] for r in T]
    fs = a.formats.split(",")
    ms = ["engine_unchanged", "engine_new"] + ["shuffled%d" % i for i in range(1, 6)] + list(simple.ALL)
    with Pool(4) as p:
        got = p.map(job, [(f, m) for m in ms for f in fs], chunksize=1)
    pred = {(f, m): h for f, m, h, _ in got}
    res = {"train_rows_sha256": hashlib.sha256(open(os.path.join(a.train, "rows.json"), "rb").read()).hexdigest(),
           "test_rows_sha256": hashlib.sha256(open(os.path.join(a.test, "rows.json"), "rb").read()).hexdigest(), "formats": {}}
    for f in fs:
        sc = {m: score(pred[f, m], Y, f) for m in ms}
        # the rival is allowed twice the false positives the engine is: this favours the simple method
        clean = [m for m in simple.ALL if sc[m]["fp"] <= 2 * MAX_FP * sc[m]["neg"] and sc[m]["sib_fp"] <= 2 * MAX_SIB * sc[m]["sib"]]
        best = max(clean, key=lambda m: sc[m]["tp"], default=None)
        I = [i for i, y in enumerate(Y) if y == f]
        sites = [T[i]["site"] for i in I]
        new = [pred[f, "engine_new"][i] for i in I]
        bl = [pred[f, best][i] for i in I] if best else [False] * len(I)
        ci = boot(new, bl, sites)
        diff = (sum(new) - sum(bl)) / len(I)
        res["formats"][f] = {"scores": sc, "sites": len(set(sites)), "best_simple": best, "diff": diff, "diff_ci90": ci,
                             "wins": sc["engine_new"]["solved"] and diff >= MARGIN and ci[0] > 0,
                             "rules": next(r for g, m, _, r in got if (g, m) == (f, "engine_new"))}
        print(f, "sites", len(set(sites)), "best simple:", best, "diff %.3f CI90 [%.3f, %.3f]" % (diff, ci[0], ci[1]),
              "WIN" if res["formats"][f]["wins"] else "no win")
        for m in ms:
            s = sc[m]
            print("   %-17s recall %3d/%d  FP %3d/%d  sibling %d/%d %s" % (m, s["tp"], s["n"], s["fp"], s["neg"], s["sib_fp"], s["sib"],
                                                                        "SOLVED" if s["solved"] else ""))
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
