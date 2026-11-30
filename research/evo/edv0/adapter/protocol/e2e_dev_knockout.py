#!/usr/bin/env python3
"""End-to-end check of the adapter on one DEVELOPMENT knockout (the key holder's dev set, public by design; the replacements are copied
from research/evo/edv0/dev_gaps/knockouts.py). Default ko-lifx (lifx-lan header bound 36 -> 37).

Not a unittest (it needs the pinned Go, a protocol-detector checkout and about 10 minutes): run it by hand and keep its JSON summary.

    python3 -B adapter/protocol/e2e_dev_knockout.py --work DIR --traffic research/evo/edv0/dev_gaps/traffic_dev.jsonl [--ko ko-lifx|ko-tplink|ko-tacacs]
           [--arm R-label|R-none] [--observe-only] [--repo PD]

Steps: materialise the clone, apply the knockout (this is D0 for the test), observe (M1), evidence and acquire (M2, compiled-target
rebuild through build.py) for the gap holding the lifx inputs, build and dev_verify M2's candidates in order until one is VALID, also
verify the exact inverse edit (a control that the plumbing can say VALID), rerun a stored witness, perf, admit, observe again."""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adapter.protocol import adapter as A  # noqa: E402
from adapter.protocol import clone as CL  # noqa: E402

