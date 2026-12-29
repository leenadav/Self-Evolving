#!/usr/bin/env python3
"""Counts-only bound of Fable's learner (fable_dev, unchanged) on the protocol checker path: how many distinct rule texts it emits while it fits one family
on the TRAIN-HALF labelled rows (KH row labels SUPPLIED, 0 questions), counting every text it builds, selection included (the rule counts pruned and
internally rejected candidates toward N_max). Runs in its own process with fable_dev first on the path (its module `core` is not the unified `core`).
    python3 bound.py FABLE_DEV TRAFFIC_JSONL OUT_JSON TARGET_LABEL_SHA8...
TRAFFIC_JSONL: rows {hex, transport, label, source}; here label = the family token, so the learner's own sha8 of it is the target token it is given.
For every target family fo (as in nested.run, conservative menu, BASE grid): stage 1 = the inner-family cross-validation of every configuration of the grid
(nested._inner_fo, fo's rows removed from the inner universe), then the FINAL fit of every configuration on all of fo's training rows (an upper bound: the
real pick fits one). The 'build' of the learner is wrapped here to record the text of each rule built; fable_dev's files are not touched. Writes numbers only."""
import json
import sys


def main(argv):
    fable_dev, traffic, out = argv[0], argv[1], argv[2]
    targets = list(argv[3:])
    sys.path.insert(0, fable_dev)
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = targets
    harness.TARGET_TOKENS = targets
    B = harness.Bench(traffic, check_sha=False)
    nested._W["B"] = B
    seen = set(); calls = [0]
    orig = nested.build

    def rec(*a, **k):
        r = orig(*a, **k); calls[0] += 1; seen.add(repr(tuple(r[0]))); return r
    nested.build = rec
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == "conservative")
    cfgs = [(e, c, t, 0) for e in tuple(engines) + tuple(late) for c in nested.COVERS for t in nested.TAUS]
    res = {}
    for idx, fo in enumerate(B.targets):
        seen.clear(); calls[0] = 0
        nested._inner_fo((idx, cfgs))
        stage1, c1 = len(seen), calls[0]
        for e, c, t, u in cfgs:
            E = nested.engine(e)
            prior = E.prior(exclude=(fo,), removed=B.related(fo))
            live = B.U.all
            pos = B.label_mask[fo] & live
            task, _ = B.task(fo, 0, 0, prior)       # fold 0 of the five; replaced by the whole-family task below
            task = harness.Task(B.U, pos, live & ~pos, live, B.bang & live, harness.Guard(B.cls, live), harness.Guard(B.unit, live),
                                harness.GuardMasks(B.unit_mask, live), task.seed, prior)
            if pos:
                nested.make_learner(E, t, c, u)(task)
        res[fdata.tok(fo)] = dict(configurations=len(cfgs), stage1_distinct_texts=stage1, stage1_builds=c1,
                                  distinct_texts_with_final=len(seen), builds=calls[0], units=len({B.unit[i] for i in harness.bits(B.label_mask[fo])}))
    with open(out, "w") as f:
        json.dump(res, f, sort_keys=True)


if __name__ == "__main__":
    main(sys.argv[1:])
