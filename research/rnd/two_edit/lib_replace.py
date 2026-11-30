#!/usr/bin/env python3
"""Replace one atom by a library atom (math lane, M12). Prereg: PREREG_LIB_REPLACE.md.

Every earlier library operator APPENDS a borrowed atom, so a rule whose atom has gone too strict cannot be repaired by
them. This operator REPLACES one atom of one rule of the target engine by a library atom: a condition atom of the
engines of other chains (lib_lift.atoms_by_freq, the library frequency order), copying missing helpers. Candidate
order: library atoms by the number of other chains holding them (descending), then the target's rules and atoms in
source order. Stop at the first training pass, cap CAP checks. Holdout only scores. Reads engine.py, probes and chain
only. Never oracle.py, claims.json, INDEX.json or a sealed pool.

  python3 -B lib_replace.py run --pool DIR --open-from results/lib_lift.json --out results/lib_replace.json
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
import library as L  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
CAP = 60000


def sites(src):
    _, _, tb = CD.module_parts(src)
    out = []
    for ri, b in enumerate(tb):
        test = b.body[0].test
        n = len(test.values) if isinstance(test, ast.BoolOp) else 1
        out += [(ri, ai) for ai in range(n)]
    return out


def replaced(src, ri, ai, at, dh):
    tree, have, tb = CD.module_parts(src)
    t_if = tb[ri].body[0]
    new = ast.parse(at, mode="eval").body
    if isinstance(t_if.test, ast.BoolOp):
        if ast.unparse(t_if.test.values[ai]) == at:
            return None
        t_if.test.values[ai] = new
    else:
        if ast.unparse(t_if.test) == at:
            return None
        t_if.test = new
    CD.add_helpers(tree, have, CD.calls(new), dh)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    st = sites(t.src)
    checks = 0
    for at in order:
        for ri, ai in st:
            src = replaced(t.src, ri, ai, at, helpers[at])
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
    src = "LABELS = ('a', 'unknown')\n\ndef classify(m):\n    try:\n        if m[0] == 1 and m[1] == 2:\n            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n"
    assert sites(src) == [(0, 0), (0, 1)]
    out = replaced(src, 0, 1, "m[1] == 3", {})
    assert TA._classify(out)(bytes([1, 3])) == "a" and TA._classify(out)(bytes([1, 2])) == "unknown"
    print("lib_replace self-test: ok")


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
