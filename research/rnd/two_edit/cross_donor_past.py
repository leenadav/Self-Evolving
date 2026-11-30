"""Cross-engine donors, past-only (M12, leak check of cross_donor.py).

cross_donor.py takes chain-mate donors from every other stage of the chain, later stages included. In a
cumulative run the learner only holds engines of stages it has already met, so a later stage's engine is
material from the future. This variant keeps the same edits and the same order and restricts donors to:
  1. chain-mates with a stage LOWER than the target's ("past"), then
  2. engines of other chains ("pool").
Later-stage chain-mates are never used. The fix records the donor's group and stage gap.

Reads per task: engine.py, probes, and chain and stage from task.json. Never oracle.py, claims.json,
INDEX.json or a sealed pool. Holdout probes only score.
"""
import argparse
import json
import os
import sys

import cross_donor as CD
import two_edit as TE

TA = CD.TA
CAP = CD.CAP


def meta(pool, tid):
    with open(os.path.join(pool, tid, "task.json")) as f:
        j = json.load(f)
    return j.get("chain"), j.get("stage")


def donors(pool, tid):
    chain, stage = meta(pool, tid)
    past, rest = [], []
    for other in sorted(os.listdir(pool)):
        if other == tid or not os.path.isfile(os.path.join(pool, other, "engine.py")):
            continue
        ch, st = meta(pool, other)
        with open(os.path.join(pool, other, "engine.py")) as f:
            src = f.read()
        if ch == chain:
            if st is not None and stage is not None and st < stage:
                past.append((stage - st, src))
        else:
            rest.append((None, src))
    past.sort(key=lambda x: x[0])  # nearest earlier stage first
    return past, rest


def run_task(pool, tid):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    past, rest = donors(pool, tid)
    checks, seen = 0, set()
    for source, group in (("past", past), ("pool", rest)):
        for gap, dsrc in group:
            for kind, desc, src, added in CD.candidates(t.src, [dsrc]):
                if src in seen:
                    continue
                seen.add(src)
                checks += 1
                if checks > CAP:
                    return {"train": False, "all": False, "checks": checks, "capped": True, "n_past": len(past)}
                try:
                    fn = TA._classify(src)
                    if all(fn(m) == lab for m, lab in t.probes):
                        return {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False,
                                "kind": kind, "donor": source, "stage_gap": gap, "helpers_added": added, "fix": desc,
                                "n_past": len(past)}
                except Exception:
                    continue
    return {"train": False, "all": False, "checks": checks, "capped": False, "n_past": len(past)}


def self_test():
    CD.self_test()
    print("cross_donor_past self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--prior")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    prior = json.load(open(a.prior))["tasks"]
    rows = {}
    for tid in sorted(prior):
        p = prior[tid]
        if p["single_all"] or p.get("two_all"):
            continue
        r = run_task(a.pool, tid)
        r["had_clean_partial"] = p["n_clean_partial"] > 0
        rows[tid] = r
        print(tid, json.dumps(r), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"open_tasks": len(rows), "train": len(tr), "all": sum(r["all"] for r in tr),
         "all_from_past": sum(r["all"] for r in tr if r.get("donor") == "past"),
         "all_from_pool": sum(r["all"] for r in tr if r.get("donor") == "pool"),
         "all_with_new_helper": sum(r["all"] for r in tr if r.get("helpers_added")),
         "tasks_with_no_past": sum(1 for r in rows.values() if r["n_past"] == 0),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in rows.values()), "checks_total": sum(r["checks"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
