#!/usr/bin/env python3
"""HC5: learned conditioning on open lab sessions and M3 development tasks (no condition handed in). Development data only."""
import argparse, json, time
import adapters, relation_learner as R, conditional as C
from run_open import LAB_MANIFESTS, LAB_FAMS


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--registered-leak", action="store_true")
    a = ap.parse_args()
    C.set_posthoc(not a.registered_leak)
    ds = adapters.m3_datasets(layouts=("L4", "L2"), tasks_per_layout=8)
    ds.update(adapters.lab_datasets(LAB_MANIFESTS, LAB_FAMS, cap=700))
    rep = {"selector_disjoint_from_target": not a.registered_leak, "datasets": {}}
    for name, (views, intra) in sorted(ds.items()):
        t = time.time()
        un = [r for r in R.mine(views, intra) if r["status"] == "admitted"]
        excl = [(R._tstart_nominal(R.Spec(r["spec"]["type"], r["spec"]["target"]["offset"], r["spec"]["target"]["width"], r["spec"]["target"]["endian"])), r["spec"]["target"]["width"]) for r in un]
        cr = C.mine_conditional(views, intra, exclude=excl, return_rejected=True)
        rep["datasets"][name] = {"views": len(views), "n_lineages": len(set(v[0] for v in views)), "unconditional_admitted": len(un), "conditional": cr, "secs": round(time.time() - t, 1)}
        print(name, len(views), [(r["status"], r["spec"]["type"], r["spec"]["target"]["offset"], r["spec"]["target"]["width"], r.get("spec", {}).get("family"), r["condition"]["selector_offset"], r["condition"]["values"][:4], r["reasons"]) for r in cr[:4]], flush=True)
    json.dump(rep, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
