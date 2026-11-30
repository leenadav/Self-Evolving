#!/usr/bin/env python3
"""Contrastive tightening with abstention (math lane, M12). Prereg: PREREG_CONTRASTIVE_APPEND.md.

The tasks still open whose training errors are all false positives need a STRICTER rule: an atom true on the
label's correct probes and false on its false positives. The library does not hold one at the right place. This
operator reads it off the training probes, but only when training identifies it: for each label L with false
positives, the candidate atoms are simple byte atoms at offsets 0..31 with constants read off L's correctly labelled
training probes (`_u8(m, o) == v` when one value; `_u8(m, o) in (...)` when 2 or 3 values; the tightest range
`lo <= _u8(m, o) <= hi` when more than one value and not 0..255). An atom is consistent when it holds on every
correctly labelled probe of L and fails on every false positive of L. If EXACTLY ONE atom is consistent for every
such label, each is appended to its label's rule; otherwise the task ABSTAINS. Holdout probes only score.
(fp_version_space.py, a training-only count, motivated it.)

  python3 -B contrastive_append.py run --pool DIR --anatomy results/open_anatomy.json --out OUT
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
import two_edit as TE  # noqa: E402

TA = L.TA


def byte(m, o):
    return m[o] if o < len(m) else None


def consistent(pos, neg):
    out = []
    for o in range(32):
        pv = [byte(m, o) for m in pos]
        if not pv or None in pv:
            continue
        S = sorted(set(pv))
        nv = [byte(m, o) for m in neg]
        cands = []
        if len(S) == 1:
            cands.append(("_u8(m, %d) == %d" % (o, S[0]), lambda x, S=S: x in S))
        elif len(S) <= 3:
            cands.append(("_u8(m, %d) in (%s)" % (o, ", ".join(map(str, S))), lambda x, S=S: x in S))
        lo, hi = S[0], S[-1]
        if len(S) > 1 and (lo, hi) != (0, 255):
            cands.append(("%d <= _u8(m, %d) <= %d" % (lo, o, hi), lambda x, lo=lo, hi=hi: x is not None and lo <= x <= hi))
        out += [txt for txt, f in cands if all(not f(x) for x in nv)]
    return out


def appended(src, lab, at):
    tree, _, tb = CD.module_parts(src)
    for b in tb:
        if next(n.value.value for n in ast.walk(b) if isinstance(n, ast.Return)) != lab:
            continue
        t_if = b.body[0]
        new = ast.parse(at, mode="eval").body
        if isinstance(t_if.test, ast.BoolOp) and isinstance(t_if.test.op, ast.And):
            t_if.test.values.append(new)
        else:
            t_if.test = ast.BoolOp(op=ast.And(), values=[t_if.test, new])
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def run_task(d, labels):
    t = TA.task(d)
    fn = TA._classify(t.src)
    src, fixes = t.src, []
    for lab in labels:
        pos = [m for m, y in t.probes if y == lab and fn(m) == lab]
        neg = [m for m, y in t.probes if y == "unknown" and fn(m) == lab]
        c = consistent(pos, neg)
        if len(c) != 1:
            return {"abstain": True, "label": lab, "n_consistent": len(c), "train": False, "all": False}
        src = appended(src, lab, c[0])
        fixes.append("%s += %s" % (lab, c[0]))
    f2 = TA._classify(src)
    ok = all(f2(m) == y for m, y in t.probes)
    return {"abstain": False, "train": ok, "all": ok and TE.holdout_ok(d, src), "fixes": fixes}


def self_test():
    pos = [bytes([1, 5]), bytes([1, 6])]
    neg = [bytes([2, 5])]
    assert consistent(pos, neg) == ["_u8(m, 0) == 1"], consistent(pos, neg)
    src = ("LABELS = ('a', 'unknown')\n\ndef _u8(m, o):\n    if o >= len(m):\n        raise IndexError(o)\n"
           "    return m[o]\n\ndef classify(m):\n    try:\n        if _u8(m, 1) >= 5:\n            return 'a'\n"
           "    except IndexError:\n        pass\n    return 'unknown'\n")
    f = TA._classify(appended(src, "a", "_u8(m, 0) == 1"))
    assert f(bytes([1, 5])) == "a" and f(bytes([2, 5])) == "unknown"
    print("contrastive_append self-test: ok")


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
        if r["fn"] or r["conf"]:
            continue
        rows[tid] = run_task(os.path.join(a.pool, tid), sorted({k[5:] for k in r["by"]}))
        print(tid, json.dumps(rows[tid]), flush=True)
    tr = [r for r in rows.values() if r["train"]]
    s = {"tasks": len(rows), "abstain": sum(r["abstain"] for r in rows.values()), "train": len(tr),
         "all": sum(r["all"] for r in tr), "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
