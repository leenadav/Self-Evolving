#!/usr/bin/env python3
"""Host-typed refit of a blocking atom (math lane, M12). Prereg: PREREG_HOST_REFIT.md.

The host engine supplies the TYPE of the repair; the task's training probes supply only its constant. For a label L
with false negatives, the blocking atom is the one atom of L's rule that is False on every missed probe of L while
all of L's other atoms are True on them (training probes only). If it is a single comparison `A == B`, the refit
replaces it by `A == v` / `A in (v1, ...)` when B is a constant, else by `(A) - (B) == v` / `(A) - (B) in (...)`,
where the values are those the left side (or the difference) takes on ALL training probes labelled L, at most 3
distinct values. The fix must be clean (it may add no training error), as in lib_replace_d.py; labels are handled
most errors first, and the task abstains when a label has no unique blocking `==` atom, more than 3 values, or an
unclean refit. Holdout probes only score. No library is read.

  python3 -B host_refit.py run --pool DIR --anatomy results/open_anatomy.json --out OUT
"""
import argparse
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross_donor as CD  # noqa: E402
import lib_replace as LR  # noqa: E402
import lib_replace_d as LD  # noqa: E402
import library as L  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA


def helper_ns(src):
    tree, _, _ = CD.module_parts(src)
    ns = {}
    exec(compile(ast.Module(body=[f for f in tree.body if isinstance(f, ast.FunctionDef)], type_ignores=[]),
                 "<h>", "exec"), ns)
    return ns


def ev(txt, ns, m):
    try:
        return eval(txt, dict(ns, m=m))
    except Exception:
        return None


def rule_sites(src, lab):
    _, _, tb = CD.module_parts(src)
    out = []
    for ri, b in enumerate(tb):
        if next(n.value.value for n in ast.walk(b) if isinstance(n, ast.Return)) != lab:
            continue
        test = b.body[0].test
        vals = test.values if isinstance(test, ast.BoolOp) else [test]
        out += [(ri, ai, v) for ai, v in enumerate(vals)]
    return out


def refit(src, probes, lab, missed):
    ns = helper_ns(src)
    st = rule_sites(src, lab)
    block = None
    for ri, ai, v in st:
        txt = ast.unparse(v)
        if all(ev(txt, ns, m) is False or ev(txt, ns, m) is None for m in missed) and all(
                all(ev(ast.unparse(w), ns, m) for r2, a2, w in st if (r2, a2) != (ri, ai) and r2 == ri)
                for m in missed):
            if block is not None:
                return None, "two blocking atoms"
            block = (ri, ai, v)
    if block is None:
        return None, "no blocking atom"
    ri, ai, v = block
    if not (isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], ast.Eq)):
        return None, "blocking atom not an equality"
    A, B = ast.unparse(v.left), ast.unparse(v.comparators[0])
    const = isinstance(v.comparators[0], ast.Constant)
    expr = A if const else "(%s) - (%s)" % (A, B)
    vals = {ev(expr, ns, m) for m, y in probes if y == lab}
    if None in vals or len(vals) > 3:
        return None, "values %s" % ("unreadable" if None in vals else len(vals))
    vs = sorted(vals)
    new = "%s == %d" % (expr, vs[0]) if len(vs) == 1 else "%s in (%s)" % (expr, ", ".join(map(str, vs)))
    return (ri, ai, new), None


def run_task(d, labs_hint=None):
    t = TA.task(d)
    src = t.src
    E = LD.errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    fixes = []
    for lab in labs:
        missed = [t.probes[i][0] for i, v in E.items() if v == lab and t.probes[i][1] == lab]
        if not missed:
            return {"abstain": True, "why": "%s: not a false-negative label" % lab, "train": False, "all": False}
        fx, why = refit(src, t.probes, lab, missed)
        if fx is None:
            return {"abstain": True, "why": "%s: %s" % (lab, why), "train": False, "all": False, "fixes": fixes}
        ri, ai, new = fx
        out = LR.replaced(src, ri, ai, new, {})
        rest = {i for i, v in E.items() if v != lab}
        e2 = LD.errors(out, t.probes) if out else None
        if e2 is None or not set(e2) <= rest:
            return {"abstain": True, "why": "%s: unclean" % lab, "train": False, "all": False, "fixes": fixes}
        src, E = out, e2
        fixes.append("%s: r%d.a%d := %s" % (lab, ri, ai, new))
    ok = not E
    return {"abstain": False, "train": ok, "all": ok and TE.holdout_ok(d, src), "fixes": fixes}


def self_test():
    src = ("LABELS = ('a', 'unknown')\n\ndef _u8(m, o):\n    if o >= len(m):\n        raise IndexError(o)\n"
           "    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 0) == 1 and _u8(m, 1) + 2 == len(m):\n"
           "            return 'a'\n    except IndexError:\n        pass\n    return 'unknown'\n")
    probes = [(bytes([1, 0, 9]), "a"), (bytes([1, 1, 9]), "a"), (bytes([2, 1, 9]), "unknown")]
    fx, why = refit(src, probes, "a", [probes[0][0]])
    assert fx == (0, 1, "(_u8(m, 1) + 2) - (len(m)) in (-1, 0)"), (fx, why)
    print("host_refit self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--anatomy")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    rows = {}
    for tid, r in sorted(json.load(open(a.anatomy)).items()):
        if not r["fn"]:
            continue
        rows[tid] = run_task(os.path.join(a.pool, tid))
        print(tid, json.dumps(rows[tid]), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"tasks": len(rows), "abstain": sum(r["abstain"] for r in rows.values()), "train": len(tr),
         "all": sum(r["all"] for r in tr), "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
