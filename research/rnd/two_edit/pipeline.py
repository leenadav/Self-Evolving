#!/usr/bin/env python3
"""Ordered repair pipeline, scored offline on an operator matrix (math lane, M15 §4). Prereg: PREREG_PIPELINE_MATRIX.md.

Input: pipeline_matrix.py's output (every operator run on every task of M, with train, all and CPU seconds).
An ORDER walks a task's operators in turn; the first operator whose fix passes training CLAIMS the task (later
operators are not charged). A claim is a cover if its holdout passes, and a WRONG claim otherwise. The cost of a task
is the CPU of every operator tried, up to and including the claimant (all of them if none claims).

Orders:
  ladder: the order the sealed ladder runs them (rev 2.1 steps 3 and 5, lib_lib, A steps 6 and 7, C step 9, C step
          10, then the host refit of D and E): library, lib_compose, lib_lib, lib_replace, lib_replace_t2,
          lib_replace_d, contrastive_eq, host_refit_guard2.
  pc:     M15 §4's demo p/c order, ignoring anatomy: host_refit_guard2, contrastive_eq, lib_lib, lib_compose,
          lib_replace_t2, library, lib_replace_d, lib_replace_sim.
  routed: M15 §4's routing by training anatomy. False negatives only: host_refit_guard2, then lib_replace_d if the
          errors span >= 2 labels else lib_replace_sim, then lib_replace_t2. False positives only: contrastive_eq,
          lib_lib, lib_compose, library. Both kinds, or no anatomy row: the pc order.
  measured: every operator by its p/c measured on this matrix (p = covers / |M|, c = mean CPU), highest first.
            It is descriptive and in-sample, so it is an upper reference, not a candidate.

  python3 -B pipeline.py --matrix results/pipeline_matrix.json --out results/pipeline.json
"""
import argparse
import json
import sys

LADDER = ["library", "lib_compose", "lib_lib", "lib_replace", "lib_replace_t2", "lib_replace_d", "contrastive_eq",
          "host_refit_guard2"]
PC = ["host_refit_guard2", "contrastive_eq", "lib_lib", "lib_compose", "lib_replace_t2", "library", "lib_replace_d",
      "lib_replace_sim"]
FP_BRANCH = ["contrastive_eq", "lib_lib", "lib_compose", "library"]


def route(an):
    if not an:
        return PC, "mixed"
    fn, fp, labs = an.get("fn", 0), an.get("fp", 0), len(an.get("by", {}))
    if fn and not fp:
        return ["host_refit_guard2", "lib_replace_d" if labs >= 2 else "lib_replace_sim", "lib_replace_t2"], "fn"
    if fp and not fn:
        return FP_BRANCH, "fp"
    return PC, "mixed"


def walk(row, order):
    cost = 0.0
    for op in order:
        x = row[op]
        cost += x["cpu"]
        if x["train"]:
            return op, bool(x["all"]), cost
    return None, False, cost


def score(tasks, order_of):
    s = {"claimed": 0, "covered": 0, "wrong": 0, "cpu": 0.0, "claims_by": {}, "branches": {}}
    for tid, row in sorted(tasks.items()):
        order, br = order_of(row)
        s["branches"][br] = s["branches"].get(br, 0) + 1
        op, ok, cost = walk(row, order)
        s["cpu"] += cost
        if op:
            s["claimed"] += 1
            s["covered"] += ok
            s["wrong"] += not ok
            s["claims_by"][op] = s["claims_by"].get(op, 0) + 1
    s["cpu"] = round(s["cpu"], 1)
    return s


def per_op(tasks, ops):
    n = len(tasks)
    out = {}
    for op in ops:
        xs = [r[op] for r in tasks.values()]
        cov = sum(x["all"] for x in xs)
        tr = sum(x["train"] for x in xs)
        c = sum(x["cpu"] for x in xs) / n
        out[op] = {"p": round(cov / n, 4), "c_cpu": round(c, 3), "p_over_c": round(cov / n / c, 5) if c else None,
                   "train": tr, "all": cov, "wrong": tr - cov, "errors": sum(x["rc"] != 0 for x in xs)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matrix")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        z = {"cpu": 1.0, "train": False, "all": False, "rc": 0}
        row = {op: dict(z) for op in set(LADDER + PC)}
        row["lib_lib"] = {"cpu": 2.0, "train": True, "all": False, "rc": 0}
        assert walk(row, LADDER) == ("lib_lib", False, 4.0)
        assert route({"fn": 3, "fp": 0, "by": {"a": 1, "b": 2}})[0][1] == "lib_replace_d"
        assert route({"fn": 0, "fp": 2, "by": {"a": 2}})[1] == "fp" and route(None)[1] == "mixed"
        print("pipeline self-test: ok")
        return 0
    m = json.load(open(a.matrix))
    tasks = {t: r for t, r in m["tasks"].items()}
    ops = [o for o in m["ops"]]
    po = per_op(tasks, ops)
    measured = sorted(ops, key=lambda o: -(po[o]["p_over_c"] or 0))
    res = {
        "n_tasks": len(tasks),
        "union_covered": sum(any(r[o]["all"] for o in ops) for r in tasks.values()),
        "per_op": po,
        "orders": {
            "ladder": score(tasks, lambda r: (LADDER, "all")),
            "pc": score(tasks, lambda r: (PC, "all")),
            "routed": score(tasks, lambda r: route((r.get("_anatomy") or {}).get("row"))),
            "measured": score(tasks, lambda r: (measured, "all")),
        },
        "measured_order": measured,
    }
    json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps({k: {x: v[x] for x in ("claimed", "covered", "wrong", "cpu")} for k, v in res["orders"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
