#!/usr/bin/env python3
"""Placebo decomposition for every registered E-CUM representation (independently agent-authored, not human-authored).
Same chains as decomp.py (public M3 dev, seeds 5/11/17, E1-E4, cycles 2-4, IRRELEVANT = E5 chain truncated to SELF's size), but through
representations.R. SHUFFLED is the mean over 20 shuffle seeds per task and, separately, the single committed seed 20261129.
  ECUM_DIR=<dir with representations.py> python3 -B decomp_rep.py --out results/decomp_rep.json [--reps kentries/1,kjoint/1]
"""
import argparse, json, math, os, random, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "ecum_guard_audit"))
import decomp as D, audit as A, rep_audit as RA

def run(R, AL, rep, seeds, conds, stages=(1, 2, 3, 4), idxs=tuple(range(10)), irr_cond="E5"):
    K = A.load_kp(); tmp = tempfile.mkdtemp(); rows = []
    def g(t, sb):
        cc = [t["cands"][j] for j in t["cold"]]; fpos = list(t["cold"]).index(t["fix"])
        return math.log2((fpos + 1) / (R.arm_order(rep, cc, sb).index(fpos) + 1))
    try:
        for seed in seeds:
            irr = D.chain_tasks(K, seed, irr_cond, list(stages), list(idxs))
            for cond in conds:
                ch = D.chain_tasks(K, seed, cond, list(stages), list(idxs))
                for j in stages[1:]:
                    train = [t["cands"][t["fix"]] for s in stages if s < j for t in ch[s]]
                    if not train or not ch[j]: continue
                    sb = RA.build_store(R, AL, rep, train, tmp)
                    ifx = [t["cands"][t["fix"]] for s in stages if s < j for t in irr[s]][:len(train)]
                    ib = RA.build_store(R, AL, rep, ifx, tmp) if ifx else None
                    shs = [rep.shuffle(sb, s) for s in D.SHUF_SEEDS]; one = rep.shuffle(sb, 20261129)
                    for t in ch[j]:
                        sg = [g(t, b) for b in shs]
                        rows.append({"SELF": g(t, sb), "SHUFFLED": D.mean(sg), "SHUFFLED_one_seed": g(t, one),
                                     "SHUFFLED_sd_over_seeds": (sum((x - D.mean(sg)) ** 2 for x in sg) / len(sg)) ** .5,
                                     "IRRELEVANT": g(t, ib) if ib else 0.0, "EMPTY": g(t, None), "seed": seed, "cond": cond, "cycle": j, "task": t["ident"]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rows

def summarise(rows):
    rng = random.Random(D.BSEED); b = {}
    for a in ("SELF", "SHUFFLED", "SHUFFLED_one_seed", "IRRELEVANT", "EMPTY"):
        xs = [r[a] for r in rows]; b[a] = {"mean_bits": round(D.mean(xs), 4), "ci95": D.boot(xs, rng)}
    for nm, f in (("SELF - SHUFFLED (20-seed mean)", lambda r: r["SELF"] - r["SHUFFLED"]), ("SELF - SHUFFLED (committed seed)", lambda r: r["SELF"] - r["SHUFFLED_one_seed"]),
                  ("SELF - IRRELEVANT", lambda r: r["SELF"] - r["IRRELEVANT"])):
        xs = [f(r) for r in rows]; b[nm] = {"mean_bits": round(D.mean(xs), 4), "ci95": D.boot(xs, rng), "sd_per_task": round((sum((x - D.mean(xs)) ** 2 for x in xs) / len(xs)) ** .5, 3)}
    b["SHUFFLED_share_of_SELF"] = round(b["SHUFFLED"]["mean_bits"] / b["SELF"]["mean_bits"], 3)
    b["mean_sd_of_SHUFFLED_over_20_shuffle_seeds"] = round(D.mean([r["SHUFFLED_sd_over_seeds"] for r in rows]), 4); b["n_tasks"] = len(rows)
    return b

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--reps"); ap.add_argument("--seeds", default="5,11,17"); ap.add_argument("--conds", default="E1,E2,E3,E4")
    a = ap.parse_args(); R, AL, files = RA.load()
    out = {"interleave_py_sha256": RA.PIN, "ecum_files_sha256": files, "representations": {}}
    for nm in (a.reps.split(",") if a.reps else sorted(R.REGISTRY)):
        rows = run(R, AL, R.get(nm), [int(x) for x in a.seeds.split(",")], a.conds.split(","))
        out["representations"][nm] = {"summary": summarise(rows), "rows": rows}; print(nm, json.dumps(out["representations"][nm]["summary"], sort_keys=True), flush=True)
    json.dump(out, open(a.out, "w"), sort_keys=True)

if __name__ == "__main__":
    main()
