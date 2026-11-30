#!/usr/bin/env python3
"""Lifted pair edits on the T demo tasks that greedy two-edit closure left open (math lane, M12, H-M-13).
Prereg: PREREG_LIFTED.md. Python 3.9, standard library only, LLM off. Public demo pool files only (as two_edit.py).

A lifted pair applies one edit template (kind, value rule, offset) at a site and then at a second site of the same form
(key): for atom sites, another atom with the same key; for rule sites (add-atom), another rule. The second edit's value
is computed on the once-edited engine. Unlike greedy closure, neither edit has to be a clean partial on its own.

  python3 -B lifted.py run --pool /mnt/project-files/t_public/demo_pool --prior results/two_edit.json --out results/lifted.json
  python3 -B lifted.py --self-test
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
CAP = 20000  # lifted-pair checks per task


def lifted_pairs(t):
    """(first text, second site id, tail) for every single candidate whose site has a same-key sibling."""
    by_key = {}
    for s in t.sites:
        by_key.setdefault(s["key"], []).append(s["id"])
    return by_key


def run_task(d, tmp):
    t = TA.task(d)
    by_key = lifted_pairs(t)
    key_of = {s["id"]: s["key"] for s in t.sites}
    checks, seen = 0, set()
    for _, text in TE.candidates(d):
        sid, kind, vrule, off = text.split()
        if kind == "drop-atom":
            continue
        src1 = t.materialise(text)
        if src1 is None:
            continue
        sibs = [x for x in by_key.get(key_of[sid], []) if x != sid]
        if not sibs:
            continue
        e = TE.edited_dir(d, src1, tmp)
        try:
            t1 = TA.Task(e)
        except Exception:
            shutil.rmtree(e, ignore_errors=True)
            continue
        for s2 in sibs:
            if checks >= CAP:
                shutil.rmtree(e, ignore_errors=True)
                return {"lifted_train": False, "lifted_all": False, "checks": checks, "capped": True}
            src2 = t1.materialise("%s %s %s %s" % (s2, kind, vrule, off))
            if src2 is None or src2 in seen:
                continue
            seen.add(src2)
            checks += 1
            try:
                fn = TA._classify(src2)
                if all(fn(m) == lab for m, lab in t.probes):
                    shutil.rmtree(e, ignore_errors=True)
                    return {"lifted_train": True, "lifted_all": TE.holdout_ok(d, src2), "checks": checks, "capped": False,
                            "fix": [text, "%s %s %s %s" % (s2, kind, vrule, off)]}
            except Exception:
                continue
        shutil.rmtree(e, ignore_errors=True)
    return {"lifted_train": False, "lifted_all": False, "checks": checks, "capped": False}


def self_test():
    class T:
        sites = [{"id": "r0.a0", "key": "k"}, {"id": "r1.a0", "key": "k"}, {"id": "r0.new", "key": "rule"}]
    assert lifted_pairs(T()) == {"k": ["r0.a0", "r1.a0"], "rule": ["r0.new"]}
    print("lifted self-test: ok")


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
    tmp = tempfile.mkdtemp(prefix="lifted_")
    try:
        for tid in sorted(prior):
            p = prior[tid]
            if p["single_all"] or p.get("two_all"):
                continue  # covered already; only the open tasks are tried
            r = run_task(os.path.join(a.pool, tid), tmp)
            r["had_clean_partial"] = p["n_clean_partial"] > 0
            rows[tid] = r
            print(tid, json.dumps(r), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    tr = [r for r in rows.values() if r["lifted_train"]]
    s = {"open_tasks": len(rows), "lifted_train": len(tr), "lifted_all": sum(r["lifted_all"] for r in tr),
         "lifted_all_no_partial": sum(r["lifted_all"] for r in tr if not r["had_clean_partial"]),
         "holdout_pass_rate": (sum(r["lifted_all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in rows.values()), "checks_total": sum(r["checks"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
