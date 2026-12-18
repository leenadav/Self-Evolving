#!/usr/bin/env python3
"""Development runner. Every number is an INNER number: family G is evaluated by grouped 5-fold CV in the universe from which
another target family F_o (the next target in token order) and its shared units are removed, with a reliability prior fitted
without F_o and without G (and without any row sharing a unit with either)."""
import sys
import time

from fdata import tok
from harness import Bench, summarize
from learn import Config, Engine, build, make_learner


def dev_context(B, E, label):
    t = B.targets
    other = t[(t.index(label) + 1) % len(t)]
    removed = B.related(other)
    prior = E.prior(exclude=(other, label), removed=removed | B.related(label))
    return removed, prior


def dev_eval(B, E, learner, labels=None, detail=False):
    per = {}
    for l in (labels or B.targets):
        removed, prior = dev_context(B, E, l)
        per[l] = B.cv(l, learner, removed=removed, ctx=prior, detail=detail)
    return per


def fixed_tau(E, tau, negdrive=False):
    def learner(task):
        conj, cm = build(E.mined(task.pos), task.ctx, tau, task.neg, E.U, negdrive, 1.0)
        return [tuple(conj)]
    return learner


if __name__ == "__main__":
    B = Bench(sys.argv[1])
    E = Engine(B)
    t0 = time.time()
    null = open("/dev/null", "w")
    for nd in (False, True):
        for tau in (0.0, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0):
            s = summarize(dev_eval(B, E, fixed_tau(E, tau, nd)), "", null)
            print("fixed tau %.3f negdrive %d  TP %3d/%d  !FP %3d  oFP %3d  fam %d" % (tau, nd, s["tp"], s["n"], s["fpb"], s["fpo"], s["fam"]))
    print("sec %.1f" % (time.time() - t0))
    for lam in (2.0, 8.0):
        for mr in (0.0, 0.5):
            cfg = Config(lam=lam, min_rec=mr)
            per = dev_eval(B, E, make_learner(E, cfg))
            s = summarize(per, "", null)
            print("internal-CV lam %.0f min_rec %.1f  TP %3d/%d  !FP %3d  oFP %3d  fam %d" % (lam, mr, s["tp"], s["n"], s["fpb"], s["fpo"], s["fam"]))
    summarize(dev_eval(B, E, make_learner(E, Config(lam=8.0, min_rec=0.5))), "internal-CV lam 8 min_rec .5")
    print("sec %.1f" % (time.time() - t0))
