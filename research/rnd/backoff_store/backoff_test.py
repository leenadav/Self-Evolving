#!/usr/bin/env python3
"""Back-off store vs its independence control on public M3 dev chains (PREREG_BACKOFF_STORE.md).

  python3 -B backoff_test.py --self-test
  python3 -B backoff_test.py --out results/backoff_61_66.json      # only after the prereg is merged

Key = the candidate's visible shape. From the training fixes (true fixes of earlier stages of the same chain):
  first(sh,a,v) = (c(sh,a)+1)(c(sh,v)+1) / ((c(sh)+8)(c(sh)+6))       8 kinds, 6 value rules
  BACKOFF(c)    = c(sh,a,v)            + ALPHA * first(sh,a,v)
  BO_IND(c)     = c(sh,a)c(sh,v)/c(sh) + ALPHA * first(sh,a,v)          (0 for the first term when c(sh) = 0)
  FIRST(c)      = first(sh,a,v)                                          (descriptive)
Order = score descending, ties in COLD order; gain = log2(COLD rank / arm rank) after the production interleave
(guard), as in gate_controls.py. Primary: mean of BACKOFF - BO_IND over all test tasks of E1, E2 and E5,
90% cluster bootstrap over the 18 (seed, condition) chains (approximate with 18 clusters); the sign test over
chain means is reported beside it. Tasks are drawn in the kind-share mode (beta 0.01, #330) and the generator,
kprior and interleave files are pinned by sha256. Public dev tasks only; standard library only.
"""
import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ALPHA = 3.0
SEEDS = (61, 62, 63, 64, 65, 66)
CONDS = ("E1", "E2", "E5")
STAGES = (1, 2, 3, 4)
IDXS = tuple(range(10))
NKIND, NVRULE = 8, 6
BOOT, BSEED = 10000, 20261130


def counts(train):
    c3, ca, cv, cs = {}, {}, {}, {}
    for f in train:
        sh, a, v = f["shape"], f["kind"], f["vrule"]
        c3[(sh, a, v)] = c3.get((sh, a, v), 0) + 1
        ca[(sh, a)] = ca.get((sh, a), 0) + 1
        cv[(sh, v)] = cv.get((sh, v), 0) + 1
        cs[sh] = cs.get(sh, 0) + 1
    return c3, ca, cv, cs


def scores(train, cands, alpha=ALPHA):
    c3, ca, cv, cs = counts(train)
    out = {"BACKOFF": [], "BO_IND": [], "FIRST": []}
    for c in cands:
        sh, a, v = c["shape"], c["kind"], c["vrule"]
        n = cs.get(sh, 0)
        first = (ca.get((sh, a), 0) + 1) * (cv.get((sh, v), 0) + 1) / ((n + NKIND) * (n + NVRULE))
        ind = ca.get((sh, a), 0) * cv.get((sh, v), 0) / n if n else 0.0
        out["BACKOFF"].append(c3.get((sh, a, v), 0) + alpha * first)
        out["BO_IND"].append(ind + alpha * first)
        out["FIRST"].append(first)
    return out


def order(sc):
    return sorted(range(len(sc)), key=lambda i: (-sc[i], i))


def gain(interleave, n, fpos, store_order):
    arm = interleave(list(range(n)), store_order)
    return math.log2((fpos + 1) / (arm.index(fpos) + 1))


def cluster_boot(rows, key="D"):
    cl = {}
    for r in rows:
        cl.setdefault((r["seed"], r["cond"]), []).append(r[key])
    groups = list(cl.values())
    rng = random.Random(BSEED)
    ms = []
    for _ in range(BOOT):
        pick = [groups[rng.randrange(len(groups))] for _ in groups]
        xs = [x for g in pick for x in g]
        ms.append(sum(xs) / len(xs))
    ms.sort()
    return [round(ms[int(0.05 * BOOT)], 4), round(ms[int(0.95 * BOOT) - 1], 4)]


def verdict(mean_d, lo):
    if mean_d <= 0:
        return "DOES NOT SUPPORT"
    if lo > 0:
        return "SUPPORTS"
    return "INCONCLUSIVE"


