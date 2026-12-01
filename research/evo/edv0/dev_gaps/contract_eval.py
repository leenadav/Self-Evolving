#!/usr/bin/env python3
"""Detection numbers of the directional contract reader vs unknown-clustering, on what this container can reproduce.

  python3 contract_eval.py BASE_TREE TRAFFIC_JSONL OUT_JSON BUILD=REPLAY_JSON [BUILD=REPLAY_JSON ...]
BASE_TREE: an extracted protocol-detector 352b00c (for lab/culvert). REPLAY_JSON: `protodetect replay` output of the
build named BUILD over TRAFFIC_JSONL rewritten as cases (ids = input_id). A build name ko-<x> names its knocked family
through dev_gaps/knockouts.py; "base" has none. Expected: 0 opens on the lab archives and on base; exactly one opened
family per knockout, the knocked one. A false open is a gap whose family is not the knocked family."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import contract as K   # noqa: E402
from dev_gaps.knockouts import KNOCKOUTS   # noqa: E402


def main(base, traffic, out, builds):
    cache = K.ContractCache()
    res = {"lab": {}, "dev": {}}
    rsrc = open(os.path.join(base, "lab/culvert/tools/runner.py")).read()
    rver = "runner.py@" + K.sha(rsrc)[:16]
    assertions = cache.get(rver, lambda: K.runner_assertions(rsrc))
    for p in sorted(glob.glob(os.path.join(base, "lab/culvert/results*/results.json"))):
        r = json.load(open(p))
        if not isinstance(r, dict) or not isinstance(r.get("scenarios"), list):
            continue
        run = os.path.basename(os.path.dirname(p))
        obs = K.lab_observations(r, cache.get(rver, lambda: K.runner_assertions(rsrc)), run, rver)
        cl, gaps = K.open_gaps(obs)
        res["lab"][run] = {"observations": len(obs), "classes": {c: sum(1 for o in cl if o["contract_class"] == c) for c in K.CLASSES},
                           "gaps_opened": gaps, "unknown_cluster_alerts": len(K.unknown_clusters(obs))}
    rows = [json.loads(x) for x in open(traffic) if x.strip()]
    cver = "traffic@" + K.sha(open(traffic, "rb").read())[:16]
    for spec in builds:
        name, path = spec.split("=", 1)
        rep = json.load(open(path))["results"]
        fam = KNOCKOUTS[name]["family"] if name in KNOCKOUTS else None
        obs = K.dev_observations(rows, rep, name, name + "@352b00c", cver)
        cl, gaps = K.open_gaps(obs)
        alerts = K.unknown_clusters(obs)
        fam_ids = {r["input_id"] for r in rows if r["label"] == fam}
        res["dev"][name] = {"knocked_family": fam, "observations": len(obs),
                            "classes": {c: sum(1 for o in cl if o["contract_class"] == c) for c in K.CLASSES},
                            "gaps_opened": [{k: g[k] for k in ("family", "direction", "actual_outcome", "n")} for g in gaps],
                            "false_opens": sum(1 for g in gaps if g["family"] != fam),
                            "unknown_cluster_alerts": len(alerts),
                            "unknown_cluster_false_alerts": sum(1 for a in alerts if not (set(a["witnesses"]) & fam_ids))}
    res["cache"] = {"hits": cache.hits, "misses": cache.misses}
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    print(json.dumps({k: {n: {"opens": len(v["gaps_opened"]), "false_opens": v.get("false_opens", len(v["gaps_opened"])),
                              "uc_alerts": v["unknown_cluster_alerts"]} for n, v in res[k].items()} for k in ("lab", "dev")}, indent=1))


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
