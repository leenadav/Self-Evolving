#!/usr/bin/env python3
"""FILETYPE-3: does repairing and retraining its rules on its mistakes and on new formats leave fewer wrong names and lose nothing? The rules BEFORE (FILETYPE-2's, frozen) and AFTER (corrected by the engine from
labelled files that include its mistakes and formats new to it: repair.py) are put in two isolated copies of mimetype and asked about the same new files, once.

  python3 run.py --before result.json --train DIR --mistakes ids.json --test DIR --module DIR --work DIR --out result.json
"""
import argparse
import collections
import hashlib
import json
import os
import random
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]             # FILETYPE-1's modules first: "run" below is filetype/run.py, not this file
import repair  # noqa: E402
import rivals  # noqa: E402
import sources  # noqa: E402

import host  # noqa: E402
import run as ft1  # noqa: E402
import strings  # noqa: E402

two = sources.load("ft2_run", os.path.join(os.path.dirname(HERE), "code", "run.py"))
NAME = two.NAME
ARMS = ["before", "after", "learned afresh only", "repaired only", "without mistakes"]
KEEP, MAX_UNKNOWN, MIN_UNKNOWN = 0.03, 0.05, 100
_D = {}


def job(a):
    label, m = a
    R, X, Z, skip, old = _D["d"]
    if m == "nearest":
        return a, rivals.nearest(X, Z)
    if m == "forest":
        return a, rivals.forest(X, [r["y"] for r in R], list(NAME), Z)
    rows = [i for i, r in enumerate(R) if m != "without mistakes" or r["id"] not in skip]
    Y = [R[i]["y"] for i in rows]
    if m.startswith("shuffled"):
        random.Random(int(m[8:])).shuffle(Y)
    pos = sum(1 << i for i, y in enumerate(Y) if y == label)
    v = repair.correct(old[label], [X[i] for i in rows], [R[i]["site"] for i in rows], pos, ((1 << len(rows)) - 1) & ~pos)
    return a, {"after": v, "repaired only": v[:len(v) // 2], "learned afresh only": v[len(v) // 2:]}


def vote(v, Z):
    return [strings.vote(v, z) for z in Z]


def drop(a, b, owners, reps=2000):
    """90% interval of (rate of a) - (rate of b) over the same files, resampling owners."""
    return ft1.boot(a, b, owners, reps)


def outcome(said, wrong, base, ci, recall, broken, unknown, afresh, tail):
    """said: FILETYPE-2 verdicts of the new rules; wrong: (before, after) wrong names on base files; recall: {format: (before, after, n)};
    unknown: (before, after, n) on formats never trained on, then the same without close relatives of trained formats; afresh: interval of (learned afresh only) - after."""
    miss = ["%s %s" % (f, v) for f, v in said.items() if v != "ADDED"]
    miss += [] if wrong[1] <= two.MAX_ALL * base else ["wrong names %d of %d, over 2%%" % (wrong[1], base)]
    miss += [] if ci[0] > 0 else ["no clear drop in wrong names"]
    miss += ["%s forgot too much" % f for f, (b, a, n) in recall.items() if a < b - KEEP * n]
    miss += ["mimetype's own tests: " + broken] if broken else []
    lim = ["undecidable" if n < MIN_UNKNOWN else "met" if a <= MAX_UNKNOWN * n else "not met" for _, a, n in unknown]
    return ("%s (dev, not counted; retrained on 5,903 labelled files, 700 of them new negatives, half the voters learned afresh): wrong names on %d other plain-text files %d before, %d after%s. "
            "The corrected rules make %s. Formats never trained on: %d before, %d after of %d (limit 5%%: %s); without close relatives of trained formats %d before, %d after of %d (%s). "
            "A pass is about formats of the kinds it was taught. %s" % (
                "NOT CORRECTED" if miss else "CORRECTED", base, wrong[0], wrong[1], "; misses: " + "; ".join(miss) if miss else "",
                "fewer wrong names than learning afresh on the same files" if afresh[0] > 0 else "no fewer wrong names than learning afresh on the same files (no better than re-learning)",
                *unknown[0], lim[0], *unknown[1], lim[1], tail))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--before", "--train", "--mistakes", "--test", "--module", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=3)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    (R, X), (T, Z) = ft1.load(a.train), ft1.load(a.test)
    was = json.load(open(a.before))["formats"]
    was = {f: [[tuple((p, bytes.fromhex(s)) for p, s in c) for c in r] for r in was[f]["rules"]] for f in NAME}
    _D["d"] = (R, X, Z, set(json.load(open(a.mistakes))), was)
    Y = [r["y"] for r in T]
    todo = [("all", "nearest"), ("all", "forest")] + [(f, m) for m in ["after", "without mistakes"] + ["shuffled%d" % i for i in range(1, 6)] for f in NAME]
    with Pool(a.procs) as p:
        got = dict(p.imap_unordered(job, todo))
    rules = {k: {f: got[f, "after"][k] for f in NAME} for k in ("after", "learned afresh only", "repaired only")}
    rules.update({"before": was, "without mistakes": {f: got[f, "without mistakes"]["after"] for f in NAME}})
    fs = [os.path.join(a.test, "files", "%s.bin" % r["id"]) for r in T]
    d = {k: host.build(a.work, k.replace(" ", "_"), a.module, None, k != "original" and (lambda root, k=k: two.install(root, rules[k]))) for k in ["original"] + ARMS}
    A = {k: host.ask(v, fs) for k, v in d.items()}
    text = [c[0] == "text/plain" for c in A["original"]]
    main_ = [r["part"] == "main" for r in T]
    res, said, recall = {"formats": {}, "files": {}}, {}, {}
    for k, v in (("before", a.before), ("train rows", a.train + "/rows.json"), ("mistakes", a.mistakes), ("test rows", a.test + "/rows.json")):
        res["files"][k] = hashlib.sha256(open(v, "rb").read()).hexdigest()
    near = got["all", "nearest"]
    for f in NAME:
        P = {k: [NAME[f] in c for c in A[k]] for k in A}
        P["nearest neighbour"] = [s > 0 and R[i]["y"] == f for s, i in near]
        P["random forest"] = got["all", "forest"][f]
        S = {k: {i: vote(got[f, "shuffled%d" % i][k], Z) for i in range(1, 6)} for k in ("after", "learned afresh only", "repaired only")}
        P.update({"shuffled%d" % i: p for i, p in S["after"].items()})
        I = [i for i, y in enumerate(Y) if y == f and main_[i]]
        plain = [i for i in range(len(T)) if text[i] and main_[i] and Y[i] != f]
        conf = [i for i in plain if Y[i] in two.CONFUSE[f]]
        sc = {k: {"tp": sum(bool(p[i]) for i in I), "n": len(I), "fp_plain": sum(bool(p[i]) for i in plain), "neg_plain": len(plain),
                  "confused": sum(bool(p[i]) for i in conf), "confusers": len(conf)} for k, p in P.items()}
        owners = [T[i]["site"] for i in I]
        said[f] = two.verdict(sc["after"], sc["original"], [sc["shuffled%d" % i] for i in range(1, 6)], len(set(owners)))
        halves = {k: two.verdict(sc[k], sc["original"], [{"tp": sum(p[i] for i in I), "n": len(I)} for p in S[k].values()], len(set(owners))) for k in ("learned afresh only", "repaired only")}
        recall[f] = (sc["before"]["tp"], sc["after"]["tp"], len(I))
        far = [i for i in I if not (near[i][0] >= 0.5 and R[near[i][1]]["y"] == f)]
        res["formats"][f] = {"verdict": said[f], "verdict_of_halves": halves, "owners": len(set(owners)), "scores": sc, "after_minus_before": ft1.boot([P["after"][i] for i in I], [P["before"][i] for i in I], owners) if I else None,
                             "not_near_training": [sum(P["after"][i] for i in far), len(far)], "rules": [[[(p, s.hex()) for p, s in c] for c in r] for r in rules["after"][f]]}
        print("%s: %s | halves by the same bars %s | owners %d | recall after minus before, 90%% interval %s | not near a training file %s" % (
            f, said[f], halves, len(set(owners)), res["formats"][f]["after_minus_before"], res["formats"][f]["not_near_training"]))
        for k, s in sc.items():
            print("   %-18s %3d/%d  wrong on plain text %d/%d  on confusers %d/%d" % (k, s["tp"], s["n"], s["fp_plain"], s["neg_plain"], s["confused"], s["confusers"]))
    bad = {k: [c[0] != o[0] for c, o in zip(A[k], A["original"])] for k in ARMS}
    bad["nearest neighbour"] = [s > 0 and R[i]["y"] in NAME for s, i in near]
    bad["random forest"] = [any(got["all", "forest"][f][i] for f in NAME) for i in range(len(T))]
    groups = {"main": [i for i in range(len(T)) if main_[i]], "new formats, shown in training": [i for i in range(len(T)) if not main_[i] and not T[i]["unseen"]],
              "formats never trained on": [i for i in range(len(T)) if T[i]["unseen"]],
              "formats never trained on, main part": [i for i in range(len(T)) if T[i]["unseen"] and main_[i]],
              "formats never trained on, extra sources": [i for i in range(len(T)) if T[i]["unseen"] and not main_[i]],
              "formats never trained on, no close relative trained on": [i for i in range(len(T)) if T[i]["unseen"] and Y[i] not in sources.RELATED],
              "GovDocs files of a site in training": [i for i in range(len(T)) if T[i]["src"] == "gov" and T[i]["site"] in {r["site"] for r in R}],
              "GovDocs files of other sites": [i for i in range(len(T)) if T[i]["src"] == "gov" and T[i]["site"] not in {r["site"] for r in R}]}
    res["wrong_names"] = {}
    for g, I in groups.items():
        I = [i for i in I if text[i] and Y[i] not in NAME]
        o = [T[i]["site"] for i in I]
        w = {k: sum(b[i] for i in I) for k, b in bad.items()}
        res["wrong_names"][g] = {"files": len(I), "wrong": w, "drop_ci90": drop([bad["before"][i] for i in I], [bad["after"][i] for i in I], o) if I else [0, 0],
                                 "after_better_than_ci90": {k: drop([bad[k][i] for i in I], [bad["after"][i] for i in I], o) if I else [0, 0] for k in ARMS[2:]},
                                 "by_format": {k: collections.Counter(Y[i] for i in I if bad[k][i]) for k in ARMS},
                                 "of": collections.Counter(Y[i] for i in I)}
        print("wrong names on %s:" % g, res["wrong_names"][g])
    tests = {k: two.go_tests(d[k]) for k in ("original", "after")}
    res["upstream_tests"] = tests
    m = res["wrong_names"]["main"]
    u = [res["wrong_names"][g] for g in ("formats never trained on", "formats never trained on, no close relative trained on")]
    tail = "; ".join("%s %d wrong, correct %s" % (k, m["wrong"][k], " ".join("%s %d/%d" % (f, res["formats"][f]["scores"][k]["tp"], recall[f][2]) for f in NAME))
                     for k in ARMS + ["nearest neighbour", "random forest"])
    res["outcome"] = outcome(said, (m["wrong"]["before"], m["wrong"]["after"]), m["files"], m["drop_ci90"], recall, ", ".join(sorted(set(tests["after"]) - set(tests["original"]))),
                             [(w["wrong"]["before"], w["wrong"]["after"], w["files"]) for w in u], m["after_better_than_ci90"]["learned afresh only"], "All arms: " + tail)
    print("upstream tests", tests)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
