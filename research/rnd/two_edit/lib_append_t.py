#!/usr/bin/env python3
"""Templated append (math lane, M12). Prereg: PREREG_LIB_APPEND_T.md.

lib_replace_t.py borrows a relational form, re-instantiates its offsets and REPLACES one atom. This operator
APPENDS the re-instantiated form to one rule instead (a missing relation, not a too-strict one). Offsets: the first
slot takes an offset that some atom of that rule already reads, the others range over 0..15 (as lib_replace_t).
Instances whose two sides are syntactically equal (tautologies) are skipped. Order: library forms by the number of
other chains holding them, then rules in source order, then instances. Stop at the first training pass, cap CAP.
Targets: the tasks lib_replace_t left uncovered. Holdout only scores. Reads engine.py, probes and chain only.

  python3 -B lib_append_t.py run --pool DIR --open-from results/lib_replace_t.json --out results/lib_append_t.json
"""
import argparse
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross_donor as CD  # noqa: E402
import lib_lift as LL  # noqa: E402
import lib_replace_t as RT  # noqa: E402
import library as L  # noqa: E402
import rule_induce4 as R4  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
CAP = 60000


def tautology(txt):
    n = ast.parse(txt, mode="eval").body
    return isinstance(n, ast.Compare) and len(n.comparators) == 1 and ast.dump(n.left) == ast.dump(n.comparators[0])


def appended(src, ri, at, dh):
    tree, have, tb = CD.module_parts(src)
    t_if = tb[ri].body[0]
    vals = t_if.test.values if isinstance(t_if.test, ast.BoolOp) else [t_if.test]
    if at in {ast.unparse(v) for v in vals}:
        return None
    new = ast.parse(at, mode="eval").body
    if isinstance(t_if.test, ast.BoolOp):
        t_if.test.values.append(new)
    else:
        t_if.test = ast.BoolOp(op=ast.And(), values=[t_if.test, new])
    CD.add_helpers(tree, have, CD.calls(new), dh)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    order = [a for a in order if R4.relational(a) and len(RT.slots(ast.parse(a, mode="eval"))) <= 2]
    _, _, tb = CD.module_parts(t.src)
    rule_offsets = []
    for b in tb:
        rule_offsets.append({s.value for s in RT.slots(b.body[0].test)})
    checks, tried = 0, set()
    for at in order:
        for ri, own in enumerate(rule_offsets):
            for inst in RT.instances(at, own):
                if (ri, inst) in tried or tautology(inst):
                    continue
                tried.add((ri, inst))
                src = appended(t.src, ri, inst, helpers[at])
                if src is None:
                    continue
                checks += 1
                if checks > CAP:
                    return {"train": False, "all": False, "checks": checks, "capped": True}
                try:
                    fn = TA._classify(src)
                    if all(fn(m) == lab for m, lab in t.probes):
                        return {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False,
                                "fix": "r%d += %s" % (ri, inst), "from": at, "n_chains": len(cnt[at])}
                except Exception:
                    continue
    return {"train": False, "all": False, "checks": checks, "capped": False}


def self_test():
    assert tautology("_u8(m, 12) == _u8(m, 12)") and not tautology("_u8(m, 12) == _u8(m, 11)")
    print("lib_append_t self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    eng = L.engines(a.pool)
    src = json.load(open(a.open_from))["tasks"]
    rows = {}
    for tid in sorted(src):
        if src[tid].get("all"):
            continue
        rows[tid] = run_task(a.pool, tid, eng)
        print(tid, json.dumps(rows[tid]), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"tasks": len(rows), "train": len(tr), "all": sum(r["all"] for r in tr),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in rows.values()), "checks": sum(r["checks"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
