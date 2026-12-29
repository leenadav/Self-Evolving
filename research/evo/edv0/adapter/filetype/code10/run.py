#!/usr/bin/env python3
"""FILETYPE-10: does the engine know what it does not know? Eight cycles as in FILETYPE-8; kinds that were not there before turn up from cycle 5 on. Once.

  python3 run.py --sample DIR --out result.json

Two arms, three builds each: *engine*, with a memory of what it has seen (familiar.py), and *before*, FILETYPE-8's engine as it was. Beside the engine three ordinary ways to refuse, and one of its two signs alone.
"""
import argparse
import collections
import hashlib
import json
import os
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code3"), os.path.join(FT, "code7"), os.path.join(FT, "code8"), HERE]
import engine  # noqa: E402
import run as ft1  # noqa: E402
import sources  # noqa: E402

eight = sources.load("ft8_run", os.path.join(FT, "code8", "run.py"))
sums, changes = eight.sums, eight.changes
CYCLES, BUILDS, MET, STRANGE = 8, 3, 4, 50                                # MET: the last cycle before new kinds turn up; STRANGE: questions about unfamiliar texts at most
MIN_FILES, HALF, KEEP, MIN_NEW, MIN_RIGHT = 50, 0.5, 0.9, 0.5, 0.9
_D = {}


def features(c):
    import scipy.sparse as sp
    X, S = _D["X"], _D["S"]
    seen = [i for k in range(1, c + 1) for i in S[k]]
    space = engine.discover.Space([X[i] for i in seen])
    W = lambda I: sp.csr_matrix(space.words.transform([X[i].decode("latin1") for i in I]), dtype="float32")  # noqa: E731
    return space if c == 1 else None, W(seen), W(S[c + 1]) if c < CYCLES else None, W(_D["T"]), space.put([X[i] for i in S[c + 1]]) if c < CYCLES else None


def guess(a):
    from sklearn.linear_model import LogisticRegression
    c, heard = a
    F, S = _D["F"][c], _D["S"]
    at = {i: r for r, i in enumerate(i for k in range(1, c + 1) for i in S[k])}
    I = sorted(heard)
    m = LogisticRegression(C=100, max_iter=200).fit(F[1][[at[i] for i in I]], [heard[i] for i in I])
    return [str(k) for k in m.classes_], *[None if f is None else m.predict_proba(f).tolist() for f in F[1:4]]


def tops(names, W):
    return [names[w.index(max(w))] for w in W]


def rows(c):
    return {i: r for r, i in enumerate(i for k in range(1, c + 1) for i in _D["S"][k])}


def remember(a):
    import familiar
    c, kind, heard, names, sure = a
    return familiar.remember(kind, heard, names, sure, rows(c), _D["F"][c][1], _D["own"], *_D["seqs"])


def judge(a):
    """Ranks of the next cycle's texts (which = 2) or the test texts (which = 3), each for the name it would get."""
    import familiar
    c, kind, names, which = a
    return familiar.judge(kind, names, _D["T"] if which == 3 else _D["S"][c + 1], rows(c), _D["F"][c][1], _D["F"][c][which], _D["own"], *_D["seqs"])


def strangers(a):
    import familiar
    c, strange, b = a
    return familiar.ask(_D["F"][c][4], strange, [_D["own"][i] for i in _D["S"][c + 1]], STRANGE, b)


def centre(a):
    """An ordinary measure: similarity to the centre of the kind's texts, as a rank among them (the measure itself breaks ties)."""
    import numpy as np
    from sklearn.preprocessing import normalize
    c, kind, top = a
    F, at, out = _D["F"][c], rows(c), [-1.0] * len(top)
    for k in sorted(set(top)):
        I, J = [i for i in sorted(kind) if kind[i] == k], [j for j, t in enumerate(top) if t == k]
        if len({_D["own"][i] for i in I}) < 3:
            continue
        A = F[1][[at[i] for i in I]]
        mid = normalize(np.asarray(A.mean(0))).T
        ref, x = np.sort(np.asarray(A @ mid).ravel()), np.asarray(F[3][J] @ mid).ravel()
        for j, r, v in zip(J, np.searchsorted(ref, x, side="right") / len(ref), x):
            out[j] = float(r + 1e-3 * v)
    return out


