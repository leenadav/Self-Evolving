#!/usr/bin/env python3
"""Analysis for the relation experiment, exactly as pre-registered in PREREG_RELATION_EXPERIMENT.md. Standard library only.
  analyse.py results/rows.json > results/analysis.txt      |  analyse.py --self-test"""
import json, math, random, sys, statistics as st

CONDS = ("C0", "A", "B", "P")
BOOT, SEED = 10000, 20261129


def per_task(rows, cond, f):
    out = []
    for r in rows:
        vals = [f(x) for x in r["cond"][cond]]
        vals = [v for v in vals if v is not None]
        out.append(sum(vals) / len(vals) if vals else None)
    return out


def boot_ci(d):
    rng = random.Random(SEED)
    n = len(d)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT)]


def paired(rows, c1, c2, f):
    """mean of f(c1) - f(c2) per task, 95% bootstrap CI over tasks."""
    a, b = per_task(rows, c1, f), per_task(rows, c2, f)
    d = [x - y for x, y in zip(a, b) if x is not None and y is not None]
    if not d:
        return None
    m = sum(d) / len(d)
    lo, hi = boot_ci(d)
    return {"n": len(d), "mean": m, "lo": lo, "hi": hi}


def summary(rows, label):
    L2 = lambda x: math.log2(x["check_calls_to_accept"])
    cov = lambda x: 1.0 if x["check_calls_to_accept"] <= 100 and x["covered_in_Q"] else 0.0
    cov_s = lambda x: 1.0 if x["submits_to_accept"] <= 20 and x["covered_in_Q"] else 0.0
    harm = lambda x: x["harm_first_wrong_pass"] if x["harm_first_wrong_pass"] is not None else 0.0
    out = ["## %s (%d tasks)" % (label, len(rows))]
    out.append("N median %s, locally passing median %s" % (st.median(r["N"] for r in rows), st.median(r["n_pass"] for r in rows)))
    for c in CONDS:
        out.append("%s: mean log2 check calls %.3f, median check calls %s, coverage(<=100 checks) %.3f, coverage(<=20 submits) %.3f, mean harm %.5f, median true-fix position %s, mean probe evals %d" % (
            c, st.mean(per_task(rows, c, L2)), st.median(per_task(rows, c, lambda x: x["check_calls_to_accept"])),
            st.mean(per_task(rows, c, cov)), st.mean(per_task(rows, c, cov_s)), st.mean(per_task(rows, c, harm)),
            st.median([p for p in per_task(rows, c, lambda x: x["true_fix_position"]) if p is not None] or [float("nan")]),
            st.mean(per_task(rows, c, lambda x: x["probe_evals"]))))
    res = {}
    for a, b in (("A", "B"), ("P", "B"), ("A", "P"), ("C0", "A")):
        p = paired(rows, a, b, L2)
        res[a + "-" + b] = p
        out.append("paired mean log2(checks %s) - log2(checks %s) = %.3f bits, 95%% CI [%.3f, %.3f], n=%d (positive: %s is cheaper)" % (a, b, p["mean"], p["lo"], p["hi"], p["n"], b))
    cA, cB = st.mean(per_task(rows, "A", cov)), st.mean(per_task(rows, "B", cov))
    hA, hB = st.mean(per_task(rows, "A", harm)), st.mean(per_task(rows, "B", harm))
    ab, pb = res["A-B"], res["P-B"]
    if ab["mean"] >= 0.5 and ab["lo"] > 0 and pb["lo"] > 0 and cB >= cA and hB <= hA + 0.001:
        v = "RELATIONS HELP"
    elif ab["hi"] < 0:
        v = "RELATIONS HURT"
    else:
        v = "NO DETECTABLE EFFECT"
    se = (ab["hi"] - ab["lo"]) / 3.92
    out.append("verdict (%s): %s; smallest effect detectable at this n (about 2.8 x SE) = %.3f bits" % (label, v, 2.8 * se))
    return "\n".join(out), v


def main(path):
    doc = json.load(open(path)); rows = doc["rows"]
    prim = [r for r in rows if r["n_relations"] > 0]
    txt1, v1 = summary(prim, "PRIMARY: tasks whose layout has an admitted relation")
    txt2, v2 = summary(rows, "SECONDARY: all tasks")
    print(txt1); print(); print(txt2)
    print("\nprimary verdict: " + v1)


def self_test():
    mk = lambda a, b, p: {"N": 1000, "n_pass": 2, "n_relations": 1, "cond": {c: [{"check_calls_to_accept": v, "submits_to_accept": 1, "covered_in_Q": True, "harm_first_wrong_pass": None, "true_fix_position": v, "probe_evals": 0}] for c, v in (("C0", 500), ("A", a), ("B", b), ("P", p))}}
    rows = [mk(8, 1, 8) for _ in range(20)]
    assert summary(rows, "t")[1] == "RELATIONS HELP"
    rows = [mk(1, 1, 1) for _ in range(20)]
    assert summary(rows, "t")[1] == "NO DETECTABLE EFFECT"
    rows = [mk(1, 8, 8) for _ in range(20)]
    assert summary(rows, "t")[1] == "RELATIONS HURT"
    print("self-test ok")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main(sys.argv[1])