R = os.path.join(HERE, "..", "..")
GEN = os.path.join(R, "engineering", "m3_generator")
KP = os.path.join(R, "rnd", "knowledge_store", "kprior")
ECUM = os.path.join(R, "rnd", "ecum")
KIND_SHARE_BETA = 0.01  # the independent kind-share mode of #330 (merge 0b79ae9d) that passes V11 rev 2 (#357)
PINS = {  # sha256 at the prereg's commit; the run refuses on any mismatch
    os.path.join(GEN, "generate.py"): "25bebfcca858eb45bfdd56c28fa9c28bc9a86cc83341b04807dfa7602082a876",
    os.path.join(GEN, "m3_bundle.py"): "88ec7ab5e012d17287fb2b89f3f4e5ada483186502c1d84e509494ff0b786fc5",
    os.path.join(GEN, "m3_common.py"): "448625ce58d98911c4ee0be3ef4b04cbcd352370f5b2cba43d2a013032aba21a",
    os.path.join(GEN, "m3_task.py"): "f04e7e9e49b268041ae3da4ff9a4153e9f47b202e1b31ec6646294774e79eef1",
    os.path.join(GEN, "m3_engine.py"): "28d72a33b23ca6113f6e0bd6f48aeb11f49950cdc6e44421bd5470a2592db709",
    os.path.join(GEN, "m3_analyser.py"): "20729b96935fd446647826017c37bdb9ca432491176a23686e604f42364f061b",
    os.path.join(KP, "kp_common.py"): "33dd0f1b1a3a0dc305d288cd793e252562d0ed5337f699317a0f72d636925f64",
    os.path.join(ECUM, "interleave.py"): "6a0f711cd97516b6edfa32e59816c5f30cf86af1859dd1903f9c6bc77bf381df",
}


def check_pins():
    import hashlib
    bad = []
    for path, want in PINS.items():
        with open(path, "rb") as fh:
            got = hashlib.sha256(fh.read()).hexdigest()
        if got != want:
            bad.append((os.path.relpath(path, R), got))
    if bad:
        raise SystemExit(f"pinned files changed: {bad}")


def chain(G, K, T, seed, cond):
    """Public M3 dev tasks of one chain in the kind-share mode: draw -> candidates (COLD = order_cold). A refused draw
    or a task whose true fix is not a candidate is skipped, never redrawn."""
    out = {st: [] for st in STAGES}
    skipped = []
    for st in STAGES:
        for i in IDXS:
            try:
                t = G.draw(cond, st, i, seed, "D", kind_share_beta=KIND_SHARE_BETA)
            except (T.Infeasible, T.KindShareRefused):  # a refused draw is skipped, never redrawn
                skipped.append([cond, st, i])
                continue
            cands = K.candidates(t.space())
            texts = [x["text"] for x in cands]
            fix = t.true_fix()
            if fix not in texts:
                continue
            out[st].append({"ident": [cond, st, i], "cands": cands, "cold": K.order_cold(cands), "fix": texts.index(fix)})
    return out, skipped


def run(seeds=SEEDS, conds=CONDS):
    check_pins()
    for d in (GEN, KP, ECUM):
        sys.path.insert(0, d)
    import generate as G
    import interleave as IL
    import kp_common as K
    import m3_task as T
    rows, skipped = [], []
    for seed in seeds:
        for cond in conds:
            ch, sk = chain(G, K, T, seed, cond)
            skipped += [[seed] + x for x in sk]
            for j in STAGES[1:]:
                train = [t["cands"][t["fix"]] for s in STAGES if s < j for t in ch[s]]
                if not train or not ch[j]:
                    continue
                for t in ch[j]:
                    cc = [t["cands"][i] for i in t["cold"]]
                    fpos = list(t["cold"]).index(t["fix"])
                    sc = scores(train, cc)
                    g = {k: gain(IL.interleave, len(cc), fpos, order(v)) for k, v in sc.items()}
                    rows.append({"seed": seed, "cond": cond, "cycle": j, "task": t["ident"], "n_train": len(train),
                                 **g, "D": g["BACKOFF"] - g["BO_IND"]})
    return rows, skipped


def sign_test(rows):
    """Second reading (reported, not a decision rule): exact two-sided sign test across the chain means of D."""
    cl = {}
    for r in rows:
        cl.setdefault((r["seed"], r["cond"]), []).append(r["D"])
    means = [sum(v) / len(v) for v in cl.values()]
    pos, neg = sum(m > 0 for m in means), sum(m < 0 for m in means)
    n = pos + neg
    k = min(pos, neg)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return {"chains": len(means), "positive": pos, "negative": neg, "p_two_sided": round(p, 4)}


