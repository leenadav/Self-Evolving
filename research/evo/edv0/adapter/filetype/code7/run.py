#!/usr/bin/env python3
"""FILETYPE-7: can the engine find kinds of files by itself that nobody told it about? It groups unlabelled files that none of its rules name, writes rules for each
group, keeps the groups whose rules agree on other new files, asks what five typical files of each are, and adds the rules. Tried on other new files. Once.

  python3 run.py --known result.json --sample DIR --module DIR --work DIR --out result.json
"""
import argparse
import collections
import hashlib
import json
import os
import random
import re
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code3"), HERE]
import discover  # noqa: E402
import emit_go  # noqa: E402
import rivals  # noqa: E402
import sources  # noqa: E402

import host  # noqa: E402
import run as ft1  # noqa: E402
import strings  # noqa: E402

two = sources.load("ft2_run", os.path.join(FT, "code", "run.py"))
NAME = two.NAME
SAME = {"mjs": "js", "h": "c", "cpp": "c", "cc": "c", "hpp": "c"}       # one language under several endings
GOOD_PRECISION, GOOD_RECALL, MIN_KINDS, DRAWS, MIN_FILES = 0.9, 0.5, 3, 5, 50
_D = {}


def kind(y):
    return SAME.get(y, y)


def knows(x):
    return any(strings.vote(_D["known"][f], x) for f in NAME)


def votes(a):
    rules, X = a
    return [sum(strings.holds(r, x) for r in rules) for x in X]


def near(a):
    return rivals.nearest(*a)


def install(root, known, new):
    """The four known formats, then the new ones, as the last children of text/plain. new: [(tag, name, voters)]."""
    det = [("K" + f, NAME[f], f, known[f]) for f in NAME] + [("N%s" % t, "text/x-found-%s" % y, y, v) for t, y, v in new]
    p = root + "/tree.go"
    tree, n = re.subn(r'(\n\ttext\s*= newMIME\("text/plain", "\.txt", magic\.Text, [^)]*)\)', lambda m: m[1] + "".join(", learned" + d[0] for d in det) + ")", open(p).read())
    if n != 1:
        raise SystemExit("text/plain node not found: refused")
    with open(p, "w") as h:
        h.write(tree + "\nvar (\n" + "".join('\tlearned%s = newMIME("%s", ".%s", magic.Learned%s)\n' % (t, m, e, t) for t, m, e, _ in det) + ")\n")
    with open(root + "/internal/magic/learned.go", "w") as h:
        h.write('package magic\n\nimport "bytes"\n\n' + "\n".join(emit_go.go_func("Learned" + t, v) for t, _, _, v in det))


def score(said, truth):
    """{name: (right, said, there are)}"""
    s, t, r = collections.Counter(said), collections.Counter(truth), collections.Counter(a for a, b in zip(said, truth) if a == b)
    return {y: (r[y], s[y], t[y]) for y in s if y}


def good(sc):
    """The names that are right often enough and find enough."""
    return sorted(y for y, (r, s, t) in sc.items() if y != "txt" and t >= MIN_FILES and r >= GOOD_PRECISION * s and r >= GOOD_RECALL * t)


