#!/usr/bin/env python3
"""Development tools for atom miners. Every number printed here is an INNER number: family G is evaluated by grouped 5-fold
CV inside the universe from which another target family (and its shared units) has been removed (Bench.dev_removed).
Output uses opaque family tokens only.

  python3 devtools.py --traffic <path> table  <module>:<miner>     reliability / usefulness of each mined atom kind
  python3 devtools.py --traffic <path> margin <module>:<miner>     what the miner's atoms add to the reference conjunction

A MINER is a function task -> [(atom, meta)], see mine.py. meta must hold at least: kind (str), u (number of training units
that support the atom), nu (training units in total); set-valued atoms also give nv (distinct values) and n1 (values seen in
exactly one unit). An optional meta["sub"] (short str) splits the table further.
"""
import argparse
import collections
import importlib
import sys
import time

from base import make_lgg
from core import bits
from fdata import FOLDS, tok
from harness import Bench, summarize
from mine import mine


def ubucket(u):
    return "u1" if u <= 1 else "u2" if u == 2 else "u3-4" if u <= 4 else "u5-8" if u <= 8 else "u9+"


def table(B, miner, out=sys.stdout):
    """Per (kind, sub, unit bucket): n atoms, share violated by a held-out positive unit, mean share of held-out positive
    units violating, share rejecting >= 1 held-out '!' row of the family's own units ("useful")."""
    agg = collections.defaultdict(lambda: [0, 0, 0.0, 0])
    sec = 0.0
    calls = 0
    for l in B.targets:
        rm = B.dev_removed(l)
        posm, rel = B.label_mask[l], B.related(l)
        for k in range(FOLDS):
            task, test = B.task(l, k, rm)
            tpos = test & posm
            if not task.pos or not tpos:
                continue
            own_bang = test & B.bang & rel
            tunits = {B.unit[i] for i in bits(tpos)}
            t0 = time.time()
            atoms = miner(task)
            sec += time.time() - t0
            calls += 1
            for a, meta in atoms:
                m = B.U.mask(a)
                bad = {B.unit[i] for i in bits(tpos & ~m)}
                g = agg[(meta["kind"], str(meta.get("sub", "")), ubucket(meta.get("u", 0)))]
                g[0] += 1
                g[1] += bool(bad)
                g[2] += len(bad) / len(tunits)
                g[3] += bool(own_bang & ~m)
    print("%-8s %-12s %-5s %6s %8s %7s %9s" % ("kind", "sub", "units", "n", "P(viol)", "fracU", "P(useful)"), file=out)
    for key in sorted(agg):
        g = agg[key]
        print("%-8s %-12s %-5s %6d %8.3f %7.3f %9.3f" % (key + (g[0], g[1] / g[0], g[2] / g[0], g[3] / g[0])), file=out)
    print("miner calls %d, mean %.1f ms" % (calls, 1000 * sec / max(1, calls)), file=out)


def margin(B, miner, min_units=3, out=sys.stdout):
    """Reference conjunction (start/end bytes whose values were all seen in >= 2 units, min length, length fields,
    transport) with and without the miner's atoms that are supported by >= min_units units and have no single-unit value."""
    ref = make_lgg(0.0, le=True)

    def both(task):
        conj = list(ref(task)[0])
        for a, meta in miner(task):
            if meta.get("u", 0) >= min_units and meta.get("n1", 0) == 0:
                conj.append(a)
        return [tuple(conj)]
    r0, r1 = {}, {}
    for l in B.targets:
        rm = B.dev_removed(l)
        r0[l] = B.cv(l, ref, removed=rm)
        r1[l] = B.cv(l, both, removed=rm)
    print("  token     n   TP ref->new   '!'FP ref->new   otherFP ref->new", file=out)
    for l in sorted(r0, key=tok):
        a, b = r0[l], r1[l]
        flag = "" if (a["tp"], a["fpb"], a["fpo"]) == (b["tp"], b["fpb"], b["fpo"]) else "  <-"
        print("  %s %3d   %3d -> %3d     %3d -> %3d       %3d -> %3d%s" % (tok(l), a["n"], a["tp"], b["tp"], a["fpb"], b["fpb"],
                                                                         a["fpo"], b["fpo"], flag), file=out)
    for name, r in (("reference", r0), ("reference + miner", r1)):
        s = summarize(r, "", open("/dev/null", "w"))
        print("  %-18s TP %d/%d  '!'FP %d  otherFP %d" % (name, s["tp"], s["n"], s["fpb"], s["fpo"]), file=out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("cmd", choices=("table", "margin"))
    ap.add_argument("miner", nargs="?", default="mine:mine")
    ap.add_argument("--min-units", type=int, default=3)
    a = ap.parse_args()
    mod, fn = a.miner.split(":")
    miner = getattr(importlib.import_module(mod), fn)
    bench = Bench(a.traffic)
    if a.cmd == "table":
        table(bench, miner)
    else:
        margin(bench, miner, a.min_units)
