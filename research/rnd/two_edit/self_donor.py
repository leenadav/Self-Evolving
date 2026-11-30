"""Self-acquired donors (M12; the E-CUM reading of cross-engine donors).

A cumulative learner meets the stages of a chain in order. After stage k it holds its OWN repaired engine for
stage k, when it found a fix that passes training, and not the raw engines of later stages. This script replays
that. For each chain, stages ascending:
  - a task closed by #257 (grammar rev 1, single or greedy two-edit) stores its repaired engine, rebuilt from
    the recorded fix descriptors. Only fixes that pass TRAINING are stored; the holdout never decides.
  - an open task (68 of them) is attacked with cross_donor.candidates, with donors restricted to the learner's
    stored repaired engines of EARLIER stages of the same chain, nearest first. A training pass is stored in turn.
No raw engine of another task is used as a donor, and no other chain is used.

Reads per task: engine.py, probes, and chain and stage from task.json. Never oracle.py, claims.json, INDEX.json
or a sealed pool. Holdout probes only score.
"""
import argparse
import json
import os
import sys
import tempfile

import cross_donor as CD
import two_edit as TE

TA = CD.TA
CAP = CD.CAP


def rebuild(d, fix, tmp):
    """Source after applying the recorded fix descriptors in order, or None."""
    cur = d
    src = None
    for text in fix:
        t = TA.task(cur)
        src = t.materialise(text)
        if src is None:
            return None
        cur = TE.edited_dir(d, src, tmp)
    return src


def train_ok(t, src):
    try:
        fn = TA._classify(src)
        return all(fn(m) == lab for m, lab in t.probes)
    except Exception:
        return False


def attack(d, t, donor_srcs):
    checks, seen = 0, set()
    for gap, dsrc in donor_srcs:
        for kind, desc, src, added in CD.candidates(t.src, [dsrc]):
            if src in seen:
                continue
            seen.add(src)
            checks += 1
            if checks > CAP:
                return None, {"train": False, "all": False, "checks": checks, "capped": True}
            if train_ok(t, src):
                return src, {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False,
                             "kind": kind, "stage_gap": gap, "helpers_added": added, "fix": desc}
    return None, {"train": False, "all": False, "checks": checks, "capped": False}


def run(pool, prior, tmp):
    meta = {}
    for tid in prior:
        with open(os.path.join(pool, tid, "task.json")) as f:
            j = json.load(f)
        meta[tid] = (j["chain"], j["stage"])
    order = sorted(prior, key=lambda x: (meta[x][0], meta[x][1], x))
    store = {}  # chain -> list of (stage, repaired src)
    rows, rebuilt_fail = {}, 0
    for tid in order:
        chain, stage = meta[tid]
        d = os.path.join(pool, tid)
        p = prior[tid]
        t = TA.task(d)
        closed = p["single_all"] or p.get("two_all")
        if closed or p.get("single_train") or p.get("two_train"):
            src = rebuild(d, p["fix"], tmp)
            if src is not None and train_ok(t, src):
                store.setdefault(chain, []).append((stage, src))
            else:
                rebuilt_fail += 1
            if closed:
                continue
        past = sorted(((stage - s, src) for s, src in store.get(chain, []) if s < stage), key=lambda x: x[0])
        src, r = attack(d, t, past)
        r.update(stage=stage, n_store=len(past), had_clean_partial=p["n_clean_partial"] > 0)
        if src is not None:
            store.setdefault(chain, []).append((stage, src))
        rows[tid] = r
        print(tid, json.dumps(r), flush=True)
    return rows, rebuilt_fail


def self_test():
    CD.self_test()
    print("self_donor self-test: ok")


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
    with tempfile.TemporaryDirectory() as tmp:
        rows, rebuilt_fail = run(a.pool, prior, tmp)
    tr = [r for r in rows.values() if r["train"]]
    s = {"open_tasks": len(rows), "train": len(tr), "all": sum(r["all"] for r in tr),
         "all_stage_ge2": sum(r["all"] for r in tr if r["stage"] >= 2),
         "open_stage_ge2": sum(1 for r in rows.values() if r["stage"] >= 2),
         "open_with_empty_store": sum(1 for r in rows.values() if r["n_store"] == 0),
         "all_with_new_helper": sum(r["all"] for r in tr if r.get("helpers_added")),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "rebuild_failures": rebuilt_fail,
         "capped": sum(r["capped"] for r in rows.values()), "checks_total": sum(r["checks"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
