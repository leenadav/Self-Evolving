#!/usr/bin/env python3
"""Arm-vs-SYSTEM equivalence check on the development D0 (CF request): for every M1 gap, compare
(1) the candidate set the arms get through the shim with the set SYSTEM's Run.acquire builds, and
(2) the dev-check observation plan the arms get with the one SYSTEM's Run.plan returns.

SYSTEM's side is a real Run (made with __init__, a null gate, a scratch log). It runs Run.localize first, as
Run.round does, because localize extends m1["sites"] with the gap family's registration and validator sites and
operator_candidates reads m1["sites"]. The arms' side is the shim exactly as dev_run.py builds it. The output reports
both sides with and without localize, so any difference is attributed to a named SYSTEM stage.

    python3 -B plan_compare.py --edv0 EDV0 --repo PD --traffic traffic_dev.jsonl --work DIR --seed 0 --cand-cap 40 \\
        [--labels supplied|withheld] --out OUT.json
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arm_runner as R   # noqa: E402
import evo_shim as S   # noqa: E402


def h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


class NullGate(object):
    kind = "none (plan_compare: no submissions)"


def system_cands(run, ad, m1):
    know = list(ad.acquire(m1))
    cands = list(ad.candidates(m1, know))
    ops, _ = run.operator_candidates(m1, know)
    seen = {c["diff"] for c in cands}
    cands += [c for c in ops if c["diff"] not in seen]
    if run.labels == "withheld":
        cands = [c for c in cands if (c.get("meta") or {}).get("value_source") != "labels"]
    return [c["diff"] for c in cands]


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--edv0", "--repo", "--traffic", "--work", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--cand-cap", type=int, required=True)
    ap.add_argument("--labels", default="supplied", choices=["supplied", "withheld"])
    a = ap.parse_args(argv)
    edv0 = os.path.abspath(a.edv0)
    sysd = S.load_system(edv0, seed=a.seed, expect_cand_cap=a.cand_cap, labels=a.labels)
    from adapter.protocol import adapter as PA, clone as CL   # noqa: E402
    from dev_gaps.knockouts import KNOCKOUTS   # noqa: E402
    from run import edv0 as RUN   # noqa: E402
    clone = os.path.join(a.work, "clone")
    shutil.rmtree(clone, ignore_errors=True)
    CL.materialize(clone, a.repo)
    for ko, k in sorted(KNOCKOUTS.items()):
        p = os.path.join(clone, k["file"])
        src = open(p).read()
        if src.count(k["old"]) != 1:
            raise SystemExit("%s does not apply" % ko)
        open(p, "w").write(src.replace(k["old"], k["new"]))
    m1_arm = "R-label" if a.labels == "supplied" else "R-none"
    ad = PA.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [os.path.abspath(a.traffic)], m1_arm=m1_arm)
    run = RUN.Run(ad, NullGate(), os.path.join(a.work, "system_log.jsonl"), cand_cap=a.cand_cap, seed=a.seed, labels=a.labels)
    sh = S.EvoShim(ad, NullGate(), system=sysd, expect_m1_vocabulary=ad.m1_vocab)
    triage, triage_sha, _ = R.load_core_triage(os.path.dirname(edv0))
    rows = []
    for it in sh.items():
        gid, m1 = it["id"], it["_gap"]
        run.cur = {"gap": gid}
        sys_ev = run.evidence({"id": gid, "m1": m1})
        tri = {"arm": triage(it["evidence"])[0], "system": triage(sys_ev)[0], "evidence_equal": it["evidence"] == sys_ev}
        arm = [c["_diff"] for c in sh.candidates(it)]
        sys_raw = system_cands(run, ad, m1)
        run.cur = {"gap": gid}
        m1_loc = run.localize(m1, gid)
        sys_loc = system_cands(run, ad, m1_loc)
        arm_plan = sh.plan(m1, ad) if sh.plan else None
        sys_plan_raw = run.plan(m1)
        sys_plan_loc = run.plan(m1_loc)
        rows.append({
            "gap": gid, "triage": tri, "n_m1_sites": len(m1.get("sites") or []), "n_localized_sites": len(m1_loc.get("sites") or []),
            "family_sites": len(run.cur.get("family_sites") or []),
            "cands": {"arm": len(arm), "system_no_localize": len(sys_raw), "system": len(sys_loc),
                      "arm_eq_system_no_localize_ordered_list": arm == sys_raw,
                      "arm_eq_system_set": set(arm) == set(sys_loc),
                      "only_system": len(set(sys_loc) - set(arm)), "only_arm": len(set(arm) - set(sys_loc)),
                      "sha_arm_set": h(sorted(arm)), "sha_system_set": h(sorted(sys_loc))},
            "plan": {"arm_eq_system_no_localize": arm_plan == sys_plan_raw, "arm_eq_system": arm_plan == sys_plan_loc,
                     "sha_arm": h(arm_plan), "sha_system": h(sys_plan_loc), "n": None if arm_plan is None else len(arm_plan)}})
    out = {"schema": "e2e1-arms-plan-compare/1", "labels": a.labels, "seed": a.seed, "cand_cap": a.cand_cap,
           "system_closure": S.tree_closure(edv0), "triage_sha256": triage_sha, "rows": rows}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