KOS = {
    "ko-lifx": {"family": "lifx-lan", "file": "go/internal/protocols/framed/datagram_wire.go",
                "old": "\tif len(data) < 36 {\n\t\treturn nil, parsing.Malformed(\"LIFX LAN header requires 36 bytes\")",
                "new": "\tif len(data) < 37 {\n\t\treturn nil, parsing.Malformed(\"LIFX LAN header requires 36 bytes\")"},
    "ko-tplink": {"family": "tplink-smarthome", "file": "go/internal/protocols/framed/kasa.go",
                  "old": 'func init() { datagramValidators["tplink-smarthome"] = kasaDatagram }\n\nfunc kasaDatagram(',
                  "new": "\nfunc kasaDatagram("},  # the same deletion, anchored so the inverse edit is unique
    "ko-tacacs": {"family": "tacacs-plus", "file": "go/internal/protocols/framed/sessions.go",
                  "old": "\t\t\tif h[0] != 0xc0 && h[0] != 0xc1 {\n", "new": "\t\t\tif h[0] != 0xc0 {\n"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--repo")
    ap.add_argument("--base", help="pinned base commit (pins.json bases); default pins.json base_commit or EVO_BASE_COMMIT")
    ap.add_argument("--max-builds", type=int, default=12)
    ap.add_argument("--ko", default="ko-lifx", choices=sorted(KOS))
    ap.add_argument("--arm", default="R-label", choices=["R-label", "R-none"])
    ap.add_argument("--m2-max", type=int, default=200, help="M2 --max-candidates (M2's own default)")
    ap.add_argument("--observe-only", action="store_true", help="stop after M1: report the gaps that hold the family's inputs")
    a = ap.parse_args()
    KO = KOS[a.ko]
    FAMILY = KO["family"]
    t0 = time.time()
    clone = os.path.join(a.work, "clone")
    log = {"knockout": a.ko, "arm": a.arm}
    if a.base:
        log["base_requested"] = a.base
    if not os.path.exists(clone):
        CL.materialize(clone, a.repo, a.base)
        p = os.path.join(clone, KO["file"])
        s = open(p).read()
        assert s.count(KO["old"]) == 1
        open(p, "w").write(s.replace(KO["old"], KO["new"]))
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic], m1_arm=a.arm, m2_max_candidates=a.m2_max)
    log["tree_d0"] = ad.tree_id()
    log["base_commit"] = CL.base_of(clone)
    log["inputs"] = len(ad.meta)
    art0 = ad.current_build()
    log["per_family_d0"] = {k: {c: n for c, n in v.items() if n} for k, v in ad.per_family(art0).items() if FAMILY in k}
    intro = ad.introspect()
    log["introspection"] = {"families": len(intro["families"]), "stream_parsers": len(intro["stream_parsers"]), "datagram": len(intro["datagram"]),
                            "lifx_sites": intro["family_sites"].get(FAMILY)}
    rep = ad.observe()
    lifx_ids = set(m["input_id"] for m in ad.meta if m.get("expected") == FAMILY)
    proj0 = ad.projections(art0)
    gaps = []
    for g in rep["gaps"]:
        ids = set(g["input_cluster"]["input_ids"])
        if ids & lifx_ids:
            gaps.append({"gap_id": g["gap_id"], "kind": g["evidence"][0]["kind"], "n": len(ids), "family_inputs": len(ids & lifx_ids),
                         "projections": sorted(set(proj0[i] for i in ids)), "sites": [s["file"] + ":%d" % s["start_line"] for s in g["sites"]][:3]})
    log["m1_gaps_total"] = len(rep["gaps"])
    log["m1_gaps_with_family"] = gaps
    if a.observe_only:
        log["seconds"] = round(time.time() - t0, 1)
        print(json.dumps(log, indent=1, sort_keys=True))
        return
    target = max(rep["gaps"], key=lambda g: len(set(g["input_cluster"]["input_ids"]) & lifx_ids))
    log["gap"] = target["gap_id"]
    log["evidence"] = ad.evidence(target)
    know = ad.acquire(target)
    log["knowledge"] = {"n": len(know), "kinds": sorted(set(k["kind"] for k in know)), "provenance": sorted(set(k["provenance"] for k in know))}
    cands = ad.candidates(target, know)
    log["candidates"] = len(cands)
    tried, valid, witness = [], None, None
    log["m2_sites"] = sorted(set(c["meta"]["site"].rsplit(":", 1)[0] for c in cands))
    log["m2_built_in_search"] = sum(1 for c in cands if c["meta"].get("m2_built"))
    for c in [c for c in cands if c["meta"].get("m2_built") is not False][: a.max_builds]:
        b = ad.build(c["diff"])
        if not b["ok"]:
            tried.append({"id": c["candidate_id"], "template": c["template"], "build": b["error"][:120]})
            continue
        v = ad.dev_verify(b["artifact"], target)
        tried.append({"id": c["candidate_id"], "template": c["template"], "site": c["meta"]["site"], "value": c["meta"]["constants"],
                      "verdict": v["verdict"], "trace": {k: v["trace"][k] for k in ("gain", "extra_gain", "harm", "collisions", "regressions", "go_test")}})
        if v["verdict"] == "VALID":
            valid = (c, b, v)
            break
        witness = witness or (v["witnesses"] or [None])[0]
    log["tried"] = tried
    inv = ad.apply_text_edit(KO["file"], KO["new"], KO["old"])
    bi = ad.build(inv)
    vi = ad.dev_verify(bi["artifact"], target)
    log["inverse_control"] = {"verdict": vi["verdict"], "trace": {k: vi["trace"][k] for k in ("gain", "extra_gain", "harm", "collisions", "regressions", "go_test")}}
    chosen = valid or (None, bi, vi)
    if witness is None:
        witness = (vi["witnesses"] or [None])[0]
    if witness is not None:  # a failure witness of an earlier candidate, re-run against the chosen build and against D0
        log["witness_rerun"] = {"expected": witness["expected"], "observed_then": witness["observed"],
                                "chosen": ad.rerun(witness, chosen[1]["artifact"]), "d0": ad.rerun(witness, art0)}
    log["perf"] = ad.perf(chosen[1]["artifact"])
    diff = valid[0]["diff"] if valid else inv
    log["admitted_from"] = "m2:" + valid[0]["candidate_id"] if valid else "inverse_control"
    log["tree_after"] = ad.admit(diff, {"gap": target["gap_id"]})
    art1 = ad.current_build()
    log["per_family_after"] = {k: {c: n for c, n in v.items() if n} for k, v in ad.per_family(art1).items() if FAMILY in k}
    log["costs"] = ad.costs
    log["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(log, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