def matched(score, said, right, truth):
    """An ordinary way to refuse at its most favourable threshold, seen on the test: names only from there up, where it keeps at least as many right names as the engine."""
    keep = sorted((s for s, x, t in zip(score, said, truth) if x is not None and x == t), reverse=True)
    if len(keep) < right or not right:
        return said
    return [x if s >= keep[right - 1] else None for s, x in zip(score, said)]


def outcome(b, tail):
    if b["floor"]:
        return "UNDECIDABLE (dev, not counted): %s. %s" % (b["floor"], tail)
    a = ["before new kinds came, %d of %d texts of unmet kinds named wrongly, against %d without the check" % v for v in b["unmet"] if v[0] > HALF * v[2]]
    a += ["only %d of %d right names of known kinds kept" % v for v in b["kept"] if v[0] < KEEP * v[1]]
    a += ["%d of %d new kinds found well" % v for v in b["new"] if v[0] < MIN_NEW * v[1]]
    a += ["right on %d of %d names of met kinds" % v for v in b["right"] if v[0] < MIN_RIGHT * v[1]]
    a += ["never-met kinds are not named less than without the check at the end"] if b["never"][0] <= 0 else []
    end = "" if a else (", BETTER THAN ORDINARY WAYS TO REFUSE" if b["rival"][0] > 0 else ", NO BETTER THAN ORDINARY WAYS TO REFUSE (not shown better than the best of three whose thresholds were tuned on the test)") + (
        ", AND FINDS NEW KINDS SOONER THAN BEFORE" if b["sooner"][0] > 0 else ", BUT DOES NOT FIND NEW KINDS SOONER THAN BEFORE")
    return "%s%s (dev, not counted). %s%s" % ("DOES NOT KNOW WELL ENOUGH WHAT IT DOES NOT KNOW" if a else "KNOWS WHAT IT DOES NOT KNOW, ASKS AND ADDS IT", end, "Misses: " + "; ".join(a) + ". " if a else "", tail)


