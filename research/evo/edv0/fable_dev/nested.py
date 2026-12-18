#!/usr/bin/env python3
"""Nested leave-one-family-out protocol.

For an outer family F_o:
  INNER  every other target G is scored by grouped 5-fold CV inside the universe without F_o's rows and without any row that
         shares a unit with F_o; the reliability prior used for G is fitted without F_o and without G (and without rows that
         share a unit with either). Every configuration of GRID is scored this way and ONE is picked by `pick`.
  OUTER  F_o is scored once by grouped 5-fold CV in the full universe with the picked configuration and a prior fitted
         without F_o (and without rows sharing a unit with F_o).
Nothing of F_o is used to fit a prior or to pick a configuration.
"""
import hashlib

from core import bits
from fdata import tok
from learn import Config, h32, make_learner

SIZES = (1, 2, 3, 5)
PERMUTE_SEED = 20261218


def pooled(per):
    s = {"tp": 0, "n": 0, "fpb": 0, "nb": 0, "fpo": 0, "no": 0, "units": 0, "fam": 0}
    for r in per.values():
        for k in ("tp", "n", "fpb", "nb", "fpo", "no", "units"):
            s[k] += r[k]
        s["fam"] += bool(r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0)
    return s


def pick(scores, max_bang=4, max_other=1):
    """scores: list of pooled inner results, one per configuration (GRID order). Returns the index of the configuration with
    the most inner TP among those with inner '!' FP <= max_bang and other-family FP <= max_other; when none qualifies, the
    one with the fewest inner false positives (ties: more TP). Remaining ties: the earlier configuration."""
    ok = [i for i, s in enumerate(scores) if s["fpb"] <= max_bang and s["fpo"] <= max_other]
    if ok:
        return max(ok, key=lambda i: (scores[i]["tp"], -scores[i]["fpb"] - scores[i]["fpo"], -i))
    return min(range(len(scores)), key=lambda i: (scores[i]["fpb"] + scores[i]["fpo"], -scores[i]["tp"], i))


def inner_scores(B, E, fo, grid, cache=None):
    """Pooled inner result of every configuration for outer family `fo`."""
    removed = B.related(fo)
    out = []
    ctxs = {}
    for g in B.targets:
        if g != fo:
            ctxs[g] = E.prior(exclude=(fo, g), removed=removed | B.related(g))
    stats = {} if cache is None else cache
    for cfg in grid:
        learner = make_learner(E, cfg, stats=stats)
        per = {g: B.cv(g, learner, removed=removed, ctx=ctxs[g]) for g in ctxs}
        out.append(pooled(per))
    return out


def outer_eval(B, E, fo, cfg, detail=False):
    prior = E.prior(exclude=(fo,), removed=B.related(fo))
    return B.cv(fo, make_learner(E, cfg), removed=0, ctx=prior, detail=detail)


def keep_first(g):
    """Data-efficiency curve: keep g training groups of the family (hash order, deterministic)."""
    def keep(B, task, k):
        units = sorted({task.unit[i] for i in bits(task.pos)}, key=lambda u: h32("curve", task.seed, u))
        m = 0
        for u in units[:g]:
            m |= B.unit_mask[u] & task.pos
        return m
    return keep


def curve(B, E, fo, cfg, sizes=SIZES):
    prior = E.prior(exclude=(fo,), removed=B.related(fo))
    learner = make_learner(E, cfg)
    return {g: B.cv(fo, learner, removed=0, ctx=prior, keep=keep_first(g)) for g in sizes}


def slim(r):
    return {k: r[k] for k in ("tp", "n", "fpb", "nb", "fpo", "no", "fpb_own", "units", "abst", "folds")}


def cfg_id(cfg):
    return hashlib.sha256(repr(cfg.key()).encode()).hexdigest()[:8]
