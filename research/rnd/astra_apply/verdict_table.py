#!/usr/bin/env python3
"""Dev-only verdict table for the dk3 knockouts (research, not the frozen EDv0 path).

Reproduces SYSTEM's candidate order on dev_knockouts_3 with the frozen EDv0 code (imported read-only; nothing in
research/evo is changed) and records, for the first N ordered candidates of every gap, uncapped:
  build ok, dev_check verdict and submittable flag, the witness keys its dev check emits, and the recheck verdict of
  EVERY witness key (from any gap) on every built candidate.
No gate is ever called; the gate holdout is never read. Check-order policies are then replayed offline (policy_sim.py)
under the CF unit table, so every policy is charged exactly what the frozen code would charge.

  EVO_GOROOT=... python3 -B verdict_table.py --work DIR --traffic traffic_dev.jsonl --patch ko-3a.patch --patch ko-3b.patch --n 64
"""
import argparse
import json
import os
import subprocess
import sys
import time

EDV0 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "evo", "edv0")
sys.path.insert(0, os.path.abspath(EDV0))
from adapter.protocol import adapter as A
from adapter.protocol import clone as CL
from run import edv0 as E
from run import gate_client as G


def wkey(w):
    return [w.get("input_id") or w.get("input_hex") or w.get("id"), json.dumps(w.get("expected"), sort_keys=True)]


class TableRun(E.Run):
    n_per_gap = 64
    table = None

    def _scan(self, gap, m1, it, tally, built, dedupe=False):
        T = self.table
        g = T["gaps"].setdefault(gap["id"], {"order": [], "cands": {}})
        gin = self.gap_inputs(m1)
        for i, c in enumerate(it):
            if i >= self.n_per_gap:
                break
            cid = c["candidate_id"]
            g["order"].append(cid)
            rec = {"rank": i + 1, "template": c["template"], "value": str((c.get("meta") or {}).get("value")), "diff": c["diff"]}
            g["cands"][cid] = rec
            t0 = time.time()
            b = self.ad.build(c["diff"])
            rec["build_ok"] = bool(b.get("ok"))
            if not rec["build_ok"]:
                continue
            T["artifacts"][gap["id"] + ":" + cid] = b["artifact"]
            dv = self.dev_check(b["artifact"], m1)
            rec["dev_verdict"], rec["submittable"] = dv["verdict"], self.submittable(dv)
            rec["dev_witness_keys"], rec["dev_witness_in_gap"] = [], 0
            for w in dv.get("witnesses", []):
                if w.get("in_gap") or (w.get("input_hex") in gin) or (w.get("input_id") in gin):
                    rec["dev_witness_in_gap"] += 1
                    continue
                k = wkey(w)
                rec["dev_witness_keys"].append(k)
                T["witnesses"].setdefault(json.dumps(k), {"payload": w, "first": [gap["id"], cid]})
                self.store_witness(gap, c, w)
            rec["wall_s"] = round(time.time() - t0, 2)
            print(json.dumps({"gap": gap["id"], "rank": i + 1, "cid": cid, "dev": rec["dev_verdict"], "sub": rec["submittable"],
                              "nw": len(rec["dev_witness_keys"]), "s": rec["wall_s"]}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--patch", action="append", required=True)
    ap.add_argument("--repo", default="/home/user/protocol-detector")
    ap.add_argument("--base", default="e5c0f908c9e5d11252cc2683b68e2b2c4fe3031a")
    ap.add_argument("--n", type=int, default=64)
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    clone = os.path.join(a.work, "clone")
    if not os.path.exists(clone):
        CL.materialize(clone, a.repo, a.base)
        for pf in a.patch:
            r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)], capture_output=True, text=True, check=False)
            if r.returncode != 0:
                sys.exit("{} does not apply: {}".format(pf, (r.stdout + r.stderr)[-300:]))
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic], m1_arm="R-label")
    gate = G.LocalGateStub(lambda req: (_ for _ in ()).throw(RuntimeError("the gate is never called here")))
    TableRun.n_per_gap = a.n
    TableRun.table = {"tree_id": ad.tree_id(), "gaps": {}, "witnesses": {}, "artifacts": {}}
    run = TableRun(ad, gate, os.path.join(a.work, "run.jsonl"), cand_cap=10 ** 6, labels="supplied")
    run.run(max_rounds=2)
    T = TableRun.table
    # full recheck matrix: every witness key x every built candidate (both gaps), by the adapter's own rerun
    T["recheck"] = {}
    for akey, art in sorted(T["artifacts"].items()):
        T["recheck"][akey] = {k: ad.rerun(w["payload"], art) for k, w in sorted(T["witnesses"].items())}
    print(json.dumps({"matrix": [len(T["artifacts"]), len(T["witnesses"])]}), flush=True)
    # SYSTEM's full order per gap, from this run's own store, for comparison with the dk3 ledger
    for r in run.store.read():
        p = r["payload"]
        if p.get("stage") == "order":
            T["gaps"].setdefault(p["gap"], {})["full_order"] = [o[0] for o in p["order"]]
    del T["artifacts"]
    with open(os.path.join(a.work, "verdict_table.json"), "w") as f:
        json.dump(T, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