def summarise(rows):
    n = len(rows)
    mean_d = sum(r["D"] for r in rows) / n
    sd = math.sqrt(sum((r["D"] - mean_d) ** 2 for r in rows) / (n - 1)) if n > 1 else 0.0
    lo, hi = cluster_boot(rows)
    per = {}
    for c in sorted({r["cond"] for r in rows}):
        rs = [r for r in rows if r["cond"] == c]
        per[c] = {k: round(sum(r[k] for r in rs) / len(rs), 4) for k in ("BACKOFF", "BO_IND", "FIRST", "D")}
        per[c]["n"] = len(rs)
    return {"n_tasks": n, "mean_D": round(mean_d, 4), "sd_D": round(sd, 4), "ci90_cluster": [lo, hi],
            "verdict": verdict(mean_d, lo), "per_cond": per, "alpha": ALPHA, "sign_test_chains": sign_test(rows),
            "kind_share_beta": KIND_SHARE_BETA}


def self_test():
    tr = [{"shape": 1, "kind": "a", "vrule": "x"}, {"shape": 1, "kind": "a", "vrule": "x"},
          {"shape": 1, "kind": "b", "vrule": "y"}]
    cc = [{"shape": 1, "kind": "a", "vrule": "y"}, {"shape": 1, "kind": "a", "vrule": "x"},
          {"shape": 1, "kind": "b", "vrule": "x"}, {"shape": 2, "kind": "a", "vrule": "x"}]
    s = scores(tr, cc)
    # the joint count puts (a, x) first; the independence control spreads it over (a, y) and (b, x)
    assert order(s["BACKOFF"])[0] == 1
    assert abs(s["BO_IND"][0] - (2 * 1 / 3 + ALPHA * 3 * 2 / (11 * 9))) < 1e-12
    assert s["BACKOFF"][3] == s["BO_IND"][3] == ALPHA * 1 / (8 * 6)  # unseen shape: first-order prior only
    # same per-shape marginals, different pairing: BO_IND (no joint information) is unchanged, BACKOFF changes
    tr2 = [{"shape": 1, "kind": "a", "vrule": "y"}, {"shape": 1, "kind": "a", "vrule": "x"},
           {"shape": 1, "kind": "b", "vrule": "x"}]
    s2 = scores(tr2, cc)
    assert all(abs(p - q) < 1e-12 for p, q in zip(s["BO_IND"], s2["BO_IND"]))
    assert any(abs(p - q) > 1e-9 for p, q in zip(s["BACKOFF"], s2["BACKOFF"]))
    rows = [{"seed": s_, "cond": "E1", "D": d} for s_, d in ((1, 0.5), (1, 0.3), (2, 0.4), (3, 0.2))]
    lo, hi = cluster_boot(rows)
    assert 0 < lo <= hi
    assert verdict(-0.1, 0.1) == "DOES NOT SUPPORT" and verdict(0.1, 0.01) == "SUPPORTS" and verdict(0.1, -0.01) == "INCONCLUSIVE"
    st = sign_test([{"seed": i, "cond": "E1", "D": d} for i, d in enumerate((0.1, 0.2, -0.1, 0.3))])
    assert st == {"chains": 4, "positive": 3, "negative": 1, "p_two_sided": 0.625}, st
    print("backoff_test self-test: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--smoke", action="store_true", help="plumbing check on burned seed 5, E5, stages 1-2; prints no numbers")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.smoke:
        global STAGES, IDXS
        STAGES, IDXS = (1, 2), (0, 1, 2)
        rows, _ = run(seeds=(5,), conds=("E5",))
        assert rows and all(math.isfinite(r[k]) for r in rows for k in ("BACKOFF", "BO_IND", "FIRST", "D"))
        print(f"backoff_test smoke: ok ({len(rows)} rows, values not shown)")
        return 0
    if not a.out:
        ap.error("--out or --self-test")
    rows, skipped = run()
    res = {"summary": summarise(rows), "skipped_draws": skipped, "rows": rows}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    print(json.dumps(res["summary"], indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
