#!/usr/bin/env python3
"""Fable's learner (fable_dev, unchanged) for ONE target family, as a long-lived process with a per-item evaluator of the atoms it learned (new code, outside fable_dev).
    python3 server.py FABLE_DEV TRAIN_JSONL TARGET_SHA8 ALL_TARGET_SHA8...        (ALL = every family under test, the target included: they are the INNER families of the cross-validation, as in nested.run and bound.py; stdin: item lines after the result line; stdout: the result line, then one 1/0 per item line)
TRAIN_JSONL: the TRAIN-HALF rows {hex, transport, label = family token, source} of every family; no test item is in it, and none is read before the result line.
FIT (as the bound run, bound.py 99d7e28b, and fable_dev's nested.run at BASE_POINT, conservative menu, gate 0): the inner-family cross-validation of every configuration of the grid
(nested._inner_fo), the pick of the base point (nested.pick), then the FINAL fit of every configuration on all of the family's training rows; the picked configuration's rule is the
learner's rule (a conjunction of atoms) and every distinct text built along the way counts toward N_max (`emitted`).
EVAL: a message passes the rule iff every atom holds on it (fable_dev core.holds, the same function that builds the universe's masks). SELF-TEST printed in the result line: the
mask of the rule over the training universe (fable_dev's own scoring) equals the per-row AND of holds, on every training row (mismatches must be 0).
Stdout line 1 (json): {text, n_atoms, emitted: [texts], picked: [cfg], rows, selftest_mismatches, abstain}. Then each stdin line {hex, transport} -> '1' (all atoms hold) or '0'."""
import json
import sys


def canon(x):
    """repr of an atom or a tuple of atoms with every frozenset/set written in sorted order. repr() of a set of strings follows the string hashes, which change with PYTHONHASHSEED:
    the same rule then had a different text in every process (found on the smallest family, 30 Dec). Everything else is repr() as before."""
    if isinstance(x, (frozenset, set)):
        return "frozenset({" + ", ".join(sorted(canon(e) for e in x)) + "})" if x else "frozenset()"
    if isinstance(x, tuple):
        return "(" + ", ".join(canon(e) for e in x) + ("," if len(x) == 1 else "") + ")"
    if isinstance(x, list):
        return "[" + ", ".join(canon(e) for e in x) + "]"
    if isinstance(x, dict):
        return "{" + ", ".join(sorted(canon(k) + ": " + canon(v) for k, v in x.items())) + "}"
    return repr(x)


def main(argv):
    fable_dev, traffic, target, alltargets = argv[0], argv[1], argv[2], list(argv[3:])
    if target not in alltargets:
        raise SystemExit("the target must be one of the targets")
    sys.path.insert(0, fable_dev)
    import core as FC
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = alltargets
    harness.TARGET_TOKENS = alltargets
    B = harness.Bench(traffic, check_sha=False)
    nested._W["B"] = B
    nested._W["E"] = {}
    seen = set(); orig = nested.build

    def rec(*a, **k):
        r = orig(*a, **k); seen.add(canon(tuple(r[0]))); return r
    nested.build = rec
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == "conservative")
    cfgs = [(e, c, t, 0) for e in tuple(engines) + tuple(late) for c in nested.COVERS for t in nested.TAUS]
    fo = next(l for l in B.targets if fdata.tok(l) == target)
    table = nested._inner_fo((B.targets.index(fo), tuple(cfgs)))[1]
    mb, mo = {n: (b, o) for n, b, o in nested.BUDGETS}[nested.BASE_POINT]
    pick, _ = nested.pick(table, cfgs, mb, mo)
    chosen = None
    for cfg in cfgs:
        e, c, t, u = cfg
        E = nested.engine(e)
        prior = E.prior(exclude=(fo,), removed=B.related(fo))
        live = B.U.all; pos = B.label_mask[fo] & live
        task, _ = B.task(fo, 0, 0, prior)
        task = harness.Task(B.U, pos, live & ~pos, live, B.bang & live, harness.Guard(B.cls, live), harness.Guard(B.unit, live),
                            harness.GuardMasks(B.unit_mask, live), task.seed, prior)
        if pos:
            r = nested.make_learner(E, t, c, u)(task)
            if cfg == pick:
                chosen = r
    conj = chosen[0] if chosen else None
    mism = 0
    if conj:
        m = B.U.all
        for a in conj:
            m &= B.U.mask(a)
        for i in range(B.U.n):
            got = all(FC.holds(a, B.U.msgs[i], B.U.trs[i]) for a in conj)
            mism += got != bool(m >> i & 1)
    out = dict(text=canon(tuple(conj)) if conj else None, n_atoms=len(conj) if conj else 0, emitted=sorted(seen), picked=list(pick), rows=B.U.n,
               selftest_mismatches=mism, abstain=conj is None)
    sys.stdout.write(json.dumps(out) + "\n"); sys.stdout.flush()
    for line in sys.stdin:
        r = json.loads(line)
        sys.stdout.write("1\n" if conj and all(FC.holds(a, bytes.fromhex(r["hex"]), r["transport"]) for a in conj) else "0\n"); sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
