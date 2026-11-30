#!/usr/bin/env python3
"""Joint-table store against the factorised K-prior store, at 800 E1 fixes, used on E3 (and E1). Prereg: PREREG_JVF.md.

Python 3.9, standard library only, LLM off, no network. Public M3 generator, family part D, development seeds only.
No key, sealed table or *.hidden directory is read.

  python3 -B jvf.py learn --n 800 --out results/learn.json      true-fix components of the first n E1 tasks, seed 11
  python3 -B jvf.py eval --learn results/learn.json --out results/eval.json
  python3 -B jvf.py --self-test

Both stores use the same learning tasks, the same symmetric pseudo-count alpha = 1 and the same offset factor.
  FACT : P(template) * P(vrule | key) * P(off)             (kp_common.log_pp, the store #229 ran)
  JOINT: P(key) * P(kind, vrule | key) * P(off)            (the recipe table learned jointly)
Cost proxy: the 1-based rank of the task's true fix in each order (M11, section 1); gain = log2 rank_COLD - log2 rank_store.
Evaluation tasks: the 100 committed evaluation tasks of #229 (seed 13) for E3 and E1, rebuilt from the public generator.
"""
import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KP = os.path.join(HERE, "..", "kprior")
sys.path.insert(0, os.path.abspath(KP))
import kp_common as K  # noqa: E402

ALPHA = 1.0
LEARN_SEED, EVAL_SEED = 11, 13
BOOT, BOOT_SEED = 10000, 20261129


def learn(n):
    out, idx = [], 0
    while len(out) < n and idx < 4 * n:
        idx += 1
        try:
            t = K.draw(idx, LEARN_SEED, "E1")
        except K.T.Infeasible:
            continue
        tf = t.true_fix()
        m = [x for x in K.candidates(t.space()) if x["text"] == tf]
        if m:
            out.append(dict({k: m[0][k] for k in ("template", "shape", "kind", "vrule", "off")}, index=idx))
    return out


def fact_counts(comps):
    c = K.empty_counts()
    for x in comps:
        K.add_accept(c, x)
    return c


def joint_counts(comps):
    c = {"key": {}, "recipe": {}, "off": {}}
    for x in comps:
        k = str(x["shape"])
        c["key"][k] = c["key"].get(k, 0) + 1
        r = c["recipe"].setdefault(k, {})
        rk = x["kind"] + "|" + x["vrule"]
        r[rk] = r.get(rk, 0) + 1
        c["off"][x["off"]] = c["off"].get(x["off"], 0) + 1
    return c


def joint_lp(c, x, alpha=ALPHA):
    keys = sorted(K.KIND_SETS)
    k = str(x["shape"])
    lk = math.log((c["key"].get(k, 0) + alpha) / (sum(c["key"].values()) + alpha * len(keys)))
    vocab = len(K.admissible(x["shape"]))
    r = c["recipe"].get(k, {})
    lr = math.log((r.get(x["kind"] + "|" + x["vrule"], 0) + alpha) / (sum(r.values()) + alpha * vocab))
    lo = math.log((c["off"].get(x["off"], 0) + alpha) / (sum(c["off"].values()) + alpha * len(K.VOCAB_OFF)))
    return lk + lr + lo


def rank_of(scores, j):
    order = sorted(range(len(scores)), key=lambda i: (-round(scores[i], 12), i))
    return order.index(j) + 1


def rows_path(cond):
    return os.path.join(KP, "results", "rows.json" if cond == "E1" else "rows_%s.json" % cond)


def evaluate(comps, cond):
    fc, jc = fact_counts(comps), joint_counts(comps)
    rows = json.load(open(rows_path(cond)))["rows"]
    out = []
    for r in rows:
        t = K.draw(r["index"], EVAL_SEED, cond)
        c = K.candidates(t.space())
        j = [x["text"] for x in c].index(r["true_fix"])
        rf = rank_of([K.log_pp(fc, x) for x in c], j)
        rj = rank_of([joint_lp(jc, x) for x in c], j)
        out.append({"index": r["index"], "N": len(c), "rank_cold": j + 1, "rank_fact": rf, "rank_joint": rj,
                    "gain_fact": math.log2(j + 1) - math.log2(rf), "gain_joint": math.log2(j + 1) - math.log2(rj)})
    return out


def boot_ci(xs, seed=BOOT_SEED, b=BOOT):
    rng = random.Random(seed)
    n = len(xs)
    ms = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
    return ms[int(0.05 * b)], ms[int(0.95 * b) - 1]  # one-sided 95 % bounds (lower, upper)


def summarise(ev):
    d = [e["gain_joint"] - e["gain_fact"] for e in ev]
    s = {"n": len(ev), "mean_gain_fact": sum(e["gain_fact"] for e in ev) / len(ev),
         "mean_gain_joint": sum(e["gain_joint"] for e in ev) / len(ev), "mean_diff_joint_minus_fact": sum(d) / len(d)}
    s["diff_lb95"], s["diff_ub95"] = boot_ci(d)
    s["joint_gain_lb95"], s["joint_gain_ub95"] = boot_ci([e["gain_joint"] for e in ev])
    return s


def verdict(e3, e1):
    if e3["diff_ub95"] < 0 and e1["diff_lb95"] > 0 and e3["mean_gain_joint"] <= 0:
        return "SUPPORTED"
    if e3["mean_diff_joint_minus_fact"] >= 0:
        return "FALSIFIED"
    return "INCONCLUSIVE"


def self_test():
    comps = [{"template": "s1.add-literal", "shape": 1, "kind": "add-literal", "vrule": "v-next", "off": "0"}] * 5
    jc = joint_counts(comps)
    a = joint_lp(jc, comps[0])
    b = joint_lp(jc, dict(comps[0], vrule="v-doc"))
    assert a > b, (a, b)
    assert rank_of([0.0, 1.0, 0.5], 0) == 3
    lo, hi = boot_ci([1.0] * 20)
    assert lo == hi == 1.0
    e = {"diff_ub95": -0.1, "diff_lb95": 0.2, "mean_gain_joint": -0.2, "mean_diff_joint_minus_fact": -0.5}
    assert verdict(e, e) == "SUPPORTED"
    print("jvf self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--n", type=int, default=800)
    ap.add_argument("--learn")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.cmd == "learn":
        comps = learn(a.n)
        json.dump({"seed": LEARN_SEED, "condition": "E1", "n": len(comps), "components": comps}, open(a.out, "w"), indent=1)
        print("learned", len(comps))
    elif a.cmd == "eval":
        comps = json.load(open(a.learn))["components"]
        res = {}
        for cond in ("E3", "E1"):
            ev = evaluate(comps, cond)
            res[cond] = {"summary": summarise(ev), "tasks": ev}
            print(cond, json.dumps(res[cond]["summary"]))
        res["verdict"] = verdict(res["E3"]["summary"], res["E1"]["summary"])
        json.dump(res, open(a.out, "w"), indent=1)
        print("verdict", res["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
