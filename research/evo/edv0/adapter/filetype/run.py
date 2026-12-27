#!/usr/bin/env python3
"""FILETYPE-1: train once on the development sample, test once on files from sites the format was never trained on.

  python3 run.py --train DIR --test DIR --out result.json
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
MAX_SHUFFLED, MIN_FILES, MIN_SITES, MIN_SIB, DOC_MIN = 0.10, 40, 20, 60, 0.80
_D = {}


def load(d):
    R = json.load(open(os.path.join(d, "rows.json")))
    X = []
    for r in R:
        with open(os.path.join(d, "files", "%s.bin" % r["id"]), "rb") as f:
            X.append(f.read(HEAD))
    return R, X


def score(pred, Y, label, same):
    p = [h for h, y in zip(pred, Y) if y == label]
    n = [h for h, y in zip(pred, Y) if y != label]
    s = [h for h, y in zip(pred, Y) if y in SIB[label]]
    o = {"tp": sum(p), "n": len(p), "fp": sum(n), "neg": len(n), "sib_fp": sum(s), "sib": len(s)}
    o["fp_same_site"], o["neg_same_site"] = (sum(q for q, y, w in zip(z, Y, same) if y != label and w) for z in (pred, [1] * len(Y)))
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
        import bench                        # built from training rows only; test files are read by the finished rule
        from core import holds
        b = bench.FileBench([dict(r, msg=x, fold=0) for r, x in zip(R, X)])
        rule = bench.learn(b, b.U.all, label)
        return label, method, [any(all(holds(t, z, "file") for t in c) for c in rule) for z in Z], None
    if method == "nearest":
        f = simple.nearest_grams(X)
        return label, method, [f(z) for z in Z], None
    if method == "forest":
        return label, method, simple.forest(X, Y, list(SIB), Z), None
    f = simple.ALL[method](X, Y, [r["site"] for r in R], range(len(R)), label, SIB[label])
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


def verdict(label, s, shuffled, sites, rival, diff, ci):
    """The RULE's lines, in order. doc has its own two answers: it is a check of the pipeline, never a win."""
    if s["n"] < MIN_FILES or sites < MIN_SITES or (label != "doc" and s["sib"] < MIN_SIB):
        return "undecidable"
    if label == "doc":
        return "ok" if s["clean"] and s["tp"] >= DOC_MIN * s["n"] else "pipeline defect"
    if any(x["tp"] > MAX_SHUFFLED * x["n"] for x in shuffled):
        return "fails the shuffle bar"
    if not rival:
        return "no valid rival"
    better = diff >= MARGIN and ci[0] > 0
    if better and s["solved"]:
        return "WIN"
    return "better recall, but misses line 1" if better else "not better than simple methods"


