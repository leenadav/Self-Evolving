"""Two library edits in sequence (M12): a clean library partial, then a full library fix of the edited engine.

Targets: the open demo tasks left open by the library (library.py) and by library-then-rev-1 (lib_compose.py).
Step 1 is the clean library partials of lib_compose (same rule, same frequency order). Step 2 runs, for each of the
best BEAM partials, the library candidates against the EDITED engine (same donors, other chains only, same frequency
order) and stops at the first full training fix. Holdout probes only score. Reads only what library.py reads.
"""
import argparse
import json
import os
import sys

import library as L
import two_edit as TE

TA = L.TA
BEAM = 3


def ordered(src, donors, chain, fa, fr):
    cand, seen = [], set()
    for kind, desc, esrc, added in L.candidates(src, donors):
        if esrc in seen:
            continue
        seen.add(esrc)
        if kind == "atom":
            key = len(fa.get(desc.split(" += ", 1)[1], set()) - {chain})
        else:
            rt = L.rule_text_of(esrc, src)
            key = len(fr.get(rt, set()) - {chain}) if rt else 0
        cand.append((key, desc, esrc))
    return [cand[i] for i in sorted(range(len(cand)), key=lambda i: (-cand[i][0], i))]


def run_task(pool, tid, eng, fa, fr):
    d = os.path.join(pool, tid)
    t = TA.task(d)
    chain = next(ch for x, ch, _ in eng if x == tid)
    donors = [s for x, ch, s in eng if ch != chain]
    fn0 = TA._classify(t.src)
    right0 = [fn0(m) == lab for m, lab in t.probes]
    base = sum(not x for x in right0)
    first = ordered(t.src, donors, chain, fa, fr)
    partials = []
    for pos, (_, desc, esrc) in enumerate(first):
        try:
            fn = TA._classify(esrc)
            wrong = [fn(m) != lab for m, lab in t.probes]
        except Exception:
            continue
        left = sum(wrong)
        if 0 < left < base and not any(w and r for w, r in zip(wrong, right0)):
            partials.append((left, pos, desc, esrc))
    partials.sort()
    r = {"base": base, "n_clean_partial": len(partials), "step2_checks": 0, "train": False, "all": False}
    for bi, (left, pos, desc, esrc) in enumerate(partials[:BEAM]):
        for _, desc2, src2 in ordered(esrc, donors, chain, fa, fr):
            r["step2_checks"] += 1
            try:
                fn = TA._classify(src2)
                ok = all(fn(m) == lab for m, lab in t.probes)
            except Exception:
                ok = False
            if ok:
                r.update(train=True, all=TE.holdout_ok(d, src2), beam_rank=bi + 1, fix=[desc, desc2])
                return r
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--pool")
    ap.add_argument("--library")
    ap.add_argument("--compose")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        L.self_test()
        print("lib_lib self-test: ok")
        return 0
    lib = json.load(open(a.library))["tasks"]
    comp = json.load(open(a.compose))["tasks"]
    eng = L.engines(a.pool)
    fa, fr = {}, {}
    for _, ch, s in eng:
        at, ru = L.texts(s)
        for x in at:
            fa.setdefault(x, set()).add(ch)
        for x in ru:
            fr.setdefault(x, set()).add(ch)
    logf = a.out + ".log"
    done = {}
    if os.path.exists(logf):
        for line in open(logf):
            p = line.split(" ", 1)
            if len(p) == 2 and p[0].startswith("t"):
                done[p[0]] = json.loads(p[1])
    log = open(logf, "a")
    for tid in sorted(comp):
        if lib[tid]["freq"]["all"] or comp[tid]["all"] or tid in done:
            continue
        done[tid] = run_task(a.pool, tid, eng, fa, fr)
        print(tid, json.dumps(done[tid]), file=log, flush=True)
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
