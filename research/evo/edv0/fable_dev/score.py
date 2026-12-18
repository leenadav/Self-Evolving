#!/usr/bin/env python3
"""Learner 3: evidence-aggregating rules.

A rule is ONE conjunction:  hard atoms  AND  one score atom  (AND atoms added to reject surviving training negatives).

  hard atoms   mined invariants whose prior violation rate q is <= tau_hard: a single violation rejects the row.
  score atom   ("sc", budget, groups): every remaining invariant with q <= q_soft carries an integer penalty (milli-nats).
               groups collects the atoms of one slot (one feature); a row's penalty is the sum over groups of the largest
               penalty among the group's violated atoms; the atom holds iff that sum is <= budget. One unreliable invariant
               that a new valid message breaks no longer rejects it, while a row that breaks many still goes.
  budget       delta0, raised to kappa * (largest penalty an internally held-out training positive gets from invariants
               mined without its fold): a family whose own units disagree with each other gets a looser score atom.

Every penalty comes from the cross-family reliability prior (and, for pen="lor", from the training negatives); nothing here
depends on a label string or on protocol knowledge. The score atom is an ordinary predicate over payload bytes.
"""
import math

try:
    import numpy as np
except ImportError:          # pure-python fallback (slower, identical integers)
    np = None

from core import EXTRA, bits, holds
from learn import internal_folds


def _sc_holds(a, m, transport):
    tot = 0
    for group in a[2]:
        for p, atom in group:          # largest penalty first
            if not holds(atom, m, transport):
                tot += p
                break
        if tot > a[1]:
            return False
    return True


EXTRA["sc"] = _sc_holds


def penalties(items, n):
    """items: [(slot, penalty_int, mask)]. Row penalties as a list/array of n integers."""
    if np is None:
        out = [0] * n
        best = {}
        for slot, p, m in items:
            d = best.setdefault(slot, {})
            for i in bits(~m & ((1 << n) - 1)):
                if d.get(i, 0) < p:
                    d[i] = p
        for d in best.values():
            for i, p in d.items():
                out[i] += p
        return out
    if not items:
        return np.zeros(n, np.int64)
    idx = {}
    for slot, p, m in items:
        idx.setdefault(slot, len(idx))
    order = sorted(range(len(items)), key=lambda j: idx[items[j][0]])
    nb = (n + 7) // 8
    V = np.empty((len(items), n), np.int32)
    starts = []
    last = None
    for r, j in enumerate(order):
        slot, p, m = items[j]
        if slot != last:
            starts.append(r)
            last = slot
        row = np.unpackbits(np.frombuffer(m.to_bytes(nb, "little"), dtype=np.uint8), bitorder="little")[:n]
        V[r] = (1 - row.astype(np.int32)) * p
    return np.maximum.reduceat(V, starts, axis=0).sum(axis=0, dtype=np.int64)


def le_mask(pen, budget, n):
    if np is None:
        out = 0
        for i in range(n):
            if pen[i] <= budget:
                out |= 1 << i
        return out
    return int.from_bytes(np.packbits(pen <= budget, bitorder="little").tobytes(), "little") & ((1 << n) - 1)


class Config3:
    HEAVY = ("tau_hard", "q_soft", "pen", "qmin", "kfold")

    def __init__(self, tau_hard=0.03, q_soft=0.5, pen="surp", qmin=0.01, kfold=5, delta0=2.0, kappa=1.0, dcap=None,
                 negdrive=1, neg_qmax=0.3, max_fp=None):
        self.tau_hard, self.q_soft, self.pen, self.qmin, self.kfold = tau_hard, q_soft, pen, qmin, kfold
        self.delta0, self.kappa, self.dcap, self.negdrive, self.neg_qmax, self.max_fp = delta0, kappa, dcap, negdrive, neg_qmax, max_fp

    def heavy(self):
        return tuple(getattr(self, k) for k in self.HEAVY)

    def key(self):
        return ("c3",) + self.heavy() + (self.delta0, self.kappa, self.dcap, self.negdrive, self.neg_qmax, self.max_fp)


