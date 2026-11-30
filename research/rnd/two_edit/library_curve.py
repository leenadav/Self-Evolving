"""Learning curve of cross-chain primitive transfer (M12): coverage against the number of tasks the library holds.

For each open demo task, the engines of other chains (own chain excluded at every stage) are permuted once, with a
seed derived from the task id and SEED. For each k in KS, the library is the first k engines of that permutation
(nested prefixes). The candidates are library.candidates over those k donors. The order is the frequency order, with
counts computed over the same k engines only (what a learner that has seen k tasks would know). The first training
pass is scored on the holdout. Reads only what library.py reads.
"""
import argparse
import hashlib
import json
import os
import random
import sys

import library as L
import two_edit as TE

TA = L.TA
CAP = L.CAP
SEED = 20261130
KS = (5, 10, 20, 40, 80)


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    others = [(x, ch, s) for x, ch, s in eng if ch != chain]
    rng = random.Random(int(hashlib.sha256(("%d:%s" % (SEED, tid)).encode()).hexdigest(), 16))
    rng.shuffle(others)
    memo = {}
    out = {}
    for k in KS:
        sub = others[:k]
        fa, fr = {}, {}
        for _, ch, s in sub:
            at, ru = L.texts(s)
            for x in at:
                fa.setdefault(x, set()).add(ch)
            for x in ru:
                fr.setdefault(x, set()).add(ch)
        cand, seen = [], set()
        for kind, desc, esrc, added in L.candidates(t.src, [s for _, _, s in sub]):
            if esrc in seen:
                continue
            seen.add(esrc)
            if kind == "atom":
                key = len(fa.get(desc.split(" += ", 1)[1], set()))
            else:
                rt = L.rule_text_of(esrc, t.src)
                key = len(fr.get(rt, set())) if rt else 0
            cand.append((key, desc, esrc))
        order = sorted(range(len(cand)), key=lambda i: (-cand[i][0], i))
        r = {"n_cand": len(cand), "train": False, "all": False, "rank": None}
        for rank, i in enumerate(order[:CAP], 1):
            src = cand[i][2]
            if src not in memo:
                memo[src] = False
                try:
                    fn = TA._classify(src)
                    memo[src] = all(fn(m) == lab for m, lab in t.probes)
                except Exception:
                    pass
            if memo[src]:
                r.update(train=True, all=TE.holdout_ok(d, src), rank=rank, fix=cand[i][1])
                break
        out[str(k)] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--prior")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        L.self_test()
        print("library_curve self-test: ok")
        return 0
    eng = L.engines(a.pool)
    prior = json.load(open(a.prior))["tasks"]
    done = {}
    logf = a.out + ".log"
    if os.path.exists(logf):
        for line in open(logf):
            p = line.split(" ", 1)
            if len(p) == 2 and p[0].startswith("t"):
                done[p[0]] = json.loads(p[1])
    log = open(logf, "a")
    for tid in sorted(prior):
        p = prior[tid]
        if p["single_all"] or p.get("two_all") or tid in done:
            continue
        done[tid] = run_task(a.pool, tid, eng)
        print(tid, json.dumps(done[tid]), file=log, flush=True)
    s = {"tasks": len(done)}
    for k in KS:
        rows = [r[str(k)] for r in done.values()]
        ranks = sorted(r["rank"] for r in rows if r["all"])
        s["k%d" % k] = {"all": sum(r["all"] for r in rows), "train": sum(r["train"] for r in rows),
                        "median_rank": ranks[len(ranks) // 2] if ranks else None}
    json.dump({"summary": s, "tasks": done}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s), file=log, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
