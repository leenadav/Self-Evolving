#!/usr/bin/env python3
"""Rule induction from the training probes (math lane, M12 follow-up). Prereg: PREREG_RULE_INDUCE.md.

After the whole demo ladder (127 of 160), 33 tasks stay open. Of these, 8 are covered only by inserting a WHOLE rule
copied from a later stage of the task's own chain (a leak). No other chain holds such a rule, so borrowing cannot
supply it. This operator builds the rule from the task's own labelled TRAINING probes instead: primitive discovery
from data, with no donor material at all.

For each label L that the engine gets wrong on some training probe:
  P = the training probes labelled L (variant "all"; if no consistent rule, the wrong ones only: variant "wrong");
  N = the training probes with any other label;
  features true on every message of P: len(m) == c (or len(m) >= c), m[o] == v (from the start) and
  m[len(m) - k] == v (from the end), over the bytes P has in common;
  mode "minimal": greedy set cover of N (the feature that excludes most remaining negatives first; ties: length
  features, then the lowest offset); mode "specific": every feature.
The rule `try: if <conj>: return L / except IndexError: pass` is inserted at the top of classify (position 0), else
before the final return. All induced rules (one per wrong label) are added together. Training probes only choose;
holdout probes only score. Reads engine.py and probes only. Never oracle.py, claims.json, INDEX.json or a sealed pool.

  python3 -B rule_induce.py run --pool DIR --open-from results/lib_lift.json --out results/rule_induce.json
  python3 -B rule_induce.py --self-test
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


def features(P):
    lens = {len(m) for m in P}
    lo = min(lens)
    out = []
    if len(lens) == 1:
        out.append(("len", 0, "len(m) == %d" % lo, lambda m, c=lo: len(m) == c))
    else:
        out.append(("len", 0, "len(m) >= %d" % lo, lambda m, c=lo: len(m) >= c))
    for o in range(lo):
        vs = {m[o] for m in P}
        if len(vs) == 1:
            v = vs.pop()
            out.append(("head", o, "m[%d] == %d" % (o, v), lambda m, o=o, v=v: len(m) > o and m[o] == v))
    for k in range(1, lo + 1):
        vs = {m[len(m) - k] for m in P}
        if len(vs) == 1 and len(lens) > 1:
            v = vs.pop()
            out.append(("tail", k, "m[len(m) - %d] == %d" % (k, v), lambda m, k=k, v=v: len(m) >= k and m[len(m) - k] == v))
    return out


def conj(P, N, mode):
    fs = features(P)
    if mode == "specific":
        chosen = fs
    else:
        chosen, left = [], list(N)
        while left:
            best = max(fs, key=lambda f: (sum(not f[3](m) for m in left), f[0] == "len", -f[1]))
            if not any(not best[3](m) for m in left):
                return None
            chosen.append(best)
            left = [m for m in left if best[3](m)]
    if any(all(f[3](m) for f in chosen) for m in N):
        return None
    return [f[2] for f in chosen]


def insert(src, rules, pos):
    tree = ast.parse(src)
    fn = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "classify")
    for lab, c in rules:
        blk = ast.parse("try:\n    if %s:\n        return %r\nexcept IndexError:\n    pass\n" % (" and ".join(c), lab)).body[0]
        fn.body.insert(0 if pos == "top" else len(fn.body) - 1, blk)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def run_task(pool, tid, mode):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    fn0 = TA._classify(t.src)
    wrong = sorted({lab for m, lab in t.probes if fn0(m) != lab})
    tried = []
    for pos in ("top", "end"):
        rules, variants = [], []
        for lab in wrong:
            N = [m for m, l in t.probes if l != lab]
            c, var = None, None
            for var in ("all", "wrong"):
                P = [m for m, l in t.probes if l == lab and (var == "all" or fn0(m) != lab)]
                c = conj(P, N, mode)
                if c is not None:
                    break
            if c is None:
                rules = None
                break
            rules.append((lab, c))
            variants.append(var)
        if rules is None:
            continue
        src = insert(t.src, rules, pos)
        tried.append(pos)
        try:
            fn = TA._classify(src)
            if all(fn(m) == lab for m, lab in t.probes):
                return {"train": True, "all": TE.holdout_ok(d, src), "pos": pos, "labels": wrong, "variants": variants,
                        "rules": [" and ".join(c) for _, c in rules], "n_atoms": sum(len(c) for _, c in rules)}
        except Exception:
            continue
    return {"train": False, "all": False, "labels": wrong, "tried": tried}


def self_test():
    P = [bytes([1, 2, 9, 7]), bytes([1, 3, 9, 7])]
    N = [bytes([1, 2, 8, 7]), bytes([5, 5, 5, 5])]
    assert conj(P, N, "minimal") == ["m[2] == 9"], conj(P, N, "minimal")
    assert conj([bytes([1])], [bytes([1])], "minimal") is None
    src = "LABELS = ('a', 'unknown')\n\ndef classify(m):\n    return 'unknown'\n"
    fn = TA._classify(insert(src, [("a", ["m[2] == 9"])], "top"))
    assert fn(P[0]) == "a" and fn(N[0]) == "unknown" and fn(b"") == "unknown"
    print("rule_induce self-test: ok")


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
    open_ = sorted(json.load(open(a.open_from))["tasks"])
    rows = {}
    for tid in open_:
        rows[tid] = {mode: run_task(a.pool, tid, mode) for mode in ("minimal", "specific")}
        print(tid, json.dumps(rows[tid]), flush=True)
    s = {"tasks": len(rows)}
    for mode in ("minimal", "specific"):
        tr = [r[mode] for r in rows.values() if r[mode]["train"]]
        s[mode] = {"train": len(tr), "all": sum(r["all"] for r in tr),
                   "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None}
    json.dump({"summary": s, "tasks": rows}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