def main():
    import familiar
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--sample", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    t0 = time.time()
    R, X = ft1.load(a.sample)
    S = {c: [i for i, r in enumerate(R) if r["when"] == c] for c in range(1, CYCLES + 1)}
    T = [i for i, r in enumerate(R) if r["when"] == "test"]
    own, truth, role = [r["group"] for r in R], [R[i]["y"] for i in T], [R[i]["role"] for i in T]
    seqs = familiar.sequences(X)
    _D.update(X=X, S=S, T=T, own=own, seqs=seqs)
    print("cycles", {c: len(v) for c, v in S.items()}, "test", collections.Counter(role), "sequences", seqs[1], flush=True)
    with Pool(a.procs) as p:
        _D["F"] = dict(zip(S, p.map(features, list(S), 1)))
    arms = [(w, b) for w in ("engine", "before") for b in range(1, BUILDS + 1)]
    heard, rules, memory = {k: {} for k in arms}, {}, {k: {} for k in arms[:BUILDS]}
    said, log = {k: {} for k in arms}, []
    said.update({(w, b): {} for w in ("no check", "cautious", "centre", "nearest", "sequences") for b in range(1, BUILDS + 1)})
    with Pool(a.procs) as p:
        def ruled(rs, I):
            jobs = [(k, I[j:j + 500]) for k in sorted(rs) for j in range(0, len(I), 500)]
            got, v = p.map(engine.votes, [(rs[k], [X[i] for i in C]) for k, C in jobs], 4), collections.defaultdict(list)
            for (k, _), g in zip(jobs, got):
                v[k] += g
            return v
        first = p.starmap(engine.first_questions, [(_D["F"][1][0], [own[i] for i in S[1]], b) for b in range(1, BUILDS + 1)])
        P = {}
        for c in S:
            asked, odd = {k: first[k[1] - 1] for k in arms}, {k: [] for k in arms}
            if c > 1:
                V = {k: ruled(rules[k], S[c]) for k in arms}
                W = {k: engine.together(P[k][0], P[k][2], V[k]) for k in arms}
                for k, x in zip(arms[:BUILDS], p.map(judge, [(c - 1, memory[k], tops(P[k][0], W[k]), 2) for k in arms[:BUILDS]], 1)):
                    odd[k] = [j for j, r in enumerate(x) if r[0] <= familiar.TOO_STRANGE]
                begin = dict(zip(arms, p.map(strangers, [(c - 1, odd[k], k[1]) for k in arms[:BUILDS]], 1)))      # what looks like nothing it knows comes first
                for k in arms:
                    q = begin.get(k, [])
                    rest = [j for j in range(len(S[c])) if j not in set(q)]
                    place, by_rules, by_guess = {j: r for r, j in enumerate(rest)}, engine.pick(V[k], len(S[c])), tops(P[k][0], P[k][2])
                    more, _ = engine.questions([by_rules[j] for j in rest], [by_guess[j] for j in rest], [place[j] for j in engine.doubtful(W[k]) if j in place], "%d-%d" % (k[1], c), engine.ASK - len(q))
                    asked[k] = (q + [rest[j] for j in more])[:engine.ASK]
            for k, q in asked.items():
                heard[k].update({S[c][j]: R[S[c][j]]["y"] for j in q})     # the only place where labels are heard
                log.append({"arm": k[0], "build": k[1], "cycle": c, "strange": len(odd[k]), "of": len(S[c]), "strange that are new": sum(R[S[c][j]]["role"] == "new" for j in odd[k]),
                            "new in this cycle": sum(R[i]["role"] == "new" for i in S[c]), "asked about new": sum(R[S[c][j]]["role"] == "new" for j in q)})
            P = dict(zip(arms, p.map(guess, [(c, heard[k]) for k in arms], 1)))
            seen, jobs = [i for d in range(1, c + 1) for i in S[d]], []
            sure = {k: {i: P[k][0][w.index(max(w))] for i, w in zip(seen, P[k][1]) if max(w) >= engine.SURE} for k in arms}
            memory = dict(zip(arms, p.map(remember, [(c, memory[k], heard[k], dict(zip(seen, tops(P[k][0], P[k][1]))), sure[k]) for k in arms[:BUILDS]], 1)))
            for k in arms:
                if k in memory:                                            # rules are learned only from names that are familiar too
                    sure[k] = {i: y for i, y in sure[k].items() if memory[k].get(i) == y}
                jobs += [(k, y, pos, neg) for y, pos, neg in engine.lessons(heard[k], sure[k], "%d-%d" % (k[1], c))]
            got = p.map(engine.learn, [([X[i] for i in pos + neg], [own[i] for i in pos + neg], len(pos)) for _, _, pos, neg in jobs], 1)
            W, plain = {}, {}
            for k in arms:
                rules[k] = {y: r for (m, y, _, _), r in zip(jobs, got) if m == k}
                W[k] = engine.together(P[k][0], P[k][3], ruled(rules[k], T))
                plain[k] = said[k][c] = engine.say(P[k][0], W[k], engine.LEVEL)
            top = {k: tops(P[k][0], W[k]) for k in memory}
            look = dict(zip(memory, p.map(judge, [(c, memory[k], top[k], 3) for k in memory], 1)))
            for k, x in look.items():
                said["no check", k[1]][c] = plain[k]
                said[k][c] = [s if r[0] > familiar.TOO_STRANGE else None for s, r in zip(plain[k], x)]
            if c in (MET, CYCLES):
                for k, mid in zip(memory, p.map(centre, [(c, memory[k], top[k]) for k in memory], 1)):
                    right = sum(x == t for x, t in zip(said[k][c], truth))
                    for name, sc in (("cautious", [max(w) for w in W[k]]), ("centre", mid), ("nearest", [r[2] for r in look[k]]), ("sequences", [r[1] for r in look[k]])):
                        said[name, k[1]][c] = matched(sc, plain[k], right, truth)
            for k in arms + [("no check", b) for b in range(1, BUILDS + 1)]:
                n = table(said[k][c], truth, role)
                print("%5.0fs cycle %d %-8s %d: %d answers, %d kinds heard; known %s, new %s, never %s (right, wrong, of)" % (
                    time.time() - t0, c, k[0], k[1], len(heard.get(k, heard["engine", k[1]])), len(set(heard.get(k, heard["engine", k[1]]).values())), n["known"], n["new"], n["never"]), flush=True)
    report(a, R, T, own, truth, role, said, heard, log)


