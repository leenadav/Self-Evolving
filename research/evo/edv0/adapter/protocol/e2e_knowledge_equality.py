#!/usr/bin/env python3
"""Real-adapter check that acquire(gap) gives every arm the same knowledge list (CF, 30 Nov): one development knockout clone,
two independent adapters (own work directories, own M1 and M2 runs), the same gap (the first adapter's M1 gap holding most of the
family's inputs) passed to each acquire(gap), and knowledge_sha256 (sha256 of core.store.canonical(list)) compared.

Default: both adapters use the E2E-1 setting with the same m1_arm (PI ruling, 1 Dec: every E2E-1 arm uses one m1_arm, and arms
differ in strategy, which the adapter does not see), so equal hashes show acquire() is deterministic and arm-independent.
--withheld: R-label against R-none (the labels-withheld robustness check); the label record is dropped under R-none, so these
are expected to differ by exactly that record. Not a unittest (pinned Go, M2, about 30 minutes); run by hand and keep the JSON.

    python3 -B adapter/protocol/e2e_knowledge_equality.py --work DIR --traffic DEV.jsonl [--ko ko-lifx] [--base e5c0f90] [--withheld]"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adapter.protocol import adapter as A  # noqa: E402
from adapter.protocol import clone as CL  # noqa: E402
from adapter.protocol.e2e_dev_knockout import KOS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--ko", default="ko-lifx", choices=sorted(KOS))
    ap.add_argument("--base")
    ap.add_argument("--repo")
    ap.add_argument("--withheld", action="store_true")
    ap.add_argument("--arms", help="two m1_arm values, comma-separated (e.g. R-none,R-none); overrides --withheld")
    a = ap.parse_args()
    ko, t0 = KOS[a.ko], time.time()
    clone = os.path.join(a.work, "clone")
    if not os.path.exists(clone):
        CL.materialize(clone, a.repo, a.base)
        p = os.path.join(clone, ko["file"])
        s = open(p).read()
        assert s.count(ko["old"]) == 1
        open(p, "w").write(s.replace(ko["old"], ko["new"]))
    arms = {}
    if a.arms:
        x, y = a.arms.split(",")
        names = [("arm-A " + x, x), ("arm-B " + y, y)]
    else:
        names = [("R-label", "R-label"), ("R-none", "R-none")] if a.withheld else [("arm-A", "R-label"), ("arm-B", "R-label")]
    for name, m1_arm in names:
        arms[name] = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter_" + name), [a.traffic], m1_arm=m1_arm, go_only=True,
                                       local_go_test="off")  # e2e1_kwargs without the supplied PROTOCOLS.md
        arms[name].observe()
    ref = arms[names[0][0]]
    fam = set(m["input_id"] for m in ref.meta if m.get("expected") == ko["family"])
    gap = max(ref.report["gaps"], key=lambda g: len(set(g["input_cluster"]["input_ids"]) & fam))
    out = {"knockout": a.ko, "base_commit": CL.base_of(clone), "gap": gap["gap_id"], "mode": ("arms " + a.arms) if a.arms else ("withheld" if a.withheld else "same m1_arm"),
           "arms": {}}
    lists = {}
    for arm, ad in arms.items():
        recs = ad.acquire(gap)
        lists[arm] = recs
        out["arms"][arm] = {"knowledge_sha256": A.knowledge_sha256(recs), "n": len(recs),
                            "kinds": sorted(set(r["kind"] for r in recs)), "candidates": len(ad.m2_spaces.get(gap["gap_id"], [])),
                            "run_meta_differs_in": None}
    m0 = ref.run_meta()
    for arm, ad in arms.items():
        m = ad.run_meta()
        out["arms"][arm]["run_meta_differs_in"] = sorted(k for k in m if m[k] != m0.get(k))
    from core import store as ST
    (n1, l1), (n2, l2) = [(n, lists[n]) for n, _ in names]
    c1, c2 = [ST.canonical(r) for r in l1], [ST.canonical(r) for r in l2]
    out["records_only_in"] = {n1: [x[:300] for x in c1 if x not in c2], n2: [x[:300] for x in c2 if x not in c1]}
    m1, m2 = arms[n1].run_meta(), arms[n2].run_meta()
    out["run_meta_diff"] = {k: {n1: m1.get(k), n2: m2.get(k)} for k in sorted(set(m1) | set(m2))
                            if m1.get(k) != m2.get(k) and k != "knowledge_sha256_by_gap"}
    hs = set(v["knowledge_sha256"] for v in out["arms"].values())
    out["equal"] = len(hs) == 1
    if not out["equal"]:
        (n1, la), (n2, ln) = [(n, lists[n]) for n, _ in names]
        out["first_difference"] = next(({"index": i, n1: json.dumps(x, sort_keys=True)[:300], n2: json.dumps(y, sort_keys=True)[:300]}
                                        for i, (x, y) in enumerate(zip(la, ln)) if x != y), {"lengths": [len(la), len(ln)]})
    out["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
