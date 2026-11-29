#!/usr/bin/env python3
"""Step 1 of relation experiment 3 (dev seed 3, 8 tasks per layout, 60 valid messages each, one lineage per task; evaluation tasks use seed 11).
For every (kind, layout): (a) the current relation learner (read-only import, commit 13e9e67, registered variant) -> learned3.json;
(b) the primitive-composition search (primsearch.py) -> discovered3.json, with its evaluation count (the compute charge) and a position-shuffled placebo run."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "relation_learner")); sys.path.insert(0, os.path.join(ENG, "m3_generator")); sys.path.insert(0, HERE)
import relation_learner as R
import generate as G
import task3 as T3
import primsearch as P


def dev_pool(seed=3, tasks=8, msgs=60):
    pool, idx = {}, 0
    while idx < 600 and not all(len(pool.get(L, [])) >= tasks for L in ("L1", "L2", "L3", "L4")):
        idx += 1
        try:
            t = G.draw("E1", 1, idx, seed, "D")
        except Exception:
            continue
        pool.setdefault(t.family[0], [])
        if len(pool[t.family[0]]) < tasks:
            pool[t.family[0]].append((idx, list(t.ordinary)[:msgs]))
    return pool


def main(outdir):
    pool = dev_pool()
    learned, disc = {}, {}
    for kind in T3.KINDS:
        for L in ("L1", "L2", "L3", "L4"):
            views = []
            for idx, ms in pool[L]:
                for m in ms:
                    w = T3.wrap(kind, m)
                    if w is not None:
                        views.append(("task%d" % idx, w))
            key = kind + "|" + L
            learned[key] = R.mine([(l, w, w, i) for i, (l, w) in enumerate(views)], True, return_rejected=True)
            c = [0]; found = P.search(views, c)
            c2 = [0]; plac = P.search(views, c2, shuffle_positions=True)
            disc[key] = {"views": len(views), "found": found[:5], "n_found": len(found), "evals": c[0], "placebo_found": plac[:5], "placebo_n": len(plac), "placebo_evals": c2[0]}
            print(key, len(views), "learner:", [(r["status"], r["spec"]["type"], r["spec"].get("family")) for r in learned[key]], "| search:", found[:1], c[0], "| placebo:", len(plac), flush=True)
    json.dump({"learner_commit": "13e9e67", "datasets": {k: {"relations": v} for k, v in learned.items()}}, open(os.path.join(outdir, "learned3.json"), "w"), indent=1, default=str)
    json.dump(disc, open(os.path.join(outdir, "discovered3.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results"))
