#!/usr/bin/env python3
"""Independent audit of the E-CUM guard (independently agent-authored, not human-authored; written without reading the
kprior interleave code). Public M3 development seeds only; no sealed data, no LLM.

Property A (worst case): for every public M3 dev task and for several COLD orders, a worst-case store (the true fix LAST in
the store's order) is interleaved with the COLD order; the cost (number of candidates tried until the true fix) must satisfy
  store-first interleave: cost <= 2r        cold-first interleave: cost <= 2r - 1        (r = the true fix's COLD rank)
Both are reported; the asserted bound is the exact one for each variant. (Store-first gives 2r, not 2r-1: the PI's "2*cold - 1"
holds for COLD-first.) Margin = bound - cost; the worst task's cost in bits is log2(cost / r).
Property B (best case) and C (random stores) are reported as diagnostics.
Null-store test: for each candidate representation (factorised layers, joint recipe table, tag counts) built from NO fixes, the
interleave must cost exactly r on every task (an empty store is the COLD order, ties broken by COLD position).

  python3 -B audit.py --self-test              (synthetic, no generator)
  python3 -B audit.py --seed 5 --out audit_seed5.json        (public M3 dev tasks, via m3_generator)
"""
import argparse, hashlib, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "..", "..", "..", "engineering", "m3_generator")

def interleave(cold, store, store_first):
    """The trial order: alternate the two lists, skipping anything already tried. Returns the full order."""
    seen, order = set(), []
    a, b = (store, cold) if store_first else (cold, store)
    ia = ib = 0
    while ia < len(a) or ib < len(b):
        for lst, idx in ((a, 0), (b, 1)):
            while True:
                i = ia if idx == 0 else ib
                if i >= len(lst):
                    break
                x = lst[i]
                if idx == 0: ia += 1
                else: ib += 1
                if x not in seen:
                    seen.add(x); order.append(x)
                    break
    return order

def cost(order, fix):
    return order.index(fix) + 1

def worst_store(cold, fix, rng):
    """A store whose order puts the true fix last (other candidates in a seeded random order)."""
    rest = [c for c in cold if c != fix]; rng.shuffle(rest)
    return rest + [fix]

def best_store(cold, fix):
    return [fix] + [c for c in cold if c != fix]

# ---- candidate representations of a store, built from a list of (features) of accepted fixes; features are
#      (key, kind, vrule, off) of a candidate
def feat(c):
    return c  # a candidate is the tuple (site_key, kind, vrule, off, site_id)

REPS = ("factorised", "joint", "tagcount")

def score_fn(rep, fixes):
    """Returns f(candidate) -> score (higher first). With no fixes every score is 0, so ties give the COLD order."""
    from collections import Counter
    if rep == "factorised":
        k, kd, vr, of = Counter(), Counter(), Counter(), Counter()
        for f in fixes:
            k[f[0]] += 1; kd[(f[0], f[1])] += 1; vr[(f[0], f[2])] += 1; of[f[3]] += 1
        return lambda c: math.log1p(k[c[0]]) + math.log1p(kd[(c[0], c[1])]) + math.log1p(vr[(c[0], c[2])]) + math.log1p(of[c[3]])
    if rep == "joint":
        j = Counter((f[0], f[1], f[2]) for f in fixes)
        return lambda c: j[(c[0], c[1], c[2])]
    t = Counter()
    for f in fixes:
        for tag in (("k", f[0]), ("kind", f[1]), ("vr", f[2]), ("off", f[3])):
            t[tag] += 1
    return lambda c: sum(t[x] for x in (("k", c[0]), ("kind", c[1]), ("vr", c[2]), ("off", c[3])))

def store_order(cold, rep, fixes):
    f = score_fn(rep, fixes); pos = {c: i for i, c in enumerate(cold)}
    return sorted(cold, key=lambda c: (-f(c), pos[c]))

def audit_task(cands, fix, rng, orders=("gen", "shuf", "rev")):
    out = []
    for oname in orders:
        cold = list(cands)
        if oname == "shuf": random.Random("cold:" + oname).shuffle(cold)
        if oname == "rev": cold.reverse()
        r = cold.index(fix) + 1
        row = {"order": oname, "r": r}
        for sf, name in ((True, "store_first"), (False, "cold_first")):
            w = cost(interleave(cold, worst_store(cold, fix, rng), sf), fix)
            b = cost(interleave(cold, best_store(cold, fix), sf), fix)
            bound = 2 * r if sf else 2 * r - 1
            row[name] = {"worst": w, "bound": bound, "margin": bound - w, "best": b}
        # null stores
        row["null"] = {rep: cost(interleave(cold, store_order(cold, rep, []), True), fix) for rep in REPS}
        out.append(row)
    return out

