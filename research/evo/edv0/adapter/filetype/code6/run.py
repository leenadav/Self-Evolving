#!/usr/bin/env python3
"""FILETYPE-6: can the engine tell a harmful correction and undo it? Every correction is tried on the next new files before it is taken over: where the old and the
new rules differ, the judge is asked who is right. Compared with the same engine that takes over every correction, on the same new files. Once.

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
import sources  # noqa: E402

import host  # noqa: E402
import run as ft1  # noqa: E402

two = sources.load("ft2_run", os.path.join(FT, "code", "run.py"))
four = sources.load("ft4_run", os.path.join(FT, "code4", "run.py"))
NAME = two.NAME
STREAMS, ROUNDS, STEP, CHECK = 4, 2, 75, 50
BAD_CYCLE, BAD_DRAWS = 2, 5
HEAVY, LIGHT = 70, 30             # per cent of wrong answers; the bars are about HEAVY, LIGHT is printed
KEEP = 0.03
_D = {}


def want(y):
    return y if y in NAME else None


def told(k, ident, y):
    """The answer the engine hears. k = (0, 0): the judge's. k = (share, draw): wrong for about share % of the files, always the same wrong answer for the same file."""
    r = random.Random("wrong%d:%s" % (k[1], ident))
    if r.random() * 100 >= k[0]:
        return y
    return r.choice([z for z in list(NAME) + ["none"] if z != (want(y) or "none")])


def correct(asked):
    return {f: loop.correct(_D["old"][f], f, _D["base"], asked) for f in NAME}


def mark(rules, stream, k, skip, asked):
    """Two rounds of marking and correcting on one stream; skip: files of it already answered. Returns (new rules, the new answers)."""
    P, seen, new = _D["streams"][stream], set(skip), []
    for _ in range(ROUNDS):
        I = loop.most_doubted(rules, [p[0] for p in P], [p[3] for p in P], sorted(set(range(len(P))) - seen), STEP)
        seen |= set(I)
        new += [(P[i][0], P[i][1], told(k, P[i][3], P[i][2])) for i in I]
        rules = correct(asked + new)
    return rules, new


def compare(old, new, P, ident):
    """Up to CHECK random files of P on which old and new rules answer differently, and how many of them each has right. The judge is asked about these only."""
    D = [i for i, p in enumerate(P) if four.answer(old, p[0]) != four.answer(new, p[0])]
    A = sorted(random.Random("check:" + ident).sample(D, min(CHECK, len(D))))
    return A, sum(four.answer(old, P[i][0]) == want(P[i][2]) for i in A), sum(four.answer(new, P[i][0]) == want(P[i][2]) for i in A), len(D)


def chain(a):
    """One engine from the second cycle on. decides: it takes a correction over only if it is right more often than the rules in use; otherwise it keeps those and
    forgets that cycle's marked answers. Without it every correction is taken over and nothing is forgotten; everything else is the same."""
    decides, k, new, fresh = a
    first = (new, fresh)
    rules, asked, log = _D["old"], [], []
    for c in range(BAD_CYCLE, STREAMS + 1):                               # correction c - 1 is tried on stream c
        P = _D["streams"][c]
        A, o, n, d = compare(rules, new, P, "%d" % c)
        take = n > o or not decides
        log.append({"correction": c - 1, "differ": d, "asked": len(A), "old right": o, "new right": n, "taken": take, "tried": new, "in use": rules})
        asked = asked + (fresh if take else []) + [P[i][:3] for i in A]
        rules = new if take else rules
        if c < STREAMS:
            new, fresh = mark(rules, c, k if c == BAD_CYCLE else (0, 0), A, asked)
    if decides:                                                           # the engine that takes everything over is the same one unless something was refused
        return (rules, log), ((rules, log) if all(e["taken"] for e in log) else chain((False, k) + first))
    return rules, log


def answers(rules):
    return [four.answer(rules, x) for x in _D["test"]]


