#!/usr/bin/env python3
"""Cross-engine donors (math lane, M12): edits whose material comes from OTHER engines of the same public pool.
Prereg: PREREG_CROSS_DONOR.md. Python 3.9, standard library only, LLM off. Public demo pool: engine.py, probes and
task.json (chain id) of each task only; never oracle.py, claims.json, INDEX.json or a sealed pool.

Two candidate kinds, each one edit, with every helper function the donor material calls copied in when the target
engine lacks it (a dependency type the engine never used: the L4 situation):
  atom: append an atom (comparison) that appears in another engine to one rule of the target;
  rule: insert a whole rule block (try/if/return) from another engine, whose label the target has, at a position.
Donors come from the task's chain-mates first (same `chain`, other stages), then from the rest of the pool.

  python3 -B cross_donor.py run --pool DIR --prior results/two_edit.json --out results/cross_donor.json
  python3 -B cross_donor.py --self-test
"""
import argparse
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import two_edit as TE  # noqa: E402

TA = TE.TA
CAP = 30000


def module_parts(src):
    tree = ast.parse(src)
    helpers = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name != "classify"}
    fn = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "classify")
    blocks = [st for st in fn.body if isinstance(st, ast.Try) and st.body and isinstance(st.body[0], ast.If)]
    return tree, helpers, blocks


def calls(node):
    return {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}


def add_helpers(tree, have, needed, donor_helpers):
    """Insert copies of the donor helpers the target lacks, before classify. Returns the names added."""
    added = []
    for name in sorted(needed - set(have) - {"len", "sum", "bytes", "range"}):
        if name in donor_helpers:
            i = next(k for k, f in enumerate(tree.body) if isinstance(f, ast.FunctionDef) and f.name == "classify")
            tree.body.insert(i, ast.parse(ast.unparse(donor_helpers[name])).body[0])
            added.append(name)
    return added


def donors(pool, tid, chain):
    mates, rest = [], []
    for other in sorted(os.listdir(pool)):
        if other == tid or not os.path.isfile(os.path.join(pool, other, "engine.py")):
            continue
        with open(os.path.join(pool, other, "task.json")) as f:
            ch = json.load(f).get("chain")
        with open(os.path.join(pool, other, "engine.py")) as f:
            src = f.read()
        (mates if ch == chain else rest).append(src)
    return mates, rest


def candidates(src, donor_srcs):
    """Yield (kind, description, edited source, helpers added)."""
    seen_atoms, seen_rules = set(), set()
    _, have, blocks = module_parts(src)
    labels = ast.literal_eval(next(n.value for n in ast.parse(src).body if isinstance(n, ast.Assign)
                                   and getattr(n.targets[0], "id", "") == "LABELS"))
    own_atoms = [{ast.unparse(a) for a in (b.body[0].test.values if isinstance(b.body[0].test, ast.BoolOp) else [b.body[0].test])}
                 for b in blocks]
    for dsrc in donor_srcs:
        _, dh, dblocks = module_parts(dsrc)
        for b in dblocks:
            iff = b.body[0]
            ret = iff.body[0]
            lab = ret.value.value if isinstance(ret, ast.Return) and isinstance(ret.value, ast.Constant) else None
            atoms = iff.test.values if isinstance(iff.test, ast.BoolOp) else [iff.test]
            for a in atoms:
                at = ast.unparse(a)
                if at in seen_atoms:
                    continue
                seen_atoms.add(at)
                for ri in range(len(blocks)):
                    if at in own_atoms[ri]:
                        continue
                    tree, _, tb = module_parts(src)
                    t_if = tb[ri].body[0]
                    new = ast.parse(at, mode="eval").body
                    if isinstance(t_if.test, ast.BoolOp):
                        t_if.test.values.append(new)
                    else:
                        t_if.test = ast.BoolOp(op=ast.And(), values=[t_if.test, new])
                    added = add_helpers(tree, have, calls(new), dh)
                    ast.fix_missing_locations(tree)
                    yield "atom", "r%d += %s" % (ri, at), ast.unparse(tree), added
            bt = ast.unparse(b)
            if lab in labels and bt not in seen_rules:
                seen_rules.add(bt)
                for pos in range(len(blocks) + 1):
                    tree, _, tb = module_parts(src)
                    fn = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "classify")
                    idx = fn.body.index(tb[pos]) if pos < len(tb) else (fn.body.index(tb[-1]) + 1 if tb else len(fn.body))
                    fn.body.insert(idx, ast.parse(bt).body[0])
                    added = add_helpers(tree, have, calls(b), dh)
                    ast.fix_missing_locations(tree)
                    yield "rule", "insert %s rule at %d" % (lab, pos), ast.unparse(tree), added


def run_task(pool, tid):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    with open(os.path.join(d, "task.json")) as f:
        chain = json.load(f).get("chain")
    mates, rest = donors(pool, tid, chain)
    checks, seen = 0, set()
    for source, group in (("chain", mates), ("pool", rest)):
        for kind, desc, src, added in candidates(t.src, group):
            if src in seen:
                continue
            seen.add(src)
            checks += 1
            if checks > CAP:
                return {"train": False, "all": False, "checks": checks, "capped": True}
            try:
                fn = TA._classify(src)
                if all(fn(m) == lab for m, lab in t.probes):
                    return {"train": True, "all": TE.holdout_ok(d, src), "checks": checks, "capped": False, "kind": kind,
                            "donor": source, "helpers_added": added, "fix": desc}
            except Exception:
                continue
    return {"train": False, "all": False, "checks": checks, "capped": False}


def self_test():
    src = "LABELS = ('a', 'unknown')\n\ndef _u8(m, o):\n    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 0) == 1:\n            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n"
    don = src.replace("_u8(m, 0) == 1", "_u8(m, 0) == 1 and _x(m) == 2").replace("def classify", "def _x(m):\n    return 2\n\ndef classify")
    c = list(candidates(src, [don]))
    assert any(k == "atom" and added == ["_x"] for k, _, _, added in c), c
    print("cross_donor self-test: ok")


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
         "all_with_new_helper": sum(r["all"] for r in tr if r.get("helpers_added")),
         "all_from_chain": sum(r["all"] for r in tr if r.get("donor") == "chain"),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "capped": sum(r["capped"] for r in rows.values()), "checks_total": sum(r["checks"] for r in rows.values())}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
