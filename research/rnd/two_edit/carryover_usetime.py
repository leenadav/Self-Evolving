#!/usr/bin/env python3
"""H-M-22 demo test: carry-over with a USE-TIME near-miss guard (math lane). Prereg: PREREG_CARRYOVER_HM22.md.

Identical to carryover.py (imported unchanged; same blocks, arms, promotion and placebo), except the USE step: a
carried atom placed at site (r, a) of label L's rule on target task t is admitted only if the target's near-miss set
C_t (t's training probes not labelled L that pass every other atom of rule r, host_refit_guard2.contrast) has
|C_t| >= 4 and the atom holds on at most 1/16 of C_t. A rejected candidate is skipped and the search continues.
Training probes only; the holdout only scores.

  python3 -B carryover_usetime.py --pool DIR --out OUT
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carryover as CO  # noqa: E402
import host_refit_guard2 as G2  # noqa: E402

CMIN, RATE = G2.CMIN, G2.RATE
GLOG = []


def admit(new_src, probes, lab, ri, ai, atom):
    n, hit = G2.contrast(new_src, probes, lab, ri, ai, atom)
    ok = n >= CMIN and hit / n <= RATE
    GLOG.append({"label": lab, "site": [ri, ai], "atom": atom, "C": n, "hit": hit, "admit": ok})
    return ok


def use_step(d, extras):
    t = CO.TA.task(d)
    src = t.src
    E = CO.LD.errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    fixes, cand, rej = [], 0, 0
    for lab in labs:
        rl = CO.LD.rule_labels(src)
        st = [(ri, ai) for ri, ai in CO.LR.sites(src) if rl[ri] == lab]
        rest = {i for i, v in E.items() if v != lab}
        done = False
        for at, dh in extras:
            for ri, ai in st:
                new = CO.LR.replaced(src, ri, ai, at, dh)
                if new is None:
                    continue
                cand += 1
                try:
                    e2 = CO.LD.errors(new, t.probes)
                except Exception:
                    continue
                if set(e2) <= rest:
                    if not admit(new, t.probes, lab, ri, ai, at):
                        rej += 1
                        continue
                    src, E, done = new, e2, True
                    fixes.append("%s: r%d.a%d := %s" % (lab, ri, ai, at))
                    break
            if done:
                break
        if not done:
            return {"cover": False, "wrong": False, "candidates": cand, "fixes": fixes, "guard_rejects": rej}
    ok = not E
    hold = ok and CO.TE.holdout_ok(d, src)
    return {"cover": bool(hold), "wrong": ok and not hold, "candidates": cand, "fixes": fixes, "guard_rejects": rej}


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        assert CMIN == 4 and abs(RATE - 1 / 16) < 1e-12
        print("carryover_usetime self-test: ok")
        sys.exit(0)
    CO.use_step = use_step
    rc = CO.main()
    out = sys.argv[sys.argv.index("--out") + 1]
    import json
    d = json.load(open(out))
    d["guard_log"] = GLOG
    json.dump(d, open(out, "w"), indent=1)
    sys.exit(rc)