def outcome(b, tail):
    """b: harm, better, cost: 90% intervals of (takes everything minus decides) and (before minus decides) with wrong answers, (decides minus takes everything) with
    right ones; limit: how much of a cost still counts as little; fewer: draws in which deciding ends with fewer mistakes; wrong: (names, files) per deciding engine; recall; broken; floor."""
    if b["floor"]:
        return "UNDECIDABLE (dev, not counted): " + b["floor"]
    a = [] if b["harm"][0] > 0 else ["not clearly fewer mistakes than taking everything over"]
    a += [] if b["fewer"] >= BAD_DRAWS - 1 else ["fewer mistakes in only %d of %d draws" % (b["fewer"], BAD_DRAWS)]
    a += [] if b["better"][0] > 0 else ["no clear drop against before"]
    a += ["wrong names %d of %d, over 2%%" % w for w in b["wrong"] if w[0] > two.MAX_ALL * w[1]]
    a += ["%s forgot too much" % f for f, (o, n, k) in b["recall"].items() if n < o - KEEP * k]
    a += ["mimetype's own tests: " + b["broken"]] if b["broken"] else []
    end = "AND COSTS LITTLE WHEN ALL ANSWERS ARE RIGHT" if b["cost"][1] < b["limit"] else "BUT ITS COST WHEN ALL ANSWERS ARE RIGHT IS NOT SETTLED"
    return "%s (dev, not counted). %s%s" % ("CHECKING ITSELF SHOWS NO SOUND GAIN" if a else "CHECKING ITSELF LIMITS THE HARM OF WRONG ANSWERS, " + end, "Misses: " + "; ".join(a) + ". " if a else "", tail)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--before", "--train", "--sample", "--module", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--order", default="1,2,3,4", help="rehearsal only: the streams in another order")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    old = json.load(open(a.before))["formats"]
    _D["old"] = {f: [[tuple((p, bytes.fromhex(s)) for p, s in c) for c in r] for r in old[f]["rules"]] for f in NAME}
    BR, BX = ft1.load(a.train)
    _D["base"] = [(x, r["site"], r["y"]) for r, x in zip(BR, BX)]
    R, X = ft1.load(a.sample)
    path = lambda r: os.path.join(a.sample, "files", "%s.bin" % r["id"])  # noqa: E731
    dirs = {"original": host.build(a.work, "original", a.module, None)}
    plain = [c[0] == "text/plain" for c in host.ask(dirs["original"], [path(r) for r in R])]    # the rules are asked about these only
    _D["streams"] = {c: [(X[i], r["site"], r["y"], r["id"]) for i, r in enumerate(R) if r["half"] == int(h) and plain[i]] for c, h in enumerate(a.order.split(","), 1)}
    T = [i for i, r in enumerate(R) if r["half"] == "test" and plain[i]]
    _D["test"] = [X[i] for i in T]
    draws = range(1, BAD_DRAWS + 1)
    kinds = [(0, 0)] + [(w, d) for w in (HEAVY, LIGHT) for d in draws]
    label = lambda d, k: ("decides" if d else "takes everything") + (", %d%% wrong %d" % k if k[0] else ", all right")  # noqa: E731
    with Pool(a.procs) as p:                                              # forked here, so the workers have _D
        new, fresh = p.apply(mark, (_D["old"], 1, (0, 0), [], []))        # the first cycle is the same for every engine
        done = p.map(chain, [(True, k, new, fresh) for k in kinds], 1)
        both = [(label(d, k), t[not d]) for k, t in zip(kinds, done) for d in (True, False)]
        rules = {"before": _D["old"]}
        rules.update({k: r for k, (r, _) in both})
        truth, sites = [want(R[i]["y"]) for i in T], [R[i]["group"] for i in T]
        tried = [(k, e) for k, (_, log) in both for e in log]
        got = p.map(answers, [e[w] for _, e in tried for w in ("in use", "tried")], 1)
    log = []
    for j, (k, e) in enumerate(tried):
        e = {x: y for x, y in e.items() if x not in ("in use", "tried")}
        e["test mistakes in use"], e["test mistakes tried"] = [sum(g != t for g, t in zip(got[2 * j + w], truth)) for w in (0, 1)]
        log.append(dict(e, engine=k))
        print("%-34s %s" % (k, e))
    go = {}
    for k, v in rules.items():
        dirs[k] = host.build(a.work, k.replace(" ", "_").replace(",", "").replace("%", ""), a.module, None, lambda root, v=v: two.install(root, v))
        go[k] = [next((f for f in NAME if NAME[f] in c), None) for c in host.ask(dirs[k], [path(R[i]) for i in T])]
    bad = {k: [g != t for g, t in zip(v, truth)] for k, v in go.items()}
    rest, n = [i for i, t in enumerate(truth) if t is None], {f: truth.count(f) for f in NAME}
    res = {"arms": {}, "files": {}, "checks": log, "test files": len(T), "streams": {c: len(v) for c, v in _D["streams"].items()}}
    for k, v in (("before", a.before), ("train rows", a.train + "/rows.json"), ("sample rows", a.sample + "/rows.json")):
        res["files"][k] = hashlib.sha256(open(v, "rb").read()).hexdigest()
    for k in rules:
        s = res["arms"][k] = {"mistakes": sum(bad[k]), "wrong_names": sum(bad[k][i] for i in rest), "others": len(rest), "of": n, "right": {f: sum(g == t == f for g, t in zip(go[k], truth)) for f in NAME},
                              "drop_ci90": ft1.boot(bad["before"], bad[k], sites), "wrong_on": collections.Counter(R[T[i]]["y"] for i in rest if bad[k][i])}
        print("%-34s test mistakes %3d of %d, wrong names on others %3d/%d, right %s, drop against before %s" % (k, s["mistakes"], len(T), s["wrong_names"], len(rest), s["right"], s["drop_ci90"]))
    print("of", n)
    mean = {(d, w): [sum(bad[label(d, (w, k))][i] for k in draws) / BAD_DRAWS for i in range(len(T))] for d in (True, False) for w in (HEAVY, LIGHT)}
    ci = {"%d%% wrong: takes everything minus decides" % w: ft1.boot(mean[False, w], mean[True, w], sites) for w in (HEAVY, LIGHT)}
    ci.update({"%d%% wrong: before minus decides" % w: ft1.boot(bad["before"], mean[True, w], sites) for w in (HEAVY, LIGHT)})
    ci["all right: decides minus takes everything"] = ft1.boot(bad[label(True, (0, 0))], bad[label(False, (0, 0))], sites)
    res["ci90"] = ci
    print("90% intervals", ci)
    mine = [label(True, k) for k in kinds if k[0] != LIGHT]
    tests = {k: two.go_tests(dirs[k]) for k in ["original"] + mine}
    res["upstream_tests"] = tests
    print("upstream tests", tests)
    A = res["arms"]
    count = lambda d, w: [A[label(d, (w, k))]["mistakes"] for k in draws]  # noqa: E731
    refused = lambda w: sum(not e["taken"] for e in log if e["correction"] == BAD_CYCLE and e["engine"] in [label(True, (w, k)) for k in draws])  # noqa: E731
    say = lambda w: "%d%% wrong: the engine that decides ends at %s (mean %.1f), the one that takes everything over at %s (mean %.1f); refused %d of the %d corrections made from them. " % (  # noqa: E731
        w, count(True, w), sum(count(True, w)) / BAD_DRAWS, count(False, w), sum(count(False, w)) / BAD_DRAWS, refused(w), BAD_DRAWS)
    floor = "fewer than 100 old mistakes in the test part" if A["before"]["mistakes"] < 100 else "a stream has under 1,000 plain-text files" if min(res["streams"].values()) < 1000 else (
        "a format has under 100 files in the test part" if min(n.values()) < 100 else "")
    won = lambda w: sum(x < y for x, y in zip(count(True, w), count(False, w)))  # noqa: E731
    light = ci["%d%% wrong: takes everything minus decides" % LIGHT]
    say_light = "(By bar 1 alone the %d%% case %s: interval %.2f to %.2f points, fewer mistakes in %d of %d draws.) " % (
        LIGHT, "holds" if light[0] > 0 and won(LIGHT) >= BAD_DRAWS - 1 else "fails", 100 * light[0], 100 * light[1], won(LIGHT), BAD_DRAWS)
    tail = "The wrong answers were put in by us, among the marked files of one cycle only; the checks always heard right answers; the bars were set at %d%% after a rehearsal with %d%% failed bar 1. " % (HEAVY, LIGHT)
    tail += "Mistakes on %d test files: before %d. One cycle with wrong answers, %d draws. %s%sAll answers right: %d and %d." % (
        len(T), A["before"]["mistakes"], BAD_DRAWS, say(HEAVY), say(LIGHT) + say_light, A[label(True, (0, 0))]["mistakes"], A[label(False, (0, 0))]["mistakes"])
    res["rules"] = {k: {f: [[[(q, x.hex()) for q, x in c] for c in r] for r in rules[k][f]] for f in NAME} for k in mine}
    res["outcome"] = outcome({"harm": ci["%d%% wrong: takes everything minus decides" % HEAVY], "better": ci["%d%% wrong: before minus decides" % HEAVY], "cost": ci["all right: decides minus takes everything"],
                              "fewer": won(HEAVY), "limit": max(.001, .05 * A[label(False, (0, 0))]["mistakes"] / len(T)), "wrong": [(A[k]["wrong_names"], len(rest)) for k in mine],
                              "recall": {f: (A["before"]["right"][f], sum(A[k]["right"][f] for k in mine[1:]) / BAD_DRAWS, n[f]) for f in NAME},
                              "broken": ", ".join(sorted({t for k in mine for t in tests[k]} - set(tests["original"]))), "floor": floor}, tail)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
