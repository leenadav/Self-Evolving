#!/usr/bin/env python3
"""Similarity order for one-atom replacement (math lane, M12). Prereg: PREREG_LIB_REPLACE_SIM.md.

RESULTS_LIB_REPLACE_S.md: the cost of replacement is in the library dimension. This script keeps lib_replace.py's
candidate set (every site x every library atom, verbatim, helpers copied) and cap, but orders the PAIRS jointly by the
similarity between the host atom at the site and the library atom, descending; ties by the library frequency order,
then site order. Similarity = Jaccard index of their token sets, where a token is a called function name, an integer
literal, or the name `len` (e.g. `_u8(m, 1) == len(m) - 5` -> {_u8, 1, len, 5}). Host knowledge only: the site atom
is read from the target engine. Scoring and stopping are lib_replace.py's (imported unchanged).

  python3 -B lib_replace_sim.py run --pool DIR --open-from results/lib_replace_shardK_in.json --out OUT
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
import lib_replace as LR  # noqa: E402
import library as L  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
CAP = LR.CAP


def tokens(txt):
    out = set()
    for n in ast.walk(ast.parse(txt, mode="eval")):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            out.add(n.func.id)
        elif isinstance(n, ast.Constant) and isinstance(n.value, int):
            out.add(n.value)
    return out


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    rank = {a: i for i, a in enumerate(order)}
    _, _, tb = CD.module_parts(t.src)
    site_tok = {}
    for ri, b in enumerate(tb):
        test = b.body[0].test
        vals = test.values if isinstance(test, ast.BoolOp) else [test]
        for ai, v in enumerate(vals):
            site_tok[(ri, ai)] = tokens(ast.unparse(v))
    lib_tok = {a: tokens(a) for a in order}
    pairs = sorted(((s, a) for s in site_tok for a in order),
                   key=lambda p: (-jaccard(site_tok[p[0]], lib_tok[p[1]]), rank[p[1]], p[0]))
    checks = 0
    for (ri, ai), at in pairs:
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
                        "fix": "r%d.a%d := %s" % (ri, ai, at), "n_chains": len(cnt[at]),
                        "sim": jaccard(site_tok[(ri, ai)], lib_tok[at])}
        except Exception:
            continue
    return {"train": False, "all": False, "checks": checks, "capped": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        assert tokens("_u8(m, 1) == len(m) - 5") == {"_u8", 1, "len", 5}
        assert jaccard({1, 2}, {2, 3}) == 1 / 3
        print("lib_replace_sim self-test: ok")
        return 0
    eng = L.engines(a.pool)
    rows = {}
    for tid in sorted(json.load(open(a.open_from))["tasks"]):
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