def outcome(b, tail):
    """b: kinds (good ones found), pooled (right, said), rival (number of good kinds in each draw, best simple method), broken, old (known formats whose answers changed), floor."""
    if b["floor"]:
        return "UNDECIDABLE (dev, not counted): " + b["floor"]
    a = [] if len(b["kinds"]) >= MIN_KINDS else ["%d kinds found well, not %d" % (len(b["kinds"]), MIN_KINDS)]
    a += [] if b["pooled"][1] and b["pooled"][0] >= GOOD_PRECISION * b["pooled"][1] else ["the new names are right on %d of %d files" % b["pooled"]]
    a += [] if sum(r < len(b["kinds"]) for r in b["rival"]) >= DRAWS - 1 else ["a simple method with as many answers finds as many: " + str(b["rival"])]
    a += ["%d answers for the known formats changed" % b["old"]] if b["old"] else []
    a += ["mimetype's own tests: " + b["broken"]] if b["broken"] else []
    return "%s (dev, not counted). %s%s" % ("DOES NOT FIND NEW KINDS WELL ENOUGH" if a else "FINDS NEW KINDS BY ITSELF: " + ", ".join(b["kinds"]), "Misses: " + "; ".join(a) + ". " if a else "", tail)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--known", "--sample", "--module", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--check", type=int, default=4, help="rehearsal only: which stream tries the rules; the others are grouped")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists: one run only" % a.out)
    old = json.load(open(a.known))["rules"]["decides, all right"]
    _D["known"] = {f: [[tuple((p, bytes.fromhex(s)) for p, s in c) for c in r] for r in old[f]] for f in NAME}
    R, X = ft1.load(a.sample)
    path = lambda i: os.path.join(a.sample, "files", "%s.bin" % R[i]["id"])  # noqa: E731
    dirs = {"original": host.build(a.work, "original", a.module, None)}
    plain = [c[0] == "text/plain" for c in host.ask(dirs["original"], [path(i) for i in range(len(R))])]
    own, truth = [r["group"] for r in R], [kind(r["y"]) for r in R]         # truth is read for the asked files, the simple methods' files and the test only
    part = lambda f: [i for i, r in enumerate(R) if plain[i] and f(r["half"])]  # noqa: E731
    look, trial, T = part(lambda h: h not in ("test", a.check)), part(lambda h: h == a.check), part(lambda h: h == "test")
    with Pool(a.procs) as p:
        spread = lambda f, I, head=None: (lambda got: [got[j % 16][j // 16] for j in range(len(I))])(  # noqa: E731
            p.map(f, [([X[i] for i in I[j::16]]) if head is None else (head, [X[i] for i in I[j::16]]) for j in range(16)], 1))
        seen = dict(zip(look + trial + T, p.map(knows, [X[i] for i in look + trial + T], 100)))
        U, K, V, TU = [i for i in look if not seen[i]], [i for i in look if seen[i]], [i for i in trial if not seen[i]], [i for i in T if not seen[i]]
        jobs, place, inside, middle, grouping = [], [], [], [], {}
        space = discover.Space([X[i] for i in U])
        for n in discover.GROUPS:                                          # several groupings, coarse to fine; the engine's own test picks from all of them
            G = grouping[n] = discover.Grouping(space, n)
            near_, of = G.near, G.of
            for j in range(n):
                q, m, k = discover.examples(near_, of, j, len(K))
                I = [U[i] for i in q] + [U[i] for i in m] + [K[i] for i in k]
                jobs.append(([X[i] for i in I], [own[i] for i in I], len(q)))
                place.append((n, j))
                inside.append([U[i] for i in range(len(U)) if of[i] == j])
                middle.append([U[i] for i in discover.typical(near_, of, j, [own[i] for i in U])])
        N = len(jobs)
        mixed = random.Random("mixed").choices(range(16), k=len(U))     # control: groups drawn at random must not pass the engine's own test
        for j in range(3):
            q = [U[i] for i in range(len(U)) if mixed[i] == j][:discover.POS]
            I = q + random.Random("rest%d" % j).sample([U[i] for i in range(len(U)) if mixed[i] != j], discover.NEG) + random.Random("known%d" % j).sample(K, discover.OLD)
            jobs.append(([X[i] for i in I], [own[i] for i in I], len(q)))
        rules = p.map(discover.learn, jobs, 1)
        tried = [spread(votes, V, r) for r in rules]
        ask = discover.choose({g: tried[g] for g in range(N)})
        groups, asked = [], 0
        for g in range(N):
            n, agree = discover.agreement(tried[g])
            e = {"group": "%d of %d" % (place[g][1], place[g][0]), "files": len(inside[g]), "accepted": n, "agree": agree, "real": discover.real(tried[g]), "answers": None, "name": None}
            if g in ask:
                e["answers"] = [truth[i] for i in middle[g]]                # the only answers the engine gets
                asked += len(e["answers"])
                e["name"] = discover.name(e["answers"])
            groups.append(dict(e, inside=collections.Counter(truth[i] for i in inside[g]).most_common(3)))
        for g in ask:
            print(groups[g], flush=True)
        control = [discover.agreement(t) for t in tried[N:]]
        print("groups drawn at random: (accepted by any, share accepted by all)", control)
        new = [(str(g), groups[g]["name"], rules[g]) for g in ask if groups[g]["name"]]
        dirs["found"] = host.build(a.work, "found", a.module, None, lambda root: install(root, _D["known"], new))
        dirs["known"] = host.build(a.work, "known", a.module, None, lambda root: install(root, _D["known"], []))
        said = {k: host.ask(dirs[k], [path(i) for i in T]) for k in ("found", "known")}
        first = lambda c: next((m[13:] for m in c if m.startswith("text/x-found-")), None)  # noqa: E731
        ans = {i: first(c) for i, c in zip(T, said["found"])}
        old_ = lambda c: [m for m in c if m in NAME.values()]  # noqa: E731
        changed = sum(old_(b) != old_(c) for b, c in zip(said["known"], said["found"]))
        tt = [truth[i] if not seen[i] else None for i in T]                 # a file the four known rules take is not there to be found
        mine = score([ans[i] for i in T], tt)
        # simple methods with as many answers, for files drawn at random
        from sklearn.linear_model import LogisticRegression
        rival, detail = [], []
        W = lambda I: space.words.transform([X[i].decode("latin1") for i in I])  # noqa: E731
        WT, ZT, tu, uo = W(TU), space.put([X[i] for i in TU]), [truth[i] for i in TU], [own[i] for i in U]
        def plain_groups(G, js):
            """Ordinary grouping: five typical files of each of the groups js are asked about, by the same naming rule; no rule of the engine's."""
            name = {j: discover.name([truth[U[i]] for i in discover.typical(G.near, G.of, j, uo)]) for j in js}
            return G.names(ZT, {j: y for j, y in name.items() if y})
        tight = [None] * len(TU)                                           # the same 84 groups, the tightest instead of those whose rules agree; no draw, so the same in all five
        for k, j in discover.cohesive(grouping, len(ask)):
            tight = [b or c for b, c in zip(tight, plain_groups(grouping[k], [j]))]
        for d in range(1, DRAWS + 1):
            L = random.Random("answers%d" % d).sample(U, asked)
            got = {"nearest file": [truth[L[k]] for _, k in spread(near, TU, [X[i] for i in L])]} if L else {}
            if len({truth[i] for i in L}) > 1:
                got["regression"] = LogisticRegression(C=100, max_iter=300).fit(W(L), [truth[i] for i in L]).predict(WT).tolist()
            few, many = discover.Grouping(space, max(2, len(ask)), d), discover.Grouping(space, max(discover.GROUPS), d)
            got["ordinary grouping, few groups"] = plain_groups(few, range(len(ask)))
            got["ordinary grouping, the tightest groups"] = plain_groups(many, many.tightest(len(ask)))
            got["the engine's groupings, the tightest groups"] = tight
            sc = {k: score(v, tu) for k, v in got.items()}
            rival.append(max((len(good(s)) for s in sc.values()), default=0))
            detail.append({k: {"good": good(s), "score": s} for k, s in sc.items()})
            print("simple methods with as many answers, draw %d: %s" % (d, {k: v["good"] for k, v in detail[-1].items()}), flush=True)
        bare = [None] * len(TU)                                            # the engine's own groups and names, but nearest centre instead of its rules
        for g in ask:
            if groups[g]["name"]:
                bare = [b or c for b, c in zip(bare, grouping[place[g][0]].names(ZT, {place[g][1]: groups[g]["name"]}))]
        bare = score(bare, tu)
    n = collections.Counter(tt)
    show = lambda sc: {y: "right %d of %d named, %d there" % v for y, v in sorted(sc.items())}  # noqa: E731
    print("engine", show(mine))
    print("the engine's groups and names without its rules", show(bare), "good:", good(bare))
    tests = {k: two.go_tests(dirs[k]) for k in ("original", "found")}
    print("upstream tests", tests, "answers for known formats changed", changed)
    pooled = (sum(v[0] for v in mine.values()), sum(v[1] for v in mine.values()))
    missed = [(y, k) for y, k in n.most_common() if y and y not in mine and k >= MIN_FILES]
    floor = "a part has under 1,000 plain-text files" if min(len(look), len(trial), len(T)) < 1000 else "fewer than 4 unknown kinds with %d test files" % MIN_FILES if sum(
        k >= MIN_FILES for y, k in n.items() if y and y != "txt") < 4 else ""
    tail = ("%d unlabelled files no rule named, %d groups in 4 groupings, %d passed the engine's own test, %d of them asked about, %d answers. On %d other files no rule named: %s. All new names together: right %d of %d. "
            "The same groups and names without its rules (nearest centre) find well: %s. Kinds with %d or more test files that it did not find: %s. Simple methods with as many answers: %s good kinds in %d draws. The answers are file endings, checked by a parser for some kinds only.") % (
        len(U), N, sum(g["real"] for g in groups), len(ask), asked, len(TU), show(mine), pooled[0], pooled[1], good(bare), MIN_FILES, missed, rival, DRAWS)
    res = {"groups": groups, "random groups": control, "score": mine, "rivals": detail, "rival": rival, "without rules": bare, "asked": asked, "there": {str(k): v for k, v in n.items()},
           "parts": {"look": len(look), "unnamed": len(U), "trial": len(trial), "test": len(T), "test unnamed": len(TU)}, "upstream_tests": tests, "changed": changed,
           "wrong_on": {y: collections.Counter(b for s, b in zip([ans[i] for i in T], tt) if s == y and b != y).most_common(8) for y in mine},
           "rules": {t: {"name": y, "rules": [[[(q, x.hex()) for q, x in c] for c in r] for r in v]} for t, y, v in new},
           "files": {k: hashlib.sha256(open(v, "rb").read()).hexdigest() for k, v in (("known", a.known), ("sample rows", a.sample + "/rows.json"))}}
    print("wrong on", res["wrong_on"])
    res["outcome"] = outcome({"kinds": good(mine), "pooled": pooled, "rival": rival, "broken": ", ".join(sorted(set(tests["found"]) - set(tests["original"]))), "old": changed, "floor": floor}, tail)
    print("OUTCOME", res["outcome"])
    with open(a.out, "w") as h:
        json.dump(res, h, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