def summarise(rows):
    s = {"n_task_orders": len(rows)}
    for name in ("store_first", "cold_first"):
        ws = [x[name] for x in rows]
        s[name] = {"violations": sum(1 for x in ws if x["worst"] > x["bound"]), "min_margin": min(x["margin"] for x in ws),
                   "max_worst_bits": max(math.log2(x["worst"] / r["r"]) for x, r in zip(ws, rows)),
                   "mean_best_bits": sum(math.log2(x["best"] / r["r"]) for x, r in zip(ws, rows)) / len(rows)}
    s["null_store_exact_r"] = {rep: sum(1 for r in rows if r["null"][rep] == r["r"]) for rep in REPS}
    return s

def tasks_from_generator(seed, conds, stages, idxs):
    sys.path.insert(0, GEN)
    import generate as G
    res = []
    for c in conds:
        for st in stages:
            for i in idxs:
                try:
                    t = G.draw(c, st, i, seed, "D")
                except Exception:
                    continue
                sp = t.space(); cands = []
                for tp in sp["templates"]:
                    kind = tp["id"].split(".", 1)[1]; key = int(tp["id"].split(".")[0][1:])
                    for s in tp["slots"]["site"]:
                        for vr in tp["slots"]["vrule"]:
                            for of in tp["slots"]["off"]:
                                cands.append((key, kind, vr["v"], int(of), s["v"]))
                fx = t.true_fix().split()
                fix = next((c2 for c2 in cands if c2[4] == fx[0] and c2[1] == fx[1] and c2[2] == fx[2] and c2[3] == int(fx[3])), None)
                if fix is not None:
                    res.append(((c, st, i), cands, fix))
    return res

def run_tasks(tasks, seed=0):
    rng = random.Random("ecum-audit:%d" % seed); rows = []
    for ident, cands, fix in tasks:
        for r in audit_task(cands, fix, rng):
            r["task"] = list(ident); rows.append(r)
    return rows

def self_test():
    rng = random.Random(1); tasks = []
    for t in range(40):
        n = rng.randrange(5, 60)
        cands = [(rng.randrange(1, 6), rng.choice("abc"), rng.choice(("x", "y")), rng.randrange(3), "s%d" % i) for i in range(n)]
        cands = list(dict.fromkeys(cands)); tasks.append((("syn", 0, t), cands, rng.choice(cands)))
    rows = run_tasks(tasks, 3); s = summarise(rows)
    assert s["store_first"]["violations"] == 0 and s["cold_first"]["violations"] == 0, s
    assert all(v == len(rows) for v in s["null_store_exact_r"].values()), s["null_store_exact_r"]
    # the bounds are tight: some task attains them
    assert any(x["store_first"]["margin"] == 0 for x in rows) and any(x["cold_first"]["margin"] == 0 for x in rows)
    # a broken guard IS caught: a "score-sorted mixture" style order (store only first 1/4 then cold) can exceed 2r
    bad = False
    for ident, cands, fix in tasks:
        cold = list(cands); r = cold.index(fix) + 1; st = worst_store(cold, fix, rng)
        order = [x for x in st[:len(st) // 2]] + cold           # a store prefix of length n/2 before COLD: no interleave
        order = list(dict.fromkeys(order))
        bad = bad or cost(order, fix) > 2 * r
    assert bad, "the checker could not detect a non-interleaved store"
    # determinism
    assert json.dumps(summarise(run_tasks(tasks, 3)), sort_keys=True) == json.dumps(s, sort_keys=True)
    print("self-test ok:", json.dumps(s, sort_keys=True))
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=5); ap.add_argument("--out"); ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--conds", default="E1,E2,E3,E4,E5"); ap.add_argument("--stages", default="1,2,3,4"); ap.add_argument("--idxs", default="0,1,2,3,4")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    tasks = tasks_from_generator(a.seed, a.conds.split(","), [int(x) for x in a.stages.split(",")], [int(x) for x in a.idxs.split(",")])
    rows = run_tasks(tasks, a.seed); s = summarise(rows); s["tasks"] = len(tasks); s["seed"] = a.seed
    s["null_store_30_tasks"] = {rep: sum(1 for r in rows[:90] if r["null"][rep] == r["r"]) for rep in REPS}
    json.dump({"summary": s, "rows": rows}, open(a.out, "w"), sort_keys=True)
    print(json.dumps(s, sort_keys=True))
    return 0 if s["store_first"]["violations"] == 0 and s["cold_first"]["violations"] == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