def table(x, truth, role):
    out = {}
    for w in ("known", "new", "never"):
        v = [(s, t) for s, t, r in zip(x, truth, role) if r == w]
        out[w] = (sum(s == t for s, t in v), sum(s is not None and s != t for s, t in v), len(v))
    return out


def report(a, R, T, own, truth, role, said, heard, log):
    B, sites = range(1, BUILDS + 1), [own[i] for i in T]
    n = collections.Counter(t for t, r in zip(truth, role) if r == "new")
    judged = sorted(y for y, v in n.items() if v >= MIN_FILES)
    res = {"table": {"%s %d" % k: {c: table(v, truth, role) for c, v in x.items()} for k, x in said.items()}, "log": log, "new kinds with enough test texts": judged}
    mean = lambda L: [sum(v) / len(L) for v in zip(*L)]  # noqa: E731
    wrong = lambda x, roles: [int(s is not None and s != t and r in roles) for s, t, r in zip(x, truth, role)]  # noqa: E731
    only = lambda v, roles: ([x for x, r in zip(v, role) if r in roles], [s for s, r in zip(sites, role) if r in roles])  # noqa: E731

    def interval(x, y, roles):
        p, s = only(x, roles)
        return ft1.boot(p, only(y, roles)[0], s)
    unmet, last = ("new", "never"), {b: sums(said["engine", b][CYCLES], truth) for b in B}
    tab = res["table"]
    t = lambda w, b, c: tab["%s %d" % (w, b)][c]  # noqa: E731
    ways_ = {w: {c: sum(sum(wrong(said[w, b][c], unmet if c == MET else ("never",))) for b in B) for c in (MET, CYCLES)} for w in ("cautious", "centre", "nearest")}
    best = {c: min(ways_, key=lambda w: ways_[w][c]) for c in (MET, CYCLES)}
    W = lambda w, c, roles: mean([wrong(said[w, b][c], roles) for b in B])  # noqa: E731
    rival = {c: interval(W(best[c], c, r), W("engine", c, r), r) for c, r in ((MET, unmet), (CYCLES, ("never",)))}
    hit = lambda w, c: mean([[int(s == x) for s, x in zip(said[w, b][c], truth)] for b in B])  # noqa: E731
    b = {"floor": "fewer than 8 new kinds with %d test texts" % MIN_FILES if len(judged) < 8 else "",
         "unmet": [(sum(wrong(said["engine", b][MET], unmet)), sum(r in unmet for r in role), sum(wrong(said["no check", b][MET], unmet))) for b in B],
         "kept": [(t("engine", b, MET)["known"][0], t("no check", b, MET)["known"][0]) for b in B],
         "new": [(len(set(last[b]["good"]) & set(judged)), len(judged)) for b in B],
         "right": [(sum(t("engine", b, CYCLES)[r][0] for r in ("known", "new")), sum(sum(t("engine", b, CYCLES)[r][:2]) for r in ("known", "new"))) for b in B],
         "never": interval(W("no check", CYCLES, ("never",)), W("engine", CYCLES, ("never",)), ("never",)),
         "rival": min(rival.values(), key=lambda v: v[0]),
         "sooner": interval(hit("engine", MET + 1), hit("before", MET + 1), ("new",))}
    b["kept at the end"] = [(sum(t("engine", x, CYCLES)[r][0] for r in ("known", "new")), sum(t("no check", x, CYCLES)[r][0] for r in ("known", "new")), sum(t("before", x, CYCLES)[r][0] for r in ("known", "new"))) for x in B]
    per = lambda w, c, r, j=1: ", ".join(str(t(w, x, c)[r][j]) for x in B)  # noqa: E731
    size = collections.Counter(role)
    tail = ("Three builds of one sample. After cycle %d, before any new kind came: texts of unmet kinds with a wrong name %s of %d; without the check %s; FILETYPE-8's engine %s; the best ordinary way (%s) at as many right names %d on average. Right names of known kinds kept %s (%s%%; the 95%% that this bar once asked %s). "
            "After cycle %d: never-met kinds with a wrong name %s of %d; without the check %s; FILETYPE-8's engine %s; best ordinary way (%s) %d. Right names of known and new kinds (engine, without the check, FILETYPE-8's): %s. New kinds found well: %s of %d. "
            "In the first cycle with new kinds, right names of new kinds %s, FILETYPE-8's engine %s, of %d. Intervals in points: fewer wrong names than the best ordinary way %s; than without the check at the end %s; new kinds sooner %s. Thresholds of the ordinary ways and the best of them are chosen on the test in their favour." % (
                MET, ", ".join(str(v[0]) for v in b["unmet"]), b["unmet"][0][1], ", ".join(str(v[2]) for v in b["unmet"]), ", ".join(str(sum(wrong(said["before", x][MET], unmet))) for x in B), best[MET], ways_[best[MET]][MET] / BUILDS,
                ", ".join("%d of %d" % v for v in b["kept"]), ", ".join("%.1f" % (100 * v[0] / max(1, v[1])) for v in b["kept"]), "holds" if all(v[0] >= .95 * v[1] for v in b["kept"]) else "fails", CYCLES, per("engine", CYCLES, "never"), size["never"], per("no check", CYCLES, "never"), per("before", CYCLES, "never"), best[CYCLES], ways_[best[CYCLES]][CYCLES] / BUILDS,
                "; ".join("%d, %d, %d" % v for v in b["kept at the end"]), ", ".join(str(v[0]) for v in b["new"]), len(judged), per("engine", MET + 1, "new", 0), per("before", MET + 1, "new", 0), size["new"],
                {("after cycle %d" % c): [round(100 * x, 2) for x in v] for c, v in rival.items()}, [round(100 * x, 2) for x in b["never"]], [round(100 * x, 2) for x in b["sooner"]]))
    res.update({"bars": b, "ordinary ways, wrong names on unmet kinds, three builds together": ways_, "found well": {x: last[x]["good"] for x in B},
                "changes from cycle 2": {"%s %d" % k: changes(said[k][2], said[k][CYCLES], truth) for k in said if 2 in said[k]},
                "never as": {x: collections.Counter("%s as %s" % (t, s) for s, t, r in zip(said["engine", x][CYCLES], truth, role) if s and r == "never").most_common(12) for x in B},
                "answers": {"%s %d" % k: [(R[i]["id"], y) for i, y in v.items()] for k, v in heard.items()},
                "files": {"sample rows": hashlib.sha256(open(a.sample + "/rows.json", "rb").read()).hexdigest()}})
    for x in log:
        if x["cycle"] > MET:
            print(x)
    print("ordinary ways, wrong names on unmet kinds (three builds together)", ways_)
    print("bars", b)
    print("changes from cycle 2 to %d (wrong early, right now, no name now, right spoilt)" % CYCLES, res["changes from cycle 2"])
    res["outcome"] = outcome(b, tail)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True, default=str)


if __name__ == "__main__":
    main()
