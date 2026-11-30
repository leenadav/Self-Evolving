#!/usr/bin/env python3
"""Build the K-prior store from the learning seed: a cold (space-order) run on n_learn M3 development tasks; the components of the first candidate
the dev gate accepted on each task are counted. Writes store.json and store.json.sha256.
  python3 -B learn_store.py --seed 11 --n-learn 200 --out store.json"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kp_common as K


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--n-learn", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = K.now()
    counts = K.empty_counts(); tasks = []; idx = infeasible = 0; checks = submits = 0; n_acc = 0
    while len(tasks) < a.n_learn and idx < 4 * a.n_learn:
        idx += 1
        try:
            t = K.draw(idx, a.seed)
        except K.T.Infeasible:
            infeasible += 1; continue
        cands = K.candidates(t.space()); g = K.Gate(t, cands)
        r = K.run_order(g, K.order_cold(cands))
        checks += r["check_calls"]; submits += r["submit_calls"]
        rec = dict(K.task_id(t), index=idx, N=len(cands), check_calls=r["check_calls"], accepted=r["accepted"])
        if r["accepted"]:
            comp = cands[r["accepted_index"]]
            K.add_accept(counts, comp); n_acc += 1
            rec["accepted_components"] = {k: comp[k] for k in ("template", "shape", "kind", "vrule", "off", "tags")}
        tasks.append(rec)
        print(idx, t.key, list(t.recipe), len(cands), r["check_calls"], r["accepted"], round(K.now() - t0), flush=True)
    store = {"schema": "kprior-store/1", "alpha": K.ALPHA, "factorisation": "P(template) * P(vrule | shape) * P(off)",
             "learn": {"condition": K.COND, "stage": K.STAGE, "part": K.PART, "seed": a.seed, "n_learn": len(tasks), "n_accepted": n_acc,
                       "infeasible_draws": infeasible, "check_cap": K.CHECK_CAP},
             "counts": counts,
             "vocab": {"template": K.vocab_template(), "vrule_given_shape": {str(k): K.vocab_vrule(k) for k in sorted(K.KIND_SETS)}, "off": K.VOCAB_OFF},
             "build_compute": {"wall_seconds": round(K.now() - t0, 1), "check_calls": checks, "submit_calls": submits},
             "learn_tasks": tasks}
    with open(a.out, "w") as f:
        json.dump(store, f, indent=1, sort_keys=True)
    h = K.sha256_file(a.out)
    with open(a.out + ".sha256", "w") as f:
        f.write("%s  %s\n" % (h, os.path.basename(a.out)))
    print("store", a.out, h, "accepted", n_acc, "of", len(tasks))


if __name__ == "__main__":
    main()
