#!/usr/bin/env python3
"""Joint versus label-decomposed one-atom replacement (math lane, M15). Prereg: PREREG_JOINT.md.

`ranks` (descriptive): for each two-label task, rerun lib_replace_d's per-label search and record, per label, the
number of checks to its clean fix (r1 for the first label handled, r2 for the second on the edited engine), and M2 =
|library order| x |sites of label 2's rule|.
`run`: the JOINT search on the same candidates without per-label credit: for each (atom1, site1) of label 1's rule in
lib_replace order, for each (atom2, site2) of label 2's rule, apply both and accept only if ALL training probes pass.
Cap JCAP checks. Holdout only scores. No per-label signal is used.

  python3 -B joint_vs_decomposed.py ranks --pool DIR --tasks t1,t2 --out OUT
  python3 -B joint_vs_decomposed.py run --pool DIR --tasks t1,t2 --out OUT
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_lift as LL  # noqa: E402
import lib_replace as LR  # noqa: E402
import lib_replace_d as LD  # noqa: E402
import library as L  # noqa: E402
import two_edit as TE  # noqa: E402

TA = L.TA
JCAP = 120000


def setup(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, _ = LL.atoms_by_freq(eng, chain)
    E = LD.errors(t.src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    return d, t, order, helpers, E, labs


def label_sites(src, lab):
    rl = LD.rule_labels(src)
    return [(ri, ai) for ri, ai in LR.sites(src) if rl[ri] == lab]


def ranks(pool, tid, eng):
    d, t, order, helpers, E, labs = setup(pool, tid, eng)
    src, out = t.src, []
    for lab in labs:
        st = label_sites(src, lab)
        rest = {i for i, v in E.items() if v != lab}
        k = 0
        found = None
        for at in order:
            for ri, ai in st:
                new = LR.replaced(src, ri, ai, at, helpers[at])
                if new is None:
                    continue
                k += 1
                try:
                    e2 = LD.errors(new, t.probes)
                except Exception:
                    continue
                if set(e2) <= rest:
                    found = (new, e2)
                    break
            if found:
                break
        out.append({"label": lab, "rank": k if found else None, "M": len(order) * len(st)})
        if not found:
            break
        src, E = found
    return out


def joint(pool, tid, eng):
    d, t, order, helpers, E, labs = setup(pool, tid, eng)
    l1, l2 = labs[:2]
    s1, s2 = label_sites(t.src, l1), label_sites(t.src, l2)
    k = 0
    for a1 in order:
        for ri1, ai1 in s1:
            src1 = LR.replaced(t.src, ri1, ai1, a1, helpers[a1])
            if src1 is None:
                continue
            for a2 in order:
                for ri2, ai2 in s2:
                    src2 = LR.replaced(src1, ri2, ai2, a2, helpers[a2])
                    if src2 is None:
                        continue
                    k += 1
                    if k > JCAP:
                        return {"train": False, "all": False, "checks": k, "capped": True}
                    try:
                        if not LD.errors(src2, t.probes):
                            return {"train": True, "all": TE.holdout_ok(d, src2), "checks": k, "capped": False}
                    except Exception:
                        continue
    return {"train": False, "all": False, "checks": k, "capped": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--pool")
    ap.add_argument("--tasks")
    ap.add_argument("--out")
    a = ap.parse_args()
    eng = L.engines(a.pool)
    fn = ranks if a.cmd == "ranks" else joint
    rows = {}
    for tid in a.tasks.split(","):
        rows[tid] = fn(a.pool, tid, eng)
        print(tid, json.dumps(rows[tid]), flush=True)
    json.dump(rows, open(a.out, "w"), indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
