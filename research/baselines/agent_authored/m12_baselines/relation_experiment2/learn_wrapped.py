#!/usr/bin/env python3
"""Step 1 of relation experiment 2: run the relation learner (read-only import, commit 13e9e67, registered variant) on wrapped ordinary inputs of M3 DEVELOPMENT tasks
(E1, family part D, task seed 3, 8 tasks per (kind, layout), 60 messages each, one lineage per task). Evaluation tasks use seed 11. No hidden record is read."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "relation_learner")); sys.path.insert(0, os.path.join(ENG, "m3_generator")); sys.path.insert(0, HERE)
import relation_learner as R
import generate as G
import family as F


def main(out, seed=3, tasks=8, msgs=60):
    rep = {"learner_commit": "13e9e67", "learner_sha256": hashlib.sha256(open(os.path.join(ENG, "relation_learner", "relation_learner.py"), "rb").read()).hexdigest(),
           "seed": seed, "datasets": {}}
    pool = {}
    idx = 0
    while idx < 600 and not all(len(pool.get(L, [])) >= tasks for L in ("L1", "L2", "L3", "L4")):
        idx += 1
        try:
            t = G.draw("E1", 1, idx, seed, "D")
        except Exception:
            continue
        pool.setdefault(t.family[0], [])
        if len(pool[t.family[0]]) < tasks:
            pool[t.family[0]].append((idx, list(t.ordinary)[:msgs]))
    for kind in F.KINDS:
        for L in ("L1", "L2", "L3", "L4"):
            views = []
            for idx, ms in pool[L]:
                for m in ms:
                    w = F.wrap(kind, m)
                    if w is not None:
                        views.append(("task%d" % idx, w, w, len(views)))
            rels = R.mine(views, True, return_rejected=True)
            rep["datasets"][kind + "|" + L] = {"views": len(views), "relations": rels}
            print(kind, L, len(views), [(r["status"], r["spec"]["type"], r["spec"]["target"], r["spec"].get("family")) for r in rels], flush=True)
    json.dump(rep, open(out, "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "learned_wrapped.json"))
