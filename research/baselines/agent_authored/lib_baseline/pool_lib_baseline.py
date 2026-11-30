"""Pools the per-pool lib_baseline result files (sealed pools 5-8) into the aggregate the addendum asks for.
Run from the frozen script directory (it imports lib_baseline.boot unchanged, which imports library.py).
Releases aggregates only: per pool and pooled medians, covered counts, void flag, and the k_pass distribution (k=1, k>1). No per-task rows.
With no arguments it self-tests on the committed demo result.
Usage: env -i python3 -B pool_lib_baseline.py --out OUT P5.json P6.json P7.json P8.json   (self-test: --self-test FILE)
"""
import argparse, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
import lib_baseline as LB


def lg(x):
    return math.log2(x)


def gains(rows):
    b = [r for r in rows if r["freq_holdout"] and r["plain_holdout"]]
    return ([r["random_mean_log2"] - lg(r["freq"]) for r in b], [r["countshuf_mean_log2"] - lg(r["freq"]) for r in b], b)


def med(v):
    s = sorted(v)
    return s[len(s) // 2] if s else None


def pool(files):
    per, GR, GC, K1, KM = {}, [], [], 0, 0
    for f in files:
        d = json.load(open(f))
        rows = list(d["tasks"].values())
        void = d["summary"].get("ref_mismatch", 0) > 0
        gr, gc, b = gains(rows)
        k1 = sum(1 for r in b if r["k_pass"] == 1); km = len(b) - k1
        per[f] = {"void": void, "covered": len(b), "median_vs_random": med(gr), "median_vs_countshuf": med(gc), "k1": k1, "k_gt1": km}
        if not void:
            GR += gr; GC += gc; K1 += k1; KM += km
    out = {"pools": per, "pooled_covered": len(GR), "k1": K1, "k_gt1": KM}
    if GR:
        out["vs_random"] = {"median": med(GR), **LB.boot(GR)}
        out["vs_countshuf"] = {"median": med(GC), **LB.boot(GC)}
        out["thresholds_met"] = bool(med(GR) >= 2 and LB.boot(GR)["median_ci90"][0] > 1 and med(GC) >= 1)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--self-test", action="store_true"); ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    if not a.files:  # no arguments (CI auto-run): self-test on the committed demo result
        a.self_test, a.files = True, [os.path.join(HERE, "results", "lib_baseline_demo.json")]
    r = pool(a.files)
    if a.self_test:
        assert r["pooled_covered"] == 13 and r["k1"] == 13, r
        print("pool self-test: ok", json.dumps(r["vs_random"]["median"]))
        return 0
    json.dump(r, open(a.out, "x"), indent=1, sort_keys=True); print(json.dumps(r, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
