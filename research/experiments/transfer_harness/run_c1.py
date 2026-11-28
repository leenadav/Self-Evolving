#!/usr/bin/env python3
"""Gate C1 (FREEZE_CONFIRMATION C1): scratch vs accumulated arms on DEV protocols only.

Feasibility check of the frozen metric, not a confirmatory result and not a hypothesis test.
Stop rule: A0 AULC < 0.02 on at least half of the dev protocols -> stop, amendment needed.

usage: run_c1.py CASES_JSON OUT_JSON [LEARNER_VERSION [CERT_BITS]]   (default v2c, 19.93)
"""
import hashlib
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import data, run, stats, learner  # noqa: E402


def main():
    cases, out = sys.argv[1], sys.argv[2]
    ver = sys.argv[3] if len(sys.argv) > 3 else "v2c"
    learner.SET_RULE = ver
    if len(sys.argv) > 4:
        learner.CERT_BITS = float(sys.argv[4])
    run.clear_cache()
    fams = data.load_families(cases)
    cm, f2c = data.load_clusters()
    dev = sorted(fams)
    assert all(f in f2c for f in dev), "unassigned family: needs a falsifier cluster before use"
    res = {
        "gate": "C1", "learner_version": ver, "cert_bits": learner.CERT_BITS, "scope": "dev protocols only; no targets, no held-out data, no confirmatory inference",
        "inputs": {"cases_sha256": data.sha256_file(cases), "cluster_map": "config/cluster_map_v1.json (falsifier, version 1)",
                   "protocol_detector_commit": "352b00c"},
        "implementation_parameters_not_in_freeze": {
            "window": learner.WMAX, "eval_budget": learner.BUDGET, "kstop": learner.KSTOP,
            "cert_bits": learner.CERT_BITS, "cert_basis": "log2(k/eps), k=1000 messages per flow, eps=1e-3 (MF Lemma 3 worked example)",
            "resamples_per_n": run.N_RESAMPLE, "draws": run.R_DRAWS, "grid": list(stats.GRID)},
        "dev_protocols": {f: {"distinct": len(fams[f]), "cluster": f2c[f]} for f in dev},
    }
    a0u = run.run_scratch(fams, dev, order="uniform")
    a0f = run.run_scratch(fams, dev, order="freq")
    a1_full = run.run_a1(fams, f2c, dev, None, order="uniform")
    a1_m4 = run.run_a1(fams, f2c, dev, 4, order="uniform")
    res["arms"] = {"A0_uniform": a0u, "A0_freq": a0f, "A1_full_pool": a1_full, "A1_m4_mixed": a1_m4}
    extra = {}
    for arm in ("A2", "A2+", "A3", "A4", "A5", "A6", "A7"):
        extra[arm + "_m4_mixed"] = run.run_arm(fams, f2c, dev, 4, arm)
    res["arms"].update(extra)
    low = [f for f in dev if a0u[f]["aulc"] < 0.02]
    res["c1"] = {"A0_uniform_below_0.02": low, "n_dev": len(dev),
                 "stop": 2 * len(low) >= len(dev),
                 "A0_freq_below_0.02": [f for f in dev if a0f[f]["aulc"] < 0.02]}
    # descriptive paired rho per cluster (NOT a test)
    desc = {}
    for name, a1 in (("A1_full_pool", a1_full), ("A1_m4_mixed", a1_m4)):
        per_t = {f: {"rho": stats.rho(a1[f]["aulc"], a0u[f]["aulc"]), "raw_diff": a1[f]["aulc"] - a0u[f]["aulc"],
                     "ceiling_case": a0u[f]["aulc"] > stats.CEILING} for f in dev}
        by_c = {}
        for f in dev:
            by_c.setdefault(f2c[f], []).append(per_t[f]["rho"])
        d_c = {c: sum(v) / len(v) for c, v in by_c.items()}
        desc[name] = {"per_target": per_t, "per_cluster_rho": d_c,
                      "mean_over_clusters": sum(d_c.values()) / len(d_c),
                      "clusters_positive": sum(1 for v in d_c.values() if v > 0), "n_clusters": len(d_c)}
    for name, a1 in extra.items():
        by_c = {}
        for f in dev:
            by_c.setdefault(f2c[f], []).append(stats.rho(a1[f]["aulc"], a0u[f]["aulc"]))
        d_c = {c: sum(v) / len(v) for c, v in by_c.items()}
        desc[name] = {"per_cluster_rho": d_c, "mean_over_clusters": sum(d_c.values()) / len(d_c),
                      "clusters_positive": sum(1 for v in d_c.values() if v > 0), "n_clusters": len(d_c)}
    # R2 null calibration on dev: per (cluster, draw) rho of A3 and A4, 95th percentile
    nulls = []
    for arm in ("A3", "A4"):
        a = extra[arm + "_m4_mixed"]
        for c in sorted({f2c[f] for f in dev}):
            fs = [f for f in dev if f2c[f] == c]
            for d in range(run.R_DRAWS):
                nulls.append(sum(stats.rho(a[f]["aulc_draws"][d], a0u[f]["aulc"]) for f in fs) / len(fs))
    p95 = stats.percentile(nulls, 0.95)
    res["null_calibration_dev"] = {"n_null_values": len(nulls), "p95_rho": p95,
                                   "theta_01a": max(stats.RHO_FLOOR, p95), "theta_01b": max(0.05, p95),
                                   "underpowered": p95 > stats.RHO_FLOOR,
                                   "unit": "mean over a cluster's targets, per draw; A3 and A4 pooled; m=4 mixed",
                                   "status": "dev calibration only, uses the provisional certificate"}
    res["descriptive_dev_rho_vs_A0_uniform"] = desc
    blob = json.dumps(res, sort_keys=True, indent=1)
    # cpu timings are not deterministic: hash without them
    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if k != "cpu_s"}
        return o
    res["result_sha256_without_cpu"] = hashlib.sha256(json.dumps(strip(res), sort_keys=True).encode()).hexdigest()
    json.dump(res, open(out, "w"), sort_keys=True, indent=1)
    print("stop:", res["c1"]["stop"], "A0<0.02:", low, "hash", res["result_sha256_without_cpu"][:16])


if __name__ == "__main__":
    main()
