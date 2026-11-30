#!/usr/bin/env python3
"""Rule induction with borrowed relational primitives as features (math lane). Prereg: PREREG_RULE_INDUCE3.md.

rule_induce2.py fit the training probes on 21 of 33 open demo tasks but passed the holdout on 0: 72 holdout false
positives (near-misses accepted) and 68 false negatives. The byte-level features cannot state relations such as a
checksum, which the planted near-misses violate. This operator adds, as candidate features, every atom of the
library (the condition atoms of the engines of OTHER chains, as in library.py), evaluated as a predicate on each
message with the donor's helpers. An atom is a feature when it holds on every positive. Helpers that an induced rule
calls are copied into the engine (cross_donor.add_helpers). Two feature sets:
  full:     rule_induce2's features plus library atoms (primary);
  norange:  the same without range features (secondary: ranges fitted to the positives are the likely false-negative source).
Induction, placement and scoring are rule_induce.py's (greedy minimal set cover only). Reads engine.py, probes and
chain of the public demo pool only; never oracle.py, claims.json, INDEX.json or a sealed pool. Holdout only scores.

  python3 -B rule_induce3.py run --pool DIR --open-from results/lib_lift.json --out results/rule_induce3.json
"""
import argparse
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross_donor as CD  # noqa: E402
import library as L  # noqa: E402
import rule_induce as R  # noqa: E402
import rule_induce2 as R2  # noqa: E402

TA = R.TA


def library_atoms(eng, chain):
    """[(atom text, predicate, donor helpers)] from the engines of other chains, first occurrence per text."""
    out, seen = [], set()
    for _, ch, src in eng:
        if ch == chain:
            continue
        _, helpers, blocks = CD.module_parts(src)
        hsrc = "\n\n".join(ast.unparse(h) for h in helpers.values())
        for b in blocks:
            iff = b.body[0]
            for a in (iff.test.values if isinstance(iff.test, ast.BoolOp) else [iff.test]):
                at = ast.unparse(a)
                if at in seen:
                    continue
                seen.add(at)
                ns = {}
                try:
                    exec(compile(hsrc + "\n\ndef _p(m):\n    return " + at + "\n", "<lib>", "exec"), ns)
                except Exception:
                    continue
                out.append((at, ns["_p"], helpers))
    return out


def safe(p):
    def f(m):
        try:
            return bool(p(m))
        except Exception:
            return False
    return f


def make_features(lib, norange):
    def features(P):
        fs = [f for f in R2.features(P) if not (norange and f[0] == "range")]
        for i, (at, p, _) in enumerate(lib):
            sp = safe(p)
            if all(sp(m) for m in P):
                fs.append(("lib", 1000 + i, at, sp))
        return fs
    return features


def run_task(pool, tid, eng, norange):
    chain = next(ch for x, ch, _ in eng if x == tid)
    lib = library_atoms(eng, chain)
    R.features = make_features(lib, norange)
    d = os.path.join(pool, tid)
    t = TA.task(d)
    base_insert = R.insert

    def insert(src, rules, pos):
        out = base_insert(src, rules, pos)
        tree = ast.parse(out)
        have = {f.name for f in tree.body if isinstance(f, ast.FunctionDef)}
        for _, c in rules:
            for at in c:
                for a, _, dh in lib:
                    if a == at:
                        CD.add_helpers(tree, have, CD.calls(ast.parse(at, mode="eval")), dh)
                        have = {f.name for f in tree.body if isinstance(f, ast.FunctionDef)}
        ast.fix_missing_locations(tree)
        return ast.unparse(tree)

    R.insert = insert
    try:
        r = R.run_task(pool, tid, "minimal")
    finally:
        R.insert = base_insert
    r["lib_atoms_used"] = sum(1 for rule in r.get("rules", []) for at in rule.split(" and ") if any(at == a for a, _, _ in lib))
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
        R2.self_test()
        print("rule_induce3 self-test: ok")
        return 0
    eng = L.engines(a.pool)
    open_ = sorted(json.load(open(a.open_from))["tasks"])
    rows = {}
    for tid in open_:
        rows[tid] = {mode: run_task(a.pool, tid, eng, mode == "norange") for mode in ("full", "norange")}
        print(tid, json.dumps(rows[tid]), flush=True)
    s = {"tasks": len(rows)}
    for mode in ("full", "norange"):
        tr = [r[mode] for r in rows.values() if r[mode]["train"]]
        s[mode] = {"train": len(tr), "all": sum(r["all"] for r in tr),
                   "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
                   "train_with_lib_atom": sum(r["lib_atoms_used"] > 0 for r in tr)}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
