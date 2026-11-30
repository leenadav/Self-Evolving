#!/usr/bin/env python3
"""Rule induction with a borrowed TYPE prior (math lane). Prereg: PREREG_RULE_INDUCE4.md.

M12 §4c: the hidden rules hold atoms that no training near-miss violates, so a minimal learner drops them, and the
holdout near-misses on them become false positives. The fix proposed there is a prior over atom types, here the
simplest one available without host knowledge: every RELATIONAL library atom that holds on all positives is kept,
whether training needs it or not. Relational means the atom reads the message at least twice (e.g. a length field
against len(m), a checksum against a slice). Constant comparisons are not added. Ranges are dropped (the norange
feature set). Otherwise this is rule_induce3's operator, imported unchanged: the greedy minimal cover runs first,
then the typed atoms are appended. Adding conjuncts that hold on every positive keeps every training positive and
can only remove false positives. Reads engine.py, probes and chain only. Holdout only scores.

  python3 -B rule_induce4.py run --pool DIR --open-from results/lib_lift.json --out results/rule_induce4.json
"""
import argparse
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import library as L  # noqa: E402
import rule_induce as R  # noqa: E402
import rule_induce3 as R3  # noqa: E402


def relational(at):
    return sum(isinstance(n, ast.Name) and n.id == "m" for n in ast.walk(ast.parse(at, mode="eval"))) >= 2


def make_conj(lib):
    base = R.conj

    def conj(P, N, mode):
        c = base(P, N, "minimal")
        if c is None:
            return None
        for at, p, _ in lib:
            sp = R3.safe(p)
            if at not in c and relational(at) and all(sp(m) for m in P):
                c.append(at)
        return c
    return conj


def run_task(pool, tid, eng):
    chain = next(ch for x, ch, _ in eng if x == tid)
    lib = R3.library_atoms(eng, chain)
    base = R.conj
    R.conj = make_conj(lib)
    try:
        r = R3.run_task(pool, tid, eng, True)
    finally:
        R.conj = base
    r["typed_atoms"] = sum(relational(at) for rule in r.get("rules", []) for at in rule.split(" and ") if any(at == a for a, _, _ in lib))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        assert relational("_u8(m, 1) & 127 == len(m) - 5") and not relational("_u8(m, 0) == 116")
        print("rule_induce4 self-test: ok")
        return 0
    eng = L.engines(a.pool)
    open_ = sorted(json.load(open(a.open_from))["tasks"])
    rows = {}
    for tid in open_:
        rows[tid] = run_task(a.pool, tid, eng)
        print(tid, json.dumps(rows[tid]), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"tasks": len(rows), "train": len(tr), "all": sum(r["all"] for r in tr),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
