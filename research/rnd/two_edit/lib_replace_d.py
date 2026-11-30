#!/usr/bin/env python3
"""Label-decomposed replacement (math lane, M12). Prereg: PREREG_LIB_REPLACE_D.md.

open_block.py (training probes only) showed that in 5 of the tasks still open, the false negatives of TWO labels are
blocked by the same kind of atom (a length relation) in each label's own rule. One-atom replacement (lib_replace.py)
cannot fix two rules at once, and a joint two-site search costs the product of the two searches. If the training
errors factor by label, the search factors too and costs the SUM.

Per task: let E be the set of training probes the engine gets wrong, and group E by the label whose rule is to blame
(the probe's true label for a false negative, the returned label for a false positive or a confusion). Labels are
handled in order of most errors first (ties by name). For label L, the candidates are lib_replace.py's (library
atoms in frequency order x the sites of L's rule only, verbatim, helpers copied), and the first candidate is taken
whose training error set is a subset of E minus L's errors (a clean, complete fix of L). The edit is kept and the next
label is handled on the edited engine. A label with no such candidate within CAP checks stops the task (open). The
task is covered when all labels are fixed (then training passes by construction) and the holdout agrees. The holdout
only scores. Reads engine.py, probes and chain.

  python3 -B lib_replace_d.py run --pool DIR --open-from results/lib_replace_t_shardK_in.json --out OUT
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


def errors(src, probes):
    fn = TA._classify(src)
    out = {}
    for i, (m, lab) in enumerate(probes):
        g = fn(m)
        if g != lab:
            out[i] = lab if g == "unknown" else g
    return out


def rule_labels(src):
    _, _, tb = CD.module_parts(src)
    return [next(n.value.value for n in ast.walk(b) if isinstance(n, ast.Return)) for b in tb]


def run_task(pool, tid, eng):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    order, helpers, cnt = LL.atoms_by_freq(eng, chain)
    src = t.src
    E = errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    fixes, checks = [], 0
    for lab in labs:
        rl = rule_labels(src)
        st = [(ri, ai) for ri, ai in LR.sites(src) if rl[ri] == lab]
        rest = {i for i, v in E.items() if v != lab}
        done = False
        for at in order:
            for ri, ai in st:
                new = LR.replaced(src, ri, ai, at, helpers[at])
                if new is None:
                    continue
                checks += 1
                if checks > CAP * len(labs):
                    return {"train": False, "all": False, "checks": checks, "capped": True, "fixes": fixes}
                try:
                    e2 = errors(new, t.probes)
                except Exception:
                    continue
                if set(e2) <= rest:
                    src, E, done = new, e2, True
                    fixes.append("%s: r%d.a%d := %s" % (lab, ri, ai, at))
                    break
            if done:
                break
        if not done:
            return {"train": False, "all": False, "checks": checks, "capped": False, "fixes": fixes,
                    "stuck": lab}
    ok = not errors(src, t.probes)
    return {"train": ok, "all": ok and TE.holdout_ok(d, src), "checks": checks, "capped": False, "fixes": fixes}


def self_test():
    src = ("LABELS = ('a', 'b', 'unknown')\n\ndef classify(m):\n    try:\n        if m[0] == 1 and m[1] == 2:\n"
           "            return 'a'\n    except IndexError:\n        pass\n    try:\n        if m[0] == 2:\n"
           "            return 'b'\n    except IndexError:\n        pass\n    return 'unknown'\n")
    assert rule_labels(src) == ["a", "b"]
    pr = [(bytes([1, 3]), "a"), (bytes([2, 0]), "b"), (bytes([3, 0]), "unknown")]
    assert errors(src, pr) == {0: "a"}
    print("lib_replace_d self-test: ok")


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
    srcs = json.load(open(a.open_from))["tasks"]
    rows = {}
    for tid in sorted(srcs):
        if srcs[tid].get("all"):
            continue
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
