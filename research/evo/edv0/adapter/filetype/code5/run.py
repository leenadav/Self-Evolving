#!/usr/bin/env python3
"""FILETYPE-5: does the engine keep getting better over four cycles? In each it sees new files without labels, marks 200 it doubts, gets the judge's answers for those
only, and corrects its rules. The rules after every cycle are tried on the same test files. Once.

  python3 run.py --before result.json --train DIR --sample DIR --module DIR --work DIR --out result.json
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
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code3"), os.path.join(FT, "code4"), HERE]
import loop  # noqa: E402
import rivals  # noqa: E402
import sources  # noqa: E402

import host  # noqa: E402
import run as ft1  # noqa: E402

two = sources.load("ft2_run", os.path.join(FT, "code", "run.py"))
four = sources.load("ft4_run", os.path.join(FT, "code4", "run.py"))
NAME = two.NAME
CYCLES, ROUNDS, STEP, RANDOM, KEEP = 4, 2, 100, 5, 0.03


def fit(a):
    return loop.correct(*a)


def near(a):
    return rivals.nearest(*a)


def outcome(better, further, far, order, extra, rand, beaten, wrong, base, recall, broken, floor, tail):
    """better, further, far, rand: 90% intervals of the drop in test mistakes after the last cycle, against before, against cycle 1 (all test files, those unlike any
    marked one), against random files. order: test mistakes after cycles 2 and 4. extra: interval of the drop from cycle 1 to 4, minus the same drop with random files."""
    if floor:
        return "UNDECIDABLE (dev, not counted): " + floor
    a = [] if better[0] > 0 else ["no clear drop against before"]
    a += [] if rand[0] > 0 else ["not clearly better than as many random files"]
    a += [] if beaten >= RANDOM - 1 else ["beats only %d of %d random draws" % (beaten, RANDOM)]
    a += [] if wrong <= two.MAX_ALL * base else ["wrong names %d of %d, over 2%%" % (wrong, base)]
    a += ["%s forgot too much" % f for f, (o, n, k) in recall.items() if n < o - KEEP * k]
    a += ["mimetype's own tests: " + broken] if broken else []
    b = "BUT NO CLEAR GAIN AFTER THE FIRST CYCLE"
    if further[0] > 0 and far[0] > 0 and order[1] <= order[0]:
        b = "AND KEEPS IMPROVING AFTER THE FIRST" + ("" if extra[0] > 0 else ", BUT NOT CLEARLY MORE THAN RANDOM LABELS ADD OVER THE SAME CYCLES")
    return "%s (dev, not counted). %s%s" % ("NO SOUND GAIN OVER %d CYCLES" % CYCLES if a else "BETTER AFTER %d CYCLES, %s" % (CYCLES, b), "Misses: " + "; ".join(a) + ". " if a else "", tail)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--before", "--train", "--sample", "--module", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    old = json.load(open(a.before))["formats"]
    old = {f: [[tuple((p, bytes.fromhex(s)) for p, s in c) for c in r] for r in old[f]["rules"]] for f in NAME}
    BR, BX = ft1.load(a.train)
    base = [(x, r["site"], r["y"]) for r, x in zip(BR, BX)]
    R, X = ft1.load(a.sample)
    path = lambda r: os.path.join(a.sample, "files", "%s.bin" % r["id"])  # noqa: E731
    dirs = {"original": host.build(a.work, "original", a.module, None)}
    plain = [c[0] == "text/plain" for c in host.ask(dirs["original"], [path(r) for r in R])]    # the rules are asked about these only
    pools = [[i for i, r in enumerate(R) if r["half"] == c and plain[i]] for c in range(1, CYCLES + 1)]
    T = [i for i, r in enumerate(R) if r["half"] == "test" and plain[i]]
    want = lambda y: y if y in NAME else None  # noqa: E731
    arms, log, pooled = {"before": old}, [], []
    with Pool(a.procs) as p:
        def learn(asked):
            return dict(zip(NAME, p.map(fit, [(old[f], f, base, asked) for f in NAME], 1)))
        rules, asked = old, []
        for c, P in enumerate(pools, 1):
            PX, ids, seen = [X[i] for i in P], [R[i]["id"] for i in P], []
            said = [four.answer(rules, x) for x in PX]
            for _ in range(ROUNDS):                                       # as loop.hunt, but starting from the last cycle's rules and keeping every earlier answer
                new = loop.most_doubted(rules, PX, ids, sorted(set(range(len(P))) - set(seen)), STEP)
                seen += new
                asked = asked + [(PX[i], R[P[i]]["site"], R[P[i]]["y"]) for i in new]       # the only labels the engine gets
                rules = learn(asked)
            miss = {i for i in range(len(P)) if said[i] != want(R[P[i]]["y"])}
            pooled.append({"files": len(P), "mistakes": len(miss), "marked": len(miss & set(seen)), "expected at random": len(seen) * len(miss) / len(P),
                           "expected with the same answers": four.expected(seen, said, miss)})
            log.append([ids[i] for i in seen])
            arms["cycle %d" % c] = rules
            print("cycle %d: %s" % (c, pooled[-1]), flush=True)
        n = ROUNDS * STEP
        for k in range(1, RANDOM + 1):
            asked = []
            for c, P in enumerate(pools, 1):
                asked = asked + [(X[i], R[i]["site"], R[i]["y"]) for i in random.Random("random%d-%d" % (k, c)).sample(P, n)]
                arms["random %d, cycle %d" % (k, c)] = learn(asked)
        rules, asked = old, []
        for c, P in enumerate(pools, 1):                                   # a simple way to doubt: the answer differs from the format of the most similar labelled file
            K = base + asked
            got = p.map(near, [([k[0] for k in K], [X[i] for i in P[j::16]]) for j in range(16)], 1)
            close = {i: got[j % 16][j // 16] for j, i in enumerate(P)}
            q = sorted(P, key=lambda i: (want(K[close[i][1]][2]) == four.answer(rules, X[i]), -close[i][0], R[i]["id"]))[:n]
            asked = asked + [(X[i], R[i]["site"], R[i]["y"]) for i in q]
            rules = arms["nearest file, cycle %d" % c] = learn(asked)
        labelled = [X[i] for i in range(len(R)) if R[i]["id"] in {x for v in log for x in v}]
        got = p.map(near, [(labelled, [X[i] for i in T[j::16]]) for j in range(16)], 1)
        copy = [got[j % 16][j // 16][0] >= .5 for j in range(len(T))]
    go = {}
    for k, v in arms.items():
        d = dirs[k] = host.build(a.work, k.replace(" ", "_").replace(",", ""), a.module, None, lambda root, v=v: two.install(root, v))
        go[k] = [next((f for f in NAME if NAME[f] in c), None) for c in host.ask(d, [path(R[i]) for i in T])]
    truth, sites = [want(R[i]["y"]) for i in T], [R[i]["group"] for i in T]
    bad = {k: [g != t for g, t in zip(v, truth)] for k, v in go.items()}
    rest, n = [i for i, t in enumerate(truth) if t is None], {f: truth.count(f) for f in NAME}
    res = {"arms": {}, "files": {}, "cycles": pooled, "picked": log, "test files": len(T)}
    for k, v in (("before", a.before), ("train rows", a.train + "/rows.json"), ("sample rows", a.sample + "/rows.json")):
        res["files"][k] = hashlib.sha256(open(v, "rb").read()).hexdigest()
    for k in arms:
        s = res["arms"][k] = {"mistakes": sum(bad[k]), "wrong_names": sum(bad[k][i] for i in rest), "others": len(rest), "of": n, "right": {f: sum(g == t == f for g, t in zip(go[k], truth)) for f in NAME},
                              "drop_ci90": ft1.boot(bad["before"], bad[k], sites), "wrong_on": collections.Counter(R[T[i]]["y"] for i in rest if bad[k][i])}
        print("%-22s test mistakes %3d of %d, wrong names on others %3d/%d, right %s, drop against before %s" % (k, s["mistakes"], len(T), s["wrong_names"], len(rest), s["right"], s["drop_ci90"]))
    print("of", n)
    rnd = {c: [sum(bad["random %d, cycle %d" % (k, c)][i] for k in range(1, RANDOM + 1)) / RANDOM for i in range(len(T))] for c in range(1, CYCLES + 1)}
    last, far = "cycle %d" % CYCLES, [i for i, c in enumerate(copy) if not c]
    ci = {"against cycle %d" % c: ft1.boot(bad["cycle %d" % c], bad[last], sites) for c in range(1, CYCLES)}
    ci.update({"against random": ft1.boot(rnd[CYCLES], bad[last], sites), "against nearest file": ft1.boot(bad["nearest file, " + last], bad[last], sites),
               "against cycle 1, test files unlike any labelled one": ft1.boot([bad["cycle 1"][i] for i in far], [bad[last][i] for i in far], [sites[i] for i in far])})
    gain = lambda a, b: [x - y for x, y in zip(a, b)]  # noqa: E731
    ci["against cycle 1, minus the same for random"] = ft1.boot(gain(bad["cycle 1"], bad[last]), gain(rnd[1], rnd[CYCLES]), sites)
    res["last_cycle_better_ci90"] = ci
    res["unlike any labelled file"] = {"files": len(far), "mistakes": {k: sum(bad[k][i] for i in far) for k in ["before"] + ["cycle %d" % c for c in range(1, CYCLES + 1)]}}
    print("last cycle better, 90% intervals", ci)
    print("test files unlike any file the engine had labelled", res["unlike any labelled file"])
    tests = {k: two.go_tests(dirs[k]) for k in ("original", last)}
    res["upstream_tests"] = tests
    print("upstream tests", tests)
    b, s = res["arms"]["before"], res["arms"][last]
    draws = [res["arms"]["random %d, %s" % (k, last)]["mistakes"] for k in range(1, RANDOM + 1)]
    floor = "fewer than 100 old mistakes in the test part" if b["mistakes"] < 100 else "a cycle has under 1,000 plain-text files" if min(map(len, pools)) < 1000 else (
        "a format has under 100 files in the test part" if min(n.values()) < 100 else "")
    line = lambda w: ", ".join(str(res["arms"][w + "cycle %d" % c]["mistakes"]) for c in range(1, CYCLES + 1))  # noqa: E731
    tail = ("Mistakes on %d test files: before %d; after each cycle of %d answers %s; with random files (mean of %d) %s, last from %d to %d; with the nearest-file choice %s. "
            "Marked of its mistakes in each pool: %s. The answers came from the judge, and the pools hold only files that pass their own parser.") % (
        len(T), b["mistakes"], ROUNDS * STEP, line(""), RANDOM, ", ".join("%.1f" % sum(rnd[c]) for c in rnd), min(draws), max(draws), line("nearest file, "),
        ", ".join("%d of %d" % (c["marked"], c["mistakes"]) for c in pooled))
    res["rules"] = {f: [[[(q, x.hex()) for q, x in c] for c in r] for r in arms[last][f]] for f in NAME}
    res["outcome"] = outcome(s["drop_ci90"], ci["against cycle 1"], ci["against cycle 1, test files unlike any labelled one"], (res["arms"]["cycle 2"]["mistakes"], s["mistakes"]),
                             ci["against cycle 1, minus the same for random"], ci["against random"], sum(x > s["mistakes"] for x in draws), s["wrong_names"], len(rest),
                             {f: (b["right"][f], s["right"][f], n[f]) for f in NAME}, ", ".join(sorted(set(tests[last]) - set(tests["original"]))), floor, tail)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
