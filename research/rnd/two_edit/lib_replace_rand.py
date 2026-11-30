#!/usr/bin/env python3
"""Seeded random order for one-atom replacement: the control of Amendment B (math lane, M12).

The CF's control for lib_replace_sim.py: the same candidate set as lib_replace.py (every site x every library atom,
verbatim, helpers copied) and the same cap and scoring, but the PAIRS are visited in a seeded random order. The base
list is lib_replace.py's order (library frequency, then site order); it is shuffled by random.Random(f"{seed}:{tid}")
so each task's order depends only on the seed and the task id, not on shard layout. A gain of the similarity order
over this one, and not only over frequency order, is what shows that similarity carries information.

  python3 -B lib_replace_rand.py run --pool DIR --open-from OPEN.json --out OUT [--seed 20261130]
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_lift as LL  # noqa: E402
import lib_replace as LR  # noqa: E402
import library as L  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
CAP = LR.CAP
SEED = 20261130


def order_pairs(order, st, seed, tid):
    pairs = [(s, a) for a in order for s in st]
    random.Random("%d:%s" % (seed, tid)).shuffle(pairs)
    return pairs


def run_task(pool, tid, eng, seed):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    checks = 0
    for (ri, ai), at in order_pairs(order, LR.sites(t.src), seed, tid):
        src = LR.replaced(t.src, ri, ai, at, helpers[at])
        if src is None:
            continue
        checks += 1
        if checks > CAP:
            return {"train": False, "all": False, "checks": checks, "capped": True}
        try:
            fn = TA._classify(src)
            if all(fn(m) == lab for m, lab in t.probes):
                return {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False,
                        "fix": "r%d.a%d := %s" % (ri, ai, at), "n_chains": len(cnt[at])}
        except Exception:
            continue
    return {"train": False, "all": False, "checks": checks, "capped": False}


def self_test():
    a = order_pairs(["x", "y"], [(0, 0), (0, 1)], SEED, "t1")
    assert a == order_pairs(["x", "y"], [(0, 0), (0, 1)], SEED, "t1")
    assert sorted(a) == sorted([((0, 0), "x"), ((0, 1), "x"), ((0, 0), "y"), ((0, 1), "y")])
    print("lib_replace_rand self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    eng = L.engines(a.pool)
    rows = {}
    for tid in sorted(json.load(open(a.open_from))["tasks"]):
        rows[tid] = run_task(a.pool, tid, eng, a.seed)
        print(tid, json.dumps(rows[tid]), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"tasks": len(rows), "train": len(tr), "all": sum(r["all"] for r in tr),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in rows.values()), "checks": sum(r["checks"] for r in rows.values()),
         "seed": a.seed}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
