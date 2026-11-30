#!/usr/bin/env python3
"""Descriptive: for each false negative training probe of an open task, which atoms of the rule for its true label
evaluate False (math lane, M12). Training probes only. Prints, per task and missed label, the counter of the sets of
failing atom texts.

  python3 -B open_block.py --pool DIR --anatomy results/open_anatomy.json
"""
import argparse
import ast
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross_donor as CD  # noqa: E402
import library as L  # noqa: E402

TA = L.TA


def rule_atoms(src):
    tree, _, tb = CD.module_parts(src)
    out = []
    for b in tb:
        test = b.body[0].test
        vals = test.values if isinstance(test, ast.BoolOp) else [test]
        lab = next(n.value.value for n in ast.walk(b) if isinstance(n, ast.Return))
        out.append((lab, [ast.unparse(v) for v in vals]))
    return tree, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--anatomy")
    a = ap.parse_args()
    an = json.load(open(a.anatomy))
    for tid, r in sorted(an.items()):
        if not r["fn"]:
            continue
        d = os.path.join(a.pool, tid)
        t = TA.task(d)
        tree, rules = rule_atoms(t.src)
        ns = {}
        exec(compile(ast.Module(body=[f for f in tree.body if isinstance(f, ast.FunctionDef)], type_ignores=[]),
                     "<h>", "exec"), ns)
        fn = TA._classify(t.src)
        prof = collections.defaultdict(collections.Counter)
        for m, lab in t.probes:
            if lab == "unknown" or fn(m) != "unknown":
                continue
            for rl, atoms in rules:
                if rl != lab:
                    continue
                bad = []
                for at in atoms:
                    try:
                        ok = eval(at, dict(ns, m=m))
                    except Exception:
                        ok = False
                    if not ok:
                        bad.append(at)
                prof[lab][tuple(bad)] += 1
        print("==", tid)
        for lab, c in prof.items():
            for k, v in c.most_common():
                print("  ", lab, v, list(k))


if __name__ == "__main__":
    sys.exit(main())
