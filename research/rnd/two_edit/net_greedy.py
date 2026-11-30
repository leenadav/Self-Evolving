#!/usr/bin/env python3
"""Net-greedy two-edit closure (math lane, M12): the clean-partial rule of two_edit.py relaxed to any single edit that
lowers the TOTAL number of training disagreements, even if it breaks probes T already got right. Prereg: PREREG_NET_GREEDY.md.
Runs only on the public demo tasks that two_edit.py left open. Python 3.9, standard library only, LLM off.

  python3 -B net_greedy.py run --pool /mnt/project-files/t_public/demo_pool --prior results/two_edit.json --out results/net_greedy.json
  python3 -B net_greedy.py --self-test
"""
import argparse
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import two_edit as TE  # noqa: E402

TA = TE.TA
BEAM = 5


def net_partials(d):
    """Single edits that lower the total training disagreements, ranked by disagreements left (ties by space order)."""
    t = TA.task(d)
    fn0 = TA._classify(t.src)
    base = sum(fn0(m) != lab for m, lab in t.probes)
    out, seen = [], set()
    for order, (t, text) in enumerate(TE.candidates(d)):
        src = t.materialise(text)
        if src is None or src in seen:
            continue
        seen.add(src)
        try:
            fn = TA._classify(src)
            left = sum(fn(m) != lab for m, lab in t.probes)
        except Exception:
            continue
        if left < base:
            out.append((left, order, text, src))
    out.sort()
    return out, len(seen), base


def run_task(d, tmp):
    parts, c1, base = net_partials(d)
    r = {"base": base, "n_net_partial": len(parts), "checks_step1": c1, "checks_step2": 0, "net_train": False, "net_all": False}
    for bi, (_, _, text, src) in enumerate(parts[:BEAM]):
        e = TE.edited_dir(d, src, tmp)
        try:
            full2, _, c2, _ = TE.scan(e)
        except Exception:
            full2, c2 = [], 0
        r["checks_step2"] += c2
        if full2:
            r.update(net_train=True, net_all=TE.holdout_ok(d, full2[0][1]), rank=bi + 1, fix=[text, full2[0][0]])
            return r
    return r


def self_test():
    assert BEAM == 5
    print("net_greedy self-test: ok")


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
    rows, tmp = {}, tempfile.mkdtemp(prefix="netg_")
    try:
        for tid in sorted(prior):
            p = prior[tid]
            if p["single_all"] or p.get("two_all"):
                continue
            r = run_task(os.path.join(a.pool, tid), tmp)
            r["had_clean_partial"] = p["n_clean_partial"] > 0
            rows[tid] = r
            print(tid, json.dumps(r), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    tr = [r for r in rows.values() if r["net_train"]]
    s = {"open_tasks": len(rows), "net_train": len(tr), "net_all": sum(r["net_all"] for r in tr),
         "net_all_no_clean_partial": sum(r["net_all"] for r in tr if not r["had_clean_partial"]),
         "holdout_pass_rate": (sum(r["net_all"] for r in tr) / len(tr)) if tr else None,
         "checks_step2_total": sum(r["checks_step2"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
