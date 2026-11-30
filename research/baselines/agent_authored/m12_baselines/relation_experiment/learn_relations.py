#!/usr/bin/env python3
"""Step 1 of the relation experiment: run the relation learner (read-only import, commit 13e9e67) on ordinary inputs of M3 DEVELOPMENT tasks
(family part D, seed 1, 8 tasks per layout, one lineage per task) and write the admitted relations per layout. No hidden record is read.
Evaluation tasks use another seed, so the learner never sees an evaluation task."""
import json, os, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "relation_learner")); sys.path.insert(0, os.path.join(ENG, "m3_generator"))
import adapters, relation_learner as R

def main(out):
    ds = adapters.m3_datasets(layouts=("L1", "L2", "L3", "L4"), tasks_per_layout=8, n_msgs=60, seed=1)
    rep = {"learner_commit": "13e9e67", "learner_sha256": hashlib.sha256(open(os.path.join(ENG, "relation_learner", "relation_learner.py"), "rb").read()).hexdigest(), "layouts": {}}
    for name, (views, intra) in sorted(ds.items()):
        rels = R.mine(views, intra, return_rejected=True)
        rep["layouts"][name[3:]] = {"views": len(views), "relations": rels}
        print(name, len(views), [(r["status"], r["spec"]["type"], r["spec"]["target"]) for r in rels])
    json.dump(rep, open(out, "w"), indent=1, default=str)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "learned_relations.json"))
