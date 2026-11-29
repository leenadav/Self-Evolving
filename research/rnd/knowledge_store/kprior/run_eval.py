#!/usr/bin/env python3
"""Run the four arms (COLD, KPRIOR, SHUFFLED, MIXTURE) on the evaluation seed. Phase 1 builds every evaluation task and runs the IC-1 identity
check (does KPRIOR's order differ from COLD's?) before any check or submit call; it stops if the orders are identical on every task.
Phase 2 walks each arm's order with the task's own check and submit gates (cached: both are deterministic). Harm is computed on the analysis side.
  python3 -B run_eval.py --store store.json --seed 13 --n-eval 100 --out results/rows.json --ic1-out results/ic1.json [--condition E3]
The store is always learned on E1; --condition E2, E3 or E4 is the table-shift check (prereg amendment A1)."""
import argparse, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kp_common as K

ARMS = ("COLD", "KPRIOR", "SHUFFLED", "MIXTURE")
MIX_W, MIX_SEEDS, SHUFFLE_SEED = 0.5, 5, 20261129


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--n-eval", type=int, required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--ic1-out", required=True)
    ap.add_argument("--condition", default=K.COND, choices=("E1", "E2", "E3", "E4"))
    a = ap.parse_args()
    store = json.load(open(a.store)); counts = store["counts"]
    assert a.seed != store["learn"]["seed"], "evaluation seed must differ from the learning seed"
    seen = {(tuple(r["family"]), r["task_seed"]) for r in store["learn_tasks"]}
    sh = K.shuffled_counts(counts, SHUFFLE_SEED)
    t0 = K.now()
    # ---- phase 1: build tasks, IC-1
    tasks, idx, infeasible, overlap = [], 0, 0, 0
    while len(tasks) < a.n_eval and idx < 4 * a.n_eval:
        idx += 1
        try:
            t = K.draw(idx, a.seed, a.condition)
        except K.T.Infeasible:
            infeasible += 1; continue
        if (tuple(t.family), t.seed) in seen:
            overlap += 1; continue
        tasks.append((idx, t))
    ic = []
    for idx, t in tasks:
        c = K.candidates(t.space())
        oc, ok = K.order_cold(c), K.order_prior(c, counts)
        ic.append({"index": idx, "N": len(c), "differs": oc != ok, "first_differing_position": next((p + 1 for p, (x, y) in enumerate(zip(oc, ok)) if x != y), None)})
    n_diff = sum(r["differs"] for r in ic)
    ic1 = {"n_tasks": len(ic), "n_differ": n_diff, "pass": n_diff > 0, "built_at": K.now(), "rows": ic}
    json.dump(ic1, open(a.ic1_out, "w"), indent=1)
    print("IC-1: KPRIOR order differs from COLD on %d of %d tasks" % (n_diff, len(ic)), flush=True)
    if not n_diff:
        print("IC-1 failed: KPRIOR is identical to COLD by construction; stopping before evaluation"); sys.exit(2)
    # ---- phase 2: the arms
    rows = []
    t_eval0 = K.now()
    for idx, t in tasks:
        cands = K.candidates(t.space()); g = K.Gate(t, cands)
        texts = [c["text"] for c in cands]
        tf = t.true_fix()
        orders = {"COLD": [K.order_cold(cands)], "KPRIOR": [K.order_prior(cands, counts)], "SHUFFLED": [K.order_prior(cands, sh)],
                  "MIXTURE": [K.order_mixture(cands, counts, MIX_W, random.Random("mix|%d|%d|%d" % (a.seed, idx, r))) for r in range(MIX_SEEDS)]}
        row = dict(K.task_id(t), index=idx, N=len(cands), true_fix=tf, arms={})
        for arm in ARMS:
            res = []
            for od in orders[arm]:
                r = K.run_order(g, od)
                r["true_fix_position"] = (od.index(texts.index(tf)) + 1) if tf in texts else None
                r["harm_first_wrong_pass"] = K.harm(t, texts[r["first_wrong_pass"]]) if r["first_wrong_pass"] is not None else 0.0
                r["accepted_text"] = texts[r["accepted_index"]] if r["accepted"] else None
                res.append(r)
            row["arms"][arm] = res
        row["gate_evals"] = {"check": g.n_check_eval, "submit": g.n_submit_eval}
        rows.append(row)
        print(idx, t.key, list(t.recipe), len(cands), {k: [x["check_calls"] if x["accepted"] else "cens" for x in v] for k, v in row["arms"].items()},
              round(K.now() - t0), flush=True)
    out = {"schema": "kprior-eval/1", "condition": a.condition, "stage": K.STAGE, "part": K.PART, "seed": a.seed, "store_sha256": K.sha256_file(a.store),
           "check_cap": K.CHECK_CAP, "submit_budget": K.G.QUERY_BUDGET, "mixture": {"w": MIX_W, "seeds": MIX_SEEDS}, "shuffle_seed": SHUFFLE_SEED,
           "infeasible_draws": infeasible, "overlap_with_learning_skipped": overlap, "eval_started_at": t_eval0, "wall_seconds": round(K.now() - t0, 1),
           "rows": rows}
    json.dump(out, open(a.out, "w"), indent=1)
    print("wrote", a.out, len(rows), "tasks")


if __name__ == "__main__":
    main()
