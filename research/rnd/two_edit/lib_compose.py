"""Library partial, then a grammar rev-1 edit (M12; composition across operators).

For each open demo task that the cross-chain library (library.py) does not cover:
  step 1: evaluate every library candidate (the same candidates and the frequency order as library.py) and keep the
          CLEAN PARTIALS: fewer training disagreements than the engine, and no training probe that the engine already
          gets right is broken (the #257 rule).
  step 2: for the best B clean partials (fewest disagreements left, ties by frequency order), rebuild the rev-1
          single-edit space on the edited engine (two_edit.scan) and stop at the first full training fix.
Holdout probes only score. Reads engine.py, probes and chain from task.json; never oracle.py, claims.json, INDEX.json
or a sealed pool.
"""
import argparse
import json
import os
import sys
import tempfile

import library as L
import two_edit as TE

TA = L.TA
BEAM = 3


def run_task(pool, tid, eng, fa, fr, tmp):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    donors = [s for x, ch, s in eng if ch != chain]
    fn0 = TA._classify(t.src)
    right0 = [fn0(m) == lab for m, lab in t.probes]
    base = sum(not x for x in right0)
    cand, seen = [], set()
    for kind, desc, esrc, added in L.candidates(t.src, donors):
        if esrc in seen:
            continue
        seen.add(esrc)
        if kind == "atom":
            key = len(fa.get(desc.split(" += ", 1)[1], set()) - {chain})
        else:
            rt = L.rule_text_of(esrc, t.src)
            key = len(fr.get(rt, set()) - {chain}) if rt else 0
        cand.append((key, desc, esrc))
    order = sorted(range(len(cand)), key=lambda i: (-cand[i][0], i))
    partials = []
    for pos, i in enumerate(order):
        try:
            fn = TA._classify(cand[i][2])
            wrong = [fn(m) != lab for m, lab in t.probes]
        except Exception:
            continue
        left = sum(wrong)
        if 0 < left < base and not any(w and r for w, r in zip(wrong, right0)):
            partials.append((left, pos, i))
    partials.sort()
    r = {"base": base, "n_cand": len(cand), "n_clean_partial": len(partials), "step2_checks": 0}
    for bi, (left, pos, i) in enumerate(partials[:BEAM]):
        e = TE.edited_dir(d, cand[i][2], tmp)
        try:
            full, _, c2, _ = TE.scan(e)
        except Exception:
            full, c2 = [], 0
        r["step2_checks"] += c2
        if full:
            r.update(train=True, all=TE.holdout_ok(d, full[0][1]), beam_rank=bi + 1,
                     fix=[cand[i][1], full[0][0]])
            return r
    r.update(train=False, all=False)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--library")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        L.self_test()
        print("lib_compose self-test: ok")
        return 0
    lib = json.load(open(a.library))["tasks"]
    eng = L.engines(a.pool)
    fa, fr = {}, {}
    for _, ch, s in eng:
        at, ru = L.texts(s)
        for x in at:
            fa.setdefault(x, set()).add(ch)
        for x in ru:
            fr.setdefault(x, set()).add(ch)
    done = {}
    if os.path.exists(a.out + ".log"):
        for line in open(a.out + ".log"):
            p = line.split(" ", 1)
            if len(p) == 2 and p[0].startswith("t"):
                done[p[0]] = json.loads(p[1])
    log = open(a.out + ".log", "a")
    with tempfile.TemporaryDirectory() as tmp:
        for tid in sorted(lib):
            if lib[tid]["freq"]["all"] or tid in done:
                continue
            r = run_task(a.pool, tid, eng, fa, fr, tmp)
            done[tid] = r
            print(tid, json.dumps(r), file=log, flush=True)
    tr = [r for r in done.values() if r["train"]]
    s = {"tasks": len(done), "train": len(tr), "all": sum(r["all"] for r in tr),
         "with_clean_partial": sum(r["n_clean_partial"] > 0 for r in done.values()),
         "holdout_pass_rate": (sum(r["all"] for r in tr) / len(tr)) if tr else None,
         "step2_checks": sum(r["step2_checks"] for r in done.values())}
    json.dump({"summary": s, "tasks": done}, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(s), file=log, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