def outcome(v, forest=""):
    if v["doc"] != "ok":
        return "INVALID RUN: doc is " + v["doc"]
    n = [f for f in ("ppt", "xml") if v[f] == "WIN"]
    what = "a new string-rule learner, added to the engine, beats the simple methods on "
    if len(n) == 2:
        return "BOTH: " + what + "ppt and xml (dev, not counted)" + forest
    return ("ONE: " + what + n[0] + " only" if n else "NONE") + " (dev, not counted). ppt: %s; xml: %s" % (v["ppt"], v["xml"]) + forest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--train", "--test", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    _D["d"] = (load(a.train), load(a.test))
    T = _D["d"][1][0]
    Y = [r["y"] for r in T]
    same = [bool(r.get("same_site")) for r in T]
    fs, said = ["ppt", "xml", "doc"], {}
    ms = ["engine_unchanged", "engine_new"] + ["shuffled%d" % i for i in range(1, 6)] + list(simple.ALL)
    rivals = list(simple.ALL) + ["memorise"]
    with Pool(4) as p:
        got = p.map(job, [("all", "forest"), ("all", "nearest")] + [(f, m) for m in ms for f in fs], chunksize=1)
    pred = {(f, m): h for f, m, h, _ in got}
    near, wood = pred.pop(("all", "nearest")), pred.pop(("all", "forest"))
    TY = [r["y"] for r in _D["d"][0][0]]
    for f in fs:
        pred[f, "memorise"] = [j > 0 and TY[i] == f for j, i in near]
        pred[f, "forest"] = wood[f]
    ms += ["memorise", "forest"]
    res = {"train_rows_sha256": hashlib.sha256(open(os.path.join(a.train, "rows.json"), "rb").read()).hexdigest(),
           "test_rows_sha256": hashlib.sha256(open(os.path.join(a.test, "rows.json"), "rb").read()).hexdigest(), "formats": {}}
    for f in fs:
        sc = {m: score(pred[f, m], Y, f, same) for m in ms}
        # the rival is allowed twice the false positives the engine is: this favours the simple method
        clean = [m for m in rivals if sc[m]["fp"] <= 2 * MAX_FP * sc[m]["neg"] and sc[m]["sib_fp"] <= 2 * MAX_SIB * sc[m]["sib"]]
        best = max(clean, key=lambda m: sc[m]["tp"], default=None)
        I = [i for i, y in enumerate(Y) if y == f]
        sites = [T[i]["site"] for i in I]
        new = [pred[f, "engine_new"][i] for i in I]
        bl = [pred[f, best][i] for i in I] if best else [False] * len(I)
        ci = boot(new, bl, sites)
        diff = (sum(new) - sum(bl)) / len(I)
        open_best = max(rivals, key=lambda m: sc[m]["tp"])
        wd = [pred[f, "forest"][i] for i in I]
        parts = {}
        for name, k in (("near copy of a training file", [near[i][0] >= 0.5 and TY[near[i][1]] == f for i in I]),
                        ("site with no training file", [bool(T[i].get("strict")) for i in I])):
            for want in (True, False):
                J = [q for q, w in enumerate(k) if w == want]
                parts["%s: %s" % (name, "yes" if want else "no")] = {"n": len(J), "engine": sum(new[q] for q in J),
                                                                     "rival": sum(bl[q] for q in J), "forest": sum(wd[q] for q in J)}
        said[f] = verdict(f, sc["engine_new"], [sc["shuffled%d" % i] for i in range(1, 6)], len(set(sites)), bool(best), diff, ci)
        res["formats"][f] = {"scores": sc, "sites": len(set(sites)), "best_simple": best, "best_simple_any_fp": open_best, "diff": diff,
                             "diff_ci90": ci, "parts": parts,
                             "forest_diff": (sum(new) - sum(wd)) / len(I), "forest_diff_ci90": boot(new, wd, sites), "verdict": said[f],
                             "rules": next(r for g, m, _, r in got if (g, m) == (f, "engine_new"))}
        print("%s: %s | sites %d | rival %s, diff %.3f CI90 [%.3f, %.3f] | widest simple method at any FP: %s" % (
            f, said[f], len(set(sites)), best, diff, ci[0], ci[1], open_best))
        print("   engine minus forest %.3f CI90 [%.3f, %.3f]" % ((res["formats"][f]["forest_diff"],) + tuple(res["formats"][f]["forest_diff_ci90"])))
        for k, v in parts.items():
            print("   %-34s of %3d: engine %d, rival %d, forest %d" % (k, v["n"], v["engine"], v["rival"], v["forest"]))
        for m in ms:
            s = sc[m]
            print("   %-17s recall %3d/%d  FP %3d/%d  sibling %d/%d  same-site FP %d/%d %s" % (m, s["tp"], s["n"], s["fp"], s["neg"], s["sib_fp"], s["sib"],
                                                                        s["fp_same_site"], s["neg_same_site"],
                                                                        "SOLVED" if s["solved"] else ""))
    res["outcome"] = outcome(said, ". A generic classifier (random forest) on the same bytes: " + "; ".join(
        "%s %d/%d FP %d, engine %d/%d FP %d" % ((f,) + tuple(res["formats"][f]["scores"][m][k] for m in ("forest", "engine_new")
                                                             for k in ("tp", "n", "fp"))) for f in ("ppt", "xml")))
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
