#!/usr/bin/env python3
"""Writes MANIFEST.json for the cycle-1 K bundle: each item's files with sha256, its production cost, and the bundle hash
(sha256 of the canonical manifest: sorted keys, no spaces). Run at the cycle-1 close-out; the hash is recorded there.
Production costs come from the harness's own logs (#88 section 10 item 6). Until they are filled in, each cost says
PENDING and carries a git-timestamp proxy that is labelled as such and is not a measurement. Python 3.9, stdlib only.

  python3 -B make_manifest.py [--costs COSTS.json]    COSTS.json: {"K2": {"tokens": N, "wall_seconds": S, "source": "..."}, ...}
  python3 -B make_manifest.py --self-test
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

ITEMS = {
    "K2": {"name": "site-order priors", "files": ["k2_site_order_priors.json"],
           "proxy": "derived from the cycle-1 design work, 21:29-21:34 UTC"},
    "K3": {"name": "synthesis-template heuristics", "files": ["k3_template_heuristics.json"],
           "proxy": "derived from the cycle-1 design and build, 21:29-21:50 UTC"},
    "K4": {"name": "query and evidence statistics", "files": ["k4_query_and_evidence_stats.json"],
           "proxy": "collected from the gate runs 21:10-22:00 UTC"},
    "K5": {"name": "failure memory", "files": ["k5_failure_memory.json"],
           "proxy": "collected over the integration work 21:00-22:00 UTC"},
}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build(costs):
    m = {"bundle": "cycle-1 K bundle (NTP dispatch, D-049)", "format": "k-bundle/v1",
         "k1": "not included (PI D-059)",
         "predicted_saving": "PENDING: written by the PI from this manifest before cycle 2, and hashed (#88 section 10 item 1)",
         "items": {}}
    for k, it in ITEMS.items():
        c = costs.get(k)
        m["items"][k] = {"name": it["name"], "files": {f: sha(os.path.join(HERE, f)) for f in it["files"]},
                         "production_cost": c if c else {"status": "PENDING harness log", "git_timestamp_proxy": it["proxy"]}}
    canon = json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
    return m, hashlib.sha256(canon).hexdigest()


def main(argv):
    if "--self-test" in argv:
        m, h = build({})
        m2, h2 = build({})
        assert h == h2 and len(h) == 64 and set(m["items"]) == {"K2", "K3", "K4", "K5"}
        _, h3 = build({"K2": {"tokens": 1, "wall_seconds": 1, "source": "t"}})
        assert h3 != h
        print("make_manifest self-test: ok")
        return 0
    costs = {}
    if "--costs" in argv:
        with open(argv[argv.index("--costs") + 1]) as f:
            costs = json.load(f)
    m, h = build(costs)
    with open(os.path.join(HERE, "MANIFEST.json"), "w") as f:
        json.dump(m, f, indent=1, sort_keys=True)
        f.write("\n")
    print("bundle sha256 (canonical manifest):", h)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
