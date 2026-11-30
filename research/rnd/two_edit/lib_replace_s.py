#!/usr/bin/env python3
"""Host site prior for one-atom replacement (math lane, M12). Prereg: PREREG_LIB_REPLACE_S.md.

lib_replace.py tries sites (rule, atom) in source order. RESULTS_LIB_REPLACE.md found that the too-strict atom is
often a protocol-wide one: the same atom text in many rules of the host (e.g. a length-field check). This is host
knowledge, read from the target engine alone. This script is lib_replace.py with one change: within each library
atom, sites are tried in decreasing order of how many rules of the host hold that exact atom text (ties: source
order). Candidate set, library order, cap, scoring and stopping are lib_replace.py's (imported unchanged).

  python3 -B lib_replace_s.py run --pool DIR --open-from results/lib_lift.json --out results/lib_replace_s.json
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
import lib_replace as LR  # noqa: E402
import library as L  # noqa: E402

base_sites = LR.sites


def shared_sites(src):
    _, _, tb = CD.module_parts(src)
    texts = {}
    for ri, b in enumerate(tb):
        test = b.body[0].test
        vals = test.values if isinstance(test, ast.BoolOp) else [test]
        for ai, v in enumerate(vals):
            texts[(ri, ai)] = ast.unparse(v)
    share = collections.Counter(texts.values())
    return sorted(base_sites(src), key=lambda s: (-share[texts[s]], s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    LR.sites = shared_sites
    if a.self_test:
        src = ("LABELS = ('a', 'b', 'unknown')\n\ndef classify(m):\n    try:\n        if m[0] == 1 and m[2] == 9:\n"
               "            return 'a'\n    except IndexError:\n        pass\n    try:\n        if m[0] == 2 and m[2] == 9:\n"
               "            return 'b'\n    except IndexError:\n        pass\n    return 'unknown'\n")
        assert shared_sites(src)[:2] == [(0, 1), (1, 1)], shared_sites(src)
        print("lib_replace_s self-test: ok")
        return 0
    eng = L.engines(a.pool)
    rows = {}
    for tid in sorted(json.load(open(a.open_from))["tasks"]):
        rows[tid] = LR.run_task(a.pool, tid, eng)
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
