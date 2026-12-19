#!/usr/bin/env python3
"""Baselines and controls: memorise-exact, and the strict conjunction of mined invariants at a novelty tolerance."""
from core import EXTRA, bits
from mine import mine

EXTRA["x"] = lambda a, m, tr: m == a[1]    # exact payload (memorise-exact control only; lives in memory, never written)


def memorise_exact(task):
    return [(("x", task.U.msgs[i]),) for i in bits(task.pos)]


def make_lgg(theta=0.0, kinds=("b", "e", "lmin", "lf", "tr"), ks=64, ke=8, le=False, min_units=1):
    """Conjunction of every mined invariant whose share of single-unit values n1/u is <= theta."""
    def learner(task):
        conj = []
        for a, meta in mine(task, ks, ke):
            kd = meta["kind"]
            if kd not in kinds:
                continue
            if kd in ("b", "e", "lset"):
                if meta["u"] < min_units or meta["n1"] > theta * meta["u"]:
                    continue
            if kd == "lf" and meta["rel"] == "le" and not le:
                continue
            conj.append(a)
        return [tuple(conj)]
    return learner
