#!/usr/bin/env python3
"""FILETYPE-4: does the engine find its own mistakes, and does correcting them help on other new files? Once.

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
sys.path[:0] = [FT, os.path.join(FT, "code3"), HERE]
import loop  # noqa: E402
import rivals  # noqa: E402
import sources  # noqa: E402

import host  # noqa: E402
import run as ft1  # noqa: E402
import strings  # noqa: E402

two = sources.load("ft2_run", os.path.join(FT, "code", "run.py"))
NAME = two.NAME
ROUNDS, STEP, RANDOM, MATCHED = 2, 100, 5, 3
MIN_LIFT, MIN_SAME, KEEP = 5, 3, 0.03
_D = {}


def answer(rules, x):
    """What the engine says: the first of the four formats whose voters accept, as in the Go program; else None."""
    return next((f for f in NAME if strings.vote(rules[f], x)), None)


def fit(a):
    """One arm, one format: correct the old rules with these pool files labelled."""
    arm, f, I = a
    old, base, X, own, lab = _D["d"]
    return arm, f, loop.correct(old[f], f, base, [(X[i], own[i], lab[i]) for i in I])


def matched(rng, I, said):
    """As many files as I, with the same engine answers as I, but otherwise random (files of I may recur)."""
    by, want = collections.defaultdict(list), collections.Counter(said[i] for i in I)
    for i, s in enumerate(said):
        by[s].append(i)
    return [i for s in sorted(want, key=str) for i in rng.sample(by[s], want[s])]


def near(a):
    """For each test file, is it at least half like one of these files?"""
    got, Z = a
    return [s >= .5 for s, _ in rivals.nearest(got, Z)]


def expected(I, said, miss):
    """Old mistakes expected among as many random files with the same engine answers as I (exact, no draws)."""
    n, bad, want = collections.Counter(said), collections.Counter(said[i] for i in miss), collections.Counter(said[i] for i in I)
    return sum(c * bad[s] / n[s] for s, c in want.items())


def outcome(found, fixed, rand, beaten, wrong, base, recall, broken, floor, tail):
    """found: (old mistakes among the picks, of how many in the pool, expected at random, expected at random with the same answers);
    fixed, rand: 90% intervals of the drop; beaten: random draws with more mistakes than the own picks; recall: {format: (before, after, n)}."""
    if floor:
        return "UNDECIDABLE (dev, not counted): " + floor
    lift = found[0] / found[2]
    a = [] if lift >= MIN_LIFT else ["marks only %.1f times as many mistakes as random picking" % lift]
    a += [] if found[0] >= MIN_SAME * found[3] else ["marks under %d times as many as random files with the same answers" % MIN_SAME]
    b = [] if fixed[0] > 0 else ["no clear drop in mistakes on the test half"]
    b += [] if rand[0] > 0 else ["not clearly better than correcting on random files"]
    b += [] if beaten >= RANDOM - 1 else ["beats only %d of %d random draws" % (beaten, RANDOM)]
    b += [] if wrong <= two.MAX_ALL * base else ["wrong names %d of %d, over 2%%" % (wrong, base)]
    b += ["%s forgot too much" % f for f, (o, n, k) in recall.items() if n < o - KEEP * k]
    b += ["mimetype's own tests: " + broken] if broken else []
    return "%s; %s (dev, not counted). The files it picked hold %d of its %d mistakes in the pool (%.0f%%); expected at random %.1f, among random files with the same answers %.1f. %s%s" % (
        "DOES NOT MARK ENOUGH OF ITS MISTAKES" if a else "MARKS A PART OF ITS MISTAKES", "CORRECTING ON THEM DOES NOT HELP ENOUGH" if b else "CORRECTING ON THEM HELPS", found[0], found[1], 100 * found[0] / found[1], *found[2:],
        "Misses: " + "; ".join(a + b) + ". " if a + b else "", tail)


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
    P = [i for i, r in enumerate(R) if r["half"] == "pool" and plain[i]]
    T = [i for i, r in enumerate(R) if r["half"] == "test" and plain[i]]
    PX, own, ids, lab = [X[i] for i in P], [R[i]["site"] for i in P], [R[i]["id"] for i in P], [R[i]["y"] for i in P]
    _D["d"] = (old, base, PX, own, lab)
    want = lambda y: y if y in NAME else None  # noqa: E731
    said = [answer(old, x) for x in PX]
    log = []

    def judge(i):
        log.append(i)
        return lab[i]
    with Pool(a.procs) as p:
        rules, picked = loop.hunt(old, base, PX, ids, own, judge, ROUNDS, STEP, lambda f, v: p.map(f, v, 1))
        assert log == picked and len(set(picked)) == ROUNDS * STEP
        fo = rivals.nearest([b[0] for b in base], PX)             # a simple way to doubt: the engine's answer against the nearest training file's format
        other = sorted(range(len(P)), key=lambda i: (want(base[fo[i][1]][2]) == said[i], -fo[i][0], ids[i]))[:len(picked)]
        picks = {"own picks": picked, "picks by nearest file": other}
        for n in range(RANDOM):
            picks["random %d" % (n + 1)] = random.Random("random%d" % n).sample(range(len(P)), len(picked))
        for n in range(MATCHED):
            picks["random, same answers %d" % (n + 1)] = matched(random.Random("matched%d" % n), picked, said)
        picks["whole pool labelled"] = list(range(len(P)))
        arms = collections.defaultdict(dict)
        arms["before"], arms["own picks"] = old, rules
        close = dict(zip(picks, p.map(near, [([PX[i] for i in I], [X[i] for i in T]) for I in picks.values()], 1)))
        for arm, f, v in p.imap_unordered(fit, [(k, f, I) for k, I in reversed(picks.items()) if k != "own picks" for f in NAME], 1):
            arms[arm][f] = v
    names = ["before"] + list(picks)
    go = {}
    for k in names:
        d = dirs[k] = host.build(a.work, k.replace(" ", "_").replace(",", ""), a.module, None, lambda root, k=k: two.install(root, arms[k]))
        got = host.ask(d, [path(R[i]) for i in T])
        go[k] = [next((f for f in NAME if NAME[f] in c), None) for c in got]
    truth, sites = [want(R[i]["y"]) for i in T], [R[i]["group"] for i in T]
    bad = {k: [g != t for g, t in zip(v, truth)] for k, v in go.items()}
    miss = {i for i in range(len(P)) if said[i] != want(lab[i])}
    res = {"arms": {}, "files": {}, "pool": {"files": len(P), "mistakes before": len(miss)}, "test": {"files": len(T), "of": collections.Counter(R[i]["y"] for i in T)}}
    for k, v in (("before", a.before), ("train rows", a.train + "/rows.json"), ("sample rows", a.sample + "/rows.json")):
        res["files"][k] = hashlib.sha256(open(v, "rb").read()).hexdigest()
    rest = [i for i, t in enumerate(truth) if t is None]
    n = {f: truth.count(f) for f in NAME}
    print("pool %d plain-text files, %d mistakes of the old rules; test %d files" % (len(P), len(miss), len(T)))
    for k in names:
        I = picks.get(k, [])
        s = res["arms"][k] = {"mistakes": sum(bad[k]), "wrong_names": sum(bad[k][i] for i in rest), "others": len(rest), "right": {f: sum(g == t == f for g, t in zip(go[k], truth)) for f in NAME}, "of": n,
                              "labels": len(I), "own_mistakes_among_them": len(miss & set(I)), "drop_ci90": ft1.boot(bad["before"], bad[k], sites),
                              "test_files_near_a_labelled_one": sum(close.get(k, [])), "mistakes_on_those": sum(b for b, c in zip(bad[k], close.get(k, [])) if c),
                              "old_mistakes_on_those": sum(b for b, c in zip(bad["before"], close.get(k, [])) if c),
                              "wrong_on": collections.Counter(R[T[i]]["y"] for i in rest if bad[k][i])}
        print("%-26s labels %4d, old mistakes among them %3d | test mistakes %3d, wrong names on others %3d/%d, right %s, drop %s | near a labelled file: %d files, mistakes %d to %d" % (
            k, s["labels"], s["own_mistakes_among_them"], s["mistakes"], s["wrong_names"], len(rest), s["right"], s["drop_ci90"],
            s["test_files_near_a_labelled_one"], s["old_mistakes_on_those"], s["mistakes_on_those"]))
    mean = lambda w: [sum(bad[k][i] for k in names if k.startswith(w)) / sum(k.startswith(w) for k in names) for i in range(len(T))]  # noqa: E731
    ci = {"random": ft1.boot(mean("random "), bad["own picks"], sites), "random, same answers": ft1.boot(mean("random, same answers "), bad["own picks"], sites),
          "picks by nearest file": ft1.boot(bad["picks by nearest file"], bad["own picks"], sites), "whole pool labelled": ft1.boot(bad["whole pool labelled"], bad["own picks"], sites)}
    far = [i for i in range(len(T)) if not any(close[k][i] for k in close if k == "own picks" or k.startswith("random "))]
    rnd = mean("random ")
    res["far"] = {"files": len(far), "before": sum(bad["before"][i] for i in far), "own picks": sum(bad["own picks"][i] for i in far), "random": sum(rnd[i] for i in far),
                  "better_than_random_ci90": ft1.boot([rnd[i] for i in far], [bad["own picks"][i] for i in far], [sites[i] for i in far])}
    print("test files not near any file labelled by own picks or random draws", res["far"])
    # mistakes doubt cannot reach: all voters of one format agree and no other format got a vote, or nobody voted
    blind = res["pool"]["mistakes doubt cannot see"] = sum(loop.doubt(old, PX[i]) == len(old["py"]) / 2 for i in miss)
    res["own_picks_better_than_ci90"] = ci
    res["picked"] = [{"id": ids[i], "is": lab[i], "old rules said": said[i], "round": 1 + j // STEP} for j, i in enumerate(picked)]
    res["rules"] = {f: [[[(q, s.hex()) for q, s in c] for c in r] for r in rules[f]] for f in NAME}
    tests = {k: two.go_tests(dirs[k]) for k in ("original", "own picks")}
    res["upstream_tests"] = tests
    b, s = res["arms"]["before"], res["arms"]["own picks"]
    draws = [res["arms"][k]["mistakes"] for k in names if k.startswith("random ")]
    m, simple = sum(draws) / RANDOM, res["arms"]["picks by nearest file"]
    m2 = sum(res["arms"][k]["mistakes"] for k in names if k.startswith("random, ")) / MATCHED
    floor = "fewer than 50 old mistakes in the pool or the test half" if min(len(miss), b["mistakes"]) < 50 else "a format has under 100 files in the test half" if min(n.values()) < 100 else ""
    tail = ("Mistakes on %d other new files: before %d, after its own picks %d, after as many random files %.1f (mean of %d, from %d to %d), random files with the same answers %.1f, picks by nearest file %d, whole pool of %d labelled %d. "
            "On the %d of them not like any labelled file: before %d, own picks %d, random %.1f. A simple method (nearest file) marks %d of the %d; %d of the %d had all votes alike, which doubt cannot see. "
            "The answers for the picked files came from the judge, and the pool holds only files that pass their own parser.") % (
        len(T), b["mistakes"], s["mistakes"], m, RANDOM, min(draws), max(draws), m2, simple["mistakes"], len(P), res["arms"]["whole pool labelled"]["mistakes"],
        *(res["far"][k] for k in ("files", "before", "own picks", "random")), simple["own_mistakes_among_them"], len(miss), blind, len(miss))
    res["outcome"] = outcome((s["own_mistakes_among_them"], len(miss), len(picked) * len(miss) / len(P), expected(picked, said, miss)), s["drop_ci90"], ci["random"],
                             sum(d > s["mistakes"] for d in draws), s["wrong_names"], len(rest),
                             {f: (b["right"][f], s["right"][f], n[f]) for f in NAME}, ", ".join(sorted(set(tests["own picks"]) - set(tests["original"]))), floor, tail)
    print("own picks better than, 90% intervals", ci)
    print("upstream tests", tests)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
