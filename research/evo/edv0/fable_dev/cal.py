#!/usr/bin/env python3
"""Family-level calibration of the cross-family reliability prior (a hierarchical correction).

The prior q(atom) is an average over OTHER families. Families differ: in some, every unit looks like every other unit and
almost every mined invariant is real; in others each unit is its own sub-type and invariants break all the time. The family's
own training units tell which case this is: hold each internal fold out, mine invariants from the rest, and compare the
violations the held-out units actually cause (O) with what the prior expected (E). rho = (O + s*e) / (E + s*e), with e the mean
expected violations per held-out unit, is the family's observed/expected ratio shrunk toward 1 by s pseudo-units; per atom kind
it is shrunk toward the family-wide ratio the same way. q is then multiplied by rho (form "rate") or its odds are (form "odds").

Uses the training positives of the family only; no label string, no protocol knowledge.
"""
import copy

from core import bits
from learn import internal_folds


class CalPrior:
    def __init__(self, base, rho_all, rho_kind, form="rate"):
        self.base, self.rho_all, self.rho_kind, self.form = base, rho_all, rho_kind, form

    def q(self, keys):
        q = self.base.q(keys)
        r = self.rho_kind.get(keys[2], self.rho_all)
        if self.form == "rate":
            return min(1.0, q * r)
        if q >= 1.0:
            return 1.0
        o = q / (1.0 - q) * r
        return o / (1.0 + o)


def family_effects(engine, task, prior, kfold=5, s=2.0, by_kind=True):
    """(rho_all, {kind: rho}) from the internal folds of the task's training positives."""
    O, E, nun = {}, {}, 0
    for f in internal_folds(task, kfold):
        trp, tpos = task.pos & ~f, task.pos & f
        if not trp or not tpos:
            continue
        held = {}
        for i in bits(tpos):
            held[task.unit[i]] = held.get(task.unit[i], 0) | (1 << i)
        held = list(held.values())
        nun += len(held)
        for a, keys, m, meta, slot in engine.mined(trp):
            kind = keys[2]
            bad = sum(1 for tm in held if tm & ~m)
            O[kind] = O.get(kind, 0.0) + bad
            E[kind] = E.get(kind, 0.0) + prior.q(keys) * len(held)
    if not nun:
        return 1.0, {}
    o_all, e_all = sum(O.values()), sum(E.values())
    pe = s * e_all / nun                       # s pseudo-units at ratio 1
    rho_all = (o_all + pe) / (e_all + pe) if e_all + pe > 0 else 1.0
    rho_kind = {}
    if by_kind:
        for k in E:
            pk = s * E[k] / nun
            rho_kind[k] = (O[k] + pk * rho_all) / (E[k] + pk) if E[k] + pk > 0 else rho_all
    return rho_all, rho_kind


def calibrated(engine, learner, kfold=5, s=2.0, by_kind=True, form="rate", cache=None, log=None):
    """Wrap a learner: it sees the task with the prior replaced by the family-calibrated prior."""
    def wrapped(task):
        key = (task.pos, task.seed, id(task.ctx), kfold, s, by_kind)
        eff = None if cache is None else cache.get(key)
        if eff is None:
            eff = family_effects(engine, task, task.ctx, kfold, s, by_kind)
            if cache is not None:
                cache[key] = eff
        if log is not None:
            log.append(eff)
        t2 = task._replace(ctx=CalPrior(task.ctx, eff[0], eff[1], form)) if hasattr(task, "_replace") else copy.copy(task)
        if not hasattr(task, "_replace"):
            t2.ctx = CalPrior(task.ctx, eff[0], eff[1], form)
        return learner(t2)
    return wrapped
