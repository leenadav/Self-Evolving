#!/usr/bin/env python3
"""Risk pooling for keyed invariants (recall anatomy).

Diagnosis (inner development universes, engine gt-all, cover 2): a rule holds about 14 keyed atoms ("kif": IF the key byte
has a value seen in training THEN a consequent). Each one alone is reliable (violated by about 2% of the held-out units,
prior q about 0.05), but a rule threshold on the single atom ignores that the atoms of one key function guard DIFFERENT
key values: a payload carries one key value, so their violation events are (nearly) disjoint and the chance that a new
unit breaks SOME atom of the group is close to the SUM of the single risks. Keyed atoms were the only rejecting kind for
20 of the 156 held-out positives lost at tau 0.10 and for 7 of the 214 lost at tau 0.30.

Remedy: before thresholding, every keyed atom gets the pooled risk of its key function,
    q_pool = min(0.999, sum of q over the keyed atoms that share the key kind and key position),
so a key function enters the rule as a whole when its total risk is acceptable. Other atoms keep their own q.
The grouping uses only the generic shape of the atom (("kif", cond, cons): cond[0] is the key kind, cond[1] its position);
no value, offset or family is singled out.

make_learner(E, tau, cover) has the signature of nested.make_learner (covers 0 / 1 / 2 of the grid).

MEASURED OUTCOME (nested inner-only protocol, predicted TP / '!' FP / other FP; inside the noise band, NOT a real gain):
                                   strict          mid             balanced
  gt-all, reference                53.0/6.5/0.6    55.0/7.2/0.0    105.1/22.9/0.8
  gt-all, pooled                   59.1/6.5/0.6    60.1/6.2/0.0    107.3/20.7/0.8
  gt-all + bucket-all, reference   54.0/8.5/0.6    71.4/10.6/0.0   105.1/22.9/0.8
  gt-all + bucket-all, pooled      59.1/7.5/0.6    60.2/23.5/0.0   107.3/20.7/0.8   (mid: unstable pick of the bucket engine)
The pooling rule (per key function, rather than per key function and consequent, or over all keyed atoms) was chosen among
four variants on development-universe numbers, so the small shift is not an independent confirmation.
"""
Q_MAX = 0.999


def group_of(atom):
    """Risk group of an atom, or None when it is scored alone."""
    if atom[0] == "kif":
        return ("kif",) + tuple(atom[1][:2])
    return None


def pooled_q(atoms, prior):
    """atoms: [(atom, keys, mask, meta, slot)] as returned by Engine.mined. Returns the list of risks used for the rule."""
    qs = [prior.q(x[1]) for x in atoms]
    tot = {}
    for q, x in zip(qs, atoms):
        g = group_of(x[0])
        if g is not None:
            tot[g] = tot.get(g, 0.0) + q
    out = []
    for q, x in zip(qs, atoms):
        g = group_of(x[0])
        out.append(q if g is None else min(Q_MAX, tot[g]))
    return out


def build_pooled(atoms, prior, tau, neg, U, cover):
    """Like learn.build (cover 0: none, 1: most rejections per unit of risk first, 2: most reliable rejecting invariant
    first), with pooled risks. Returns (conj atoms, mask)."""
    qs = pooled_q(atoms, prior)
    conj, rest = [], []
    cm = U.all
    for q, x in zip(qs, atoms):
        if q <= tau:
            conj.append(x[0])
            cm &= x[2]
        else:
            rest.append((q, x[0], x[2]))
    if cover and rest:
        surv = cm & neg
        while surv:
            best = None
            for q, a, m in rest:
                rej = (surv & ~m).bit_count()
                if rej:
                    sc = rej / (q + 0.02) if cover != 2 else -q
                    if best is None or sc > best[0]:
                        best = (sc, q, a, m)
            if best is None:
                break
            conj.append(best[2])
            cm &= best[3]
            surv = cm & neg
    return conj, cm


def make_learner(E, tau, cover):
    def learner(task):
        conj, _ = build_pooled(E.mined(task.pos), task.ctx, tau, task.neg, E.U, cover)
        return [tuple(conj)]
    return learner
