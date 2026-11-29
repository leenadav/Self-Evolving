#!/usr/bin/env python3
"""Analysis of the K-prior experiment, exactly as pre-registered in PREREG_KPRIOR.md. Standard library only.
  python3 -B analyse.py results/rows.json --store store.json > results/analysis.txt   |   python3 -B analyse.py --self-test"""
import json, math, random, statistics as st, sys

ARMS = ("COLD", "KPRIOR", "SHUFFLED", "MIXTURE")
BOOT, BOOT_SEED = 10000, 20261129


def cost(x, cap):
    """Check calls to the first accepted candidate; a run with no accept within the cap is censored at the cap."""
    return x["check_calls"] if x["accepted"] else cap


def per_task(rows, arm, f):
    return [sum(f(x) for x in r["arms"][arm]) / len(r["arms"][arm]) for r in rows]


def boot_ci(d):
    rng = random.Random(BOOT_SEED); n = len(d)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT) - 1]


def paired(rows, a1, a2, cap):
    """mean over tasks of log2 cost(a1) - log2 cost(a2), with a 95 % bootstrap CI. Positive: a2 is cheaper."""
    L = lambda x: math.log2(cost(x, cap))
    d = [p - q for p, q in zip(per_task(rows, a1, L), per_task(rows, a2, L))]
    lo, hi = boot_ci(d)
    return {"n": len(d), "mean": sum(d) / len(d), "lo": lo, "hi": hi}


def verdict(ck, sk):
    if ck["mean"] >= 0.5 and ck["lo"] > 0 and sk["lo"] > 0:
        return "HELPS"
    if ck["hi"] < 0:
        return "HURTS"
    return "NO DETECTABLE EFFECT"


def analyse(doc, store=None):
    rows, cap = doc["rows"], doc["check_cap"]
    out = ["# K-prior analysis (%d evaluation tasks, seed %s, check cap %d)" % (len(rows), doc.get("seed"), cap), ""]
    out.append("N (space size): median %s, min %s, max %s" % (st.median(r["N"] for r in rows), min(r["N"] for r in rows), max(r["N"] for r in rows)))
    out.append("")
    out.append("| arm | mean log2 checks (restricted) | restricted mean checks | median checks | coverage within cap | mean submits | mean harm | median true-fix position |")
    out.append("|---|---|---|---|---|---|---|---|")
    table = {}
    for arm in ARMS:
        lg = st.mean(per_task(rows, arm, lambda x: math.log2(cost(x, cap))))
        rm = st.mean(per_task(rows, arm, lambda x: cost(x, cap)))
        md = st.median(per_task(rows, arm, lambda x: cost(x, cap)))
        cv = st.mean(per_task(rows, arm, lambda x: 1.0 if x["accepted"] else 0.0))
        sb = st.mean(per_task(rows, arm, lambda x: x["submit_calls"]))
        hm = st.mean(per_task(rows, arm, lambda x: x["harm_first_wrong_pass"] or 0.0))
        tfp = [p for p in per_task(rows, arm, lambda x: x["true_fix_position"] or float("nan")) if p == p]
        table[arm] = {"mean_log2": lg, "restricted_mean": rm, "median": md, "coverage": cv, "submits": sb, "harm": hm}
        out.append("| %s | %.3f | %.1f | %.1f | %.3f | %.2f | %.5f | %s |" % (arm, lg, rm, md, cv, sb, hm, st.median(tfp) if tfp else "n/a"))
    out.append("")
    res = {}
    for a1, a2 in (("COLD", "KPRIOR"), ("SHUFFLED", "KPRIOR"), ("COLD", "SHUFFLED"), ("COLD", "MIXTURE"), ("MIXTURE", "KPRIOR")):
        p = paired(rows, a1, a2, cap); res[a1 + "-" + a2] = p
        out.append("paired mean log2 cost(%s) - log2 cost(%s) = %.3f bits, 95%% CI [%.3f, %.3f], n=%d (positive: %s cheaper)" % (a1, a2, p["mean"], p["lo"], p["hi"], p["n"], a2))
    ck, sk = res["COLD-KPRIOR"], res["SHUFFLED-KPRIOR"]
    v = verdict(ck, sk)
    se = (ck["hi"] - ck["lo"]) / 3.92
    out.append("")
    worse = sum(1 for a, b in zip(per_task(rows, "COLD", lambda x: cost(x, cap)), per_task(rows, "KPRIOR", lambda x: cost(x, cap))) if b > a)
    worse_m = sum(1 for a, b in zip(per_task(rows, "COLD", lambda x: cost(x, cap)), per_task(rows, "MIXTURE", lambda x: cost(x, cap))) if b > a)
    out.append("tasks where KPRIOR costs more checks than COLD: %d of %d; MIXTURE (mean of seeds) more than COLD: %d of %d" % (worse, len(rows), worse_m, len(rows)))
    if store is not None:
        c = store["counts"]
        nz = len(c["template"]) + sum(len(v) for v in c["vrule_given_shape"].values()) + len(c["off"])
        out.append("store: %d accepted fixes from %d learning tasks (seed %s), %d non-zero counts, %d bytes of counts JSON; build compute %s" % (
            store["learn"]["n_accepted"], store["learn"]["n_learn"], store["learn"]["seed"], nz, len(json.dumps(c, sort_keys=True)), json.dumps(store["build_compute"])))
    out.append("smallest effect detectable at this n (about 2.8 x SE) = %.3f bits" % (2.8 * se))
    out.append("")
    out.append("verdict: " + v)
    return "\n".join(out), v, res, table


def self_test():
    def mk(c, k, s, m):
        arm = lambda v: [{"check_calls": v, "accepted": v <= 100, "submit_calls": 1, "harm_first_wrong_pass": 0.0, "true_fix_position": v}]
        return {"N": 1000, "arms": {"COLD": arm(c), "KPRIOR": arm(k), "SHUFFLED": arm(s), "MIXTURE": arm(m) * 2}}
    doc = lambda rows: {"rows": rows, "check_cap": 100, "seed": 0}
    assert analyse(doc([mk(64, 4 + i % 3, 64, 8) for i in range(30)]))[1] == "HELPS"
    assert analyse(doc([mk(64, 64, 64, 64) for _ in range(30)]))[1] == "NO DETECTABLE EFFECT"
    assert analyse(doc([mk(4, 64 + i % 3, 64, 8) for i in range(30)]))[1] == "HURTS"
    # KPRIOR helps over COLD but not over the placebo: not HELPS
    assert analyse(doc([mk(64, 4 + i % 3, 4 + (i + 1) % 3, 8) for i in range(30)]))[1] == "NO DETECTABLE EFFECT"
    # small effect (0.2 bits) with tight CI: not HELPS
    assert analyse(doc([mk(10, 9 - i % 2, 64, 8) for i in range(30)]))[1] == "NO DETECTABLE EFFECT"
    # censoring: an unaccepted run counts at the cap
    assert cost({"check_calls": 7, "accepted": False}, 100) == 100
    print("self-test ok")


def main(argv):
    path = argv[0]
    store = json.load(open(argv[argv.index("--store") + 1])) if "--store" in argv else None
    print(analyse(json.load(open(path)), store)[0])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main(sys.argv[1:])
