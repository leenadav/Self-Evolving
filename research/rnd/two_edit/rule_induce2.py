#!/usr/bin/env python3
"""Rule induction with bit-mask, range and byte-relation features (math lane). Prereg: PREREG_RULE_INDUCE2.md.

rule_induce.py (constant bytes and length only) found no consistent rule on the 8 rule-leak tasks: the training
negatives include near-misses that share every constant byte of the positives. A diagnosis on 3 of those tasks
(t0e1d6f8d9432, t49dd0f76c29c, t0eb1025b8570; done AFTER that run and disclosed in the prereg) showed fields whose
values vary but share bits (e.g. {9, 137} share the low 7 bits). This operator adds, on top of rule_induce's features:
  mask:  m[o] & M == v, with M the bits constant across the positives at offset o (0 < M < 255);
  range: lo <= m[o] <= hi, with lo and hi the positives' extremes (when not 0..255);
  rel:   m[i] == m[j], for i < j inside the common prefix, when it holds on every positive.
Same induction (greedy set cover = minimal; all features = specific), same placement and scoring as rule_induce.py,
whose run_task loop is reused with this feature set. Reads engine.py and probes only; holdout only scores.

  python3 -B rule_induce2.py run --pool DIR --open-from results/lib_lift.json --out results/rule_induce2.json
"""
import argparse
import json
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rule_induce as R  # noqa: E402

base_features = R.features


def features(P):
    out = list(base_features(P))
    lo = min(len(m) for m in P)
    for o in range(lo):
        vs = [m[o] for m in P]
        if len(set(vs)) == 1:
            continue
        diff = 0
        for v in vs:
            diff |= v ^ vs[0]
        M = (~diff) & 0xFF
        if M:
            v = vs[0] & M
            out.append(("mask", o, "m[%d] & %d == %d" % (o, M, v), lambda m, o=o, M=M, v=v: len(m) > o and m[o] & M == v))
        a, b = min(vs), max(vs)
        if (a, b) != (0, 255):
            out.append(("range", o, "%d <= m[%d] <= %d" % (a, o, b), lambda m, o=o, a=a, b=b: len(m) > o and a <= m[o] <= b))
    for i in range(lo):
        for j in range(i + 1, lo):
            if all(m[i] == m[j] for m in P) and len({m[i] for m in P}) > 1:
                out.append(("rel", i, "m[%d] == m[%d]" % (i, j), lambda m, i=i, j=j: len(m) > j and m[i] == m[j]))
    return out


def self_test():
    P = [bytes([9, 1]), bytes([137, 2])]
    f = {x[2] for x in features(P)}
    assert "m[0] & 127 == 9" in f and "1 <= m[1] <= 2" in f, f
    print("rule_induce2 self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    R.features = features
    if a.self_test:
        self_test()
        return 0
    open_ = sorted(json.load(open(a.open_from))["tasks"])
    rows = {}
    for tid in open_:
        rows[tid] = {mode: R.run_task(a.pool, tid, mode) for mode in ("minimal", "specific")}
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
