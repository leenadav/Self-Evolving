#!/usr/bin/env python3
"""Recurrence-gated negative cover: a description-length view of "which surviving training negatives deserve a clause".

The plain cover (learn.build, negdrive 2) adds the most reliable mined invariant that rejects a surviving training negative,
again and again, until no training negative survives - whatever the risk of the invariant it has to take. Measured on
development universes, the invariants it takes at high risk for ONE isolated negative group are what lose most held-out
positives, while the risky invariants that do unique work on held-out negatives are those that remove SEVERAL negative
groups at once (a recurring kind of near-miss).

Here a rule is charged for both of its parts, in the same currency (expected lost positives):
  - an invariant added by the cover costs its prior violation rate q (learn.py: estimated chance that a held-out unit of
    the family violates it);
  - a training negative GROUP (unit: near-duplicate payloads are one piece of evidence) left unexplained costs gamma.
An invariant is admitted when the surviving negative groups it removes pay for it:

      groups(surviving negatives rejected by the invariant)  >=  1 + floor(q / gamma)

so below risk gamma one group suffices (the plain cover), between gamma and 2*gamma two groups are needed, and so on.
Invariants are visited once, most reliable first; negatives that no admitted invariant rejects stay accepted by the rule
(they are exceptions the rule does not try to explain). gamma = None gives exactly learn.build(..., negdrive=2).

Optionally (cover codes 2xx) the charge applies to malformed / near-miss negatives only ('!' rows, task.bang): a surviving
negative that is a valid message of another label is always covered, as by the plain cover, because it is not a variant
of an unseen message of the family but evidence of a different message class.

Nothing here knows a protocol: gamma is one generic exchange rate, enumerated over GAMMAS and picked by the nested
protocol on the other families; q comes from the cross-family prior; groups are the harness' opaque unit ids.
"""
from core import bits

# cover code -> (gamma, exempt): codes 0 / 1 / 2 are the covers of nested.py; exempt = 1: negatives that are not '!' rows
# are always covered
GAMMAS = {130: (0.3, 0), 120: (0.2, 0), 115: (0.15, 0), 110: (0.1, 0),
          230: (0.3, 1), 220: (0.2, 1), 215: (0.15, 1), 210: (0.1, 1)}


def need(q, gamma):
    """Surviving negative groups an invariant of risk q has to remove before the cover may take it."""
    return 1 if gamma is None else 1 + int(q / gamma)


def gated_build(atoms, prior, tau, neg, U, unit, gamma, qmax=1.0, hard=0):
    """atoms: Engine.mined(pos) = [(atom, keys, mask, meta, slot)]; unit[i]: group id of row i; hard: mask of negatives
    that are covered whatever the risk (an invariant rejecting a surviving one of them is admitted without the gate).
    Returns (conjunction atoms, mask of the rows the conjunction accepts)."""
    scored = sorted(((prior.q(x[1]), j) for j, x in enumerate(atoms)))
    conj = []
    cm = U.all
    for q, j in scored:
        if q <= tau:
            conj.append(atoms[j][0])
            cm &= atoms[j][2]
    surv = cm & neg
    for q, j in scored:
        if not surv:
            break
        if q <= tau or q > qmax:
            continue
        m = atoms[j][2]
        rej = surv & ~m
        if not rej:
            continue
        n = need(q, gamma)
        if n > 1 and not (rej & hard):
            if rej.bit_count() < n:
                continue
            groups = set()
            for i in bits(rej):
                groups.add(unit[i])
                if len(groups) >= n:
                    break
            if len(groups) < n:
                continue
        conj.append(atoms[j][0])
        cm &= m
        surv = cm & neg
    return conj, cm


def make_gated_learner(E, tau, gamma, qmax=1.0, exempt=0):
    """learner(task) -> [tuple_of_atoms]: invariants with q <= tau AND the recurrence-gated cover of the training negatives.
    exempt = 1: negatives that are not '!' rows are always covered."""
    def learner(task):
        hard = task.neg & ~task.bang if exempt else 0
        conj, _ = gated_build(E.mined(task.pos), task.ctx, tau, task.neg, E.U, task.unit, gamma, qmax, hard)
        return [tuple(conj)]
    return learner


def install(nested, codes=(120,), keep=(0, 1, 2)):
    """Add the gated covers to the configuration grid of nested.py (cover axis) without touching the existing covers."""
    base = nested.make_learner

    def make_learner(E, tau, cover):
        g = GAMMAS.get(cover)
        if g is None:
            return base(E, tau, cover)
        return make_gated_learner(E, tau, g[0], exempt=g[1])
    nested.make_learner = make_learner
    nested.COVERS = tuple(keep) + tuple(c for c in codes if c not in keep)
    return nested