def soft_items(mined, qs, cfg, neg):
    nneg = neg.bit_count()
    out = []
    for x, q in zip(mined, qs):
        if cfg.tau_hard < q <= cfg.q_soft:
            qq = max(q, cfg.qmin)
            if cfg.pen == "surp":
                p = -math.log(qq)
            else:
                r = ((neg & ~x[2]).bit_count() + 0.5) / (nneg + 1.0)
                p = math.log(r / (1.0 - r)) - math.log(qq / (1.0 - qq))
            pm = int(round(1000.0 * p))
            if pm > 0:
                out.append((x[4], pm, x[2], x[0]))
    return out


def prepare(engine, task, cfg):
    """Everything that depends only on the heavy part of the config."""
    U = engine.U
    prior = task.ctx
    full = engine.mined(task.pos)
    qs = [prior.q(x[1]) for x in full]
    hm = U.all
    for x, q in zip(full, qs):
        if q <= cfg.tau_hard:
            hm &= x[2]
    soft = soft_items(full, qs, cfg, task.neg)
    pen = penalties([(s, p, m) for s, p, m, a in soft], U.n)
    internal = []
    npu = len({task.unit[i] for i in bits(task.pos)})
    if npu >= 2:
        for f in internal_folds(task, cfg.kfold):
            trp, tpos = task.pos & ~f, task.pos & f
            if not trp or not tpos:
                continue
            mf = engine.mined(trp)
            qf = [prior.q(x[1]) for x in mf]
            hmf = U.all
            for x, q in zip(mf, qf):
                if q <= cfg.tau_hard:
                    hmf &= x[2]
            sf = soft_items(mf, qf, cfg, task.neg & ~f)
            pf = penalties([(s, p, m) for s, p, m, a in sf], U.n)
            internal.append((f, hmf, pf))
    return full, qs, hm, soft, pen, internal


def make_learner3(engine, cfg, stats=None, log=None):
    U = engine.U

    def learner(task):
        key = (task.pos, task.neg, task.seed, id(task.ctx)) + cfg.heavy()
        pre = None if stats is None else stats.get(key)
        if pre is None:
            pre = prepare(engine, task, cfg)
            if stats is not None:
                stats[key] = pre
        full, qs, hm, soft, pen, internal = pre
        budget = int(round(1000.0 * cfg.delta0))
        if cfg.kappa > 0:
            worst = 0
            for f, hmf, pf in internal:
                for i in bits(task.pos & f & hmf):
                    if pf[i] > worst:
                        worst = int(pf[i])
            budget = max(budget, int(cfg.kappa * worst))
        if cfg.dcap is not None:
            budget = min(budget, int(round(1000.0 * cfg.dcap)))
        sm = le_mask(pen, budget, U.n)
        cm = hm & sm
        surv = cm & task.neg
        extra = []
        if cfg.negdrive and surv:
            cand = sorted((q, j) for j, q in enumerate(qs) if cfg.tau_hard < q <= cfg.neg_qmax)
            for q, j in cand:
                m = full[j][2]
                if surv & ~m:
                    extra.append(full[j][0])
                    surv &= m
                    cm &= m
                    if not surv:
                        break
        if cfg.max_fp is not None:
            fp_int = 0
            for f, hmf, pf in internal:
                fp_int += (task.neg & f & hmf & le_mask(pf, budget, U.n)).bit_count()
            if log is not None:
                log.append((budget, fp_int, surv.bit_count()))
            if surv.bit_count() > cfg.max_fp or (not cfg.negdrive and fp_int > cfg.max_fp):
                return []
        groups = {}
        for s, p, m, a in soft:
            groups.setdefault(s, []).append((p, a))
        sc = ("sc", budget, tuple(tuple(sorted(g, key=lambda t: (-t[0], repr(t[1])))) for g in groups.values()))
        U._cache[sc] = sm
        hard = [x[0] for x, q in zip(full, qs) if q <= cfg.tau_hard]
        return [tuple(hard + extra + [sc])]
    return learner
