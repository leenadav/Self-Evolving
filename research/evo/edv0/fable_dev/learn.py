#!/usr/bin/env python3
"""The few-groups learner.

  rule(task) = AND of the mined invariants whose estimated violation rate q is <= tau
               (+ optionally the most reliable further invariants needed to reject surviving training negatives)

  q    comes from a CROSS-FAMILY RELIABILITY PRIOR: count tables "how often did an invariant of this description, mined
       from s units of some OTHER family, fail on that family's remaining units", with back-off over
       (kind) -> (kind, sub) -> (kind, sub, units) -> (kind, sub, units, x).
  tau  is chosen per task by INTERNAL grouped cross-validation on the training rows only (evidence the engine derives
       itself): the candidate that maximises internal TP - lam * internal FP; the learner ABSTAINS (empty rule) when even the
       best candidate shows internal false positives or too little internal recall.

No protocol knowledge: the prior is a table of counts over generic atom descriptions, fitted on other families' rows.
"""
import hashlib

from core import bits
from harness import Task
from mine import mine

UB = ((1, "1"), (2, "2"), (3, "3"), (4, "4"), (6, "5-6"), (9, "7-9"), (15, "10-15"))
TAUS = (0.0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)
SPLIT_SIZES = (1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30)


def ubucket(u):
    for hi, name in UB:
        if u <= hi:
            return name
    return "16+"


def keys_of(meta):
    kind, sub, ub, x = meta["kind"], str(meta.get("sub", "")), ubucket(meta.get("u", 0)), str(meta.get("x", ""))
    return ((kind,), (kind, sub), (kind, sub, ub), (kind, sub, ub, x))


def h32(*parts):
    return int(hashlib.sha256(":".join(str(p) for p in parts).encode()).hexdigest()[:8], 16)


class Engine:
    """Shared caches: mined invariants per positive set, per-family reliability tables."""

    def __init__(self, bench, miners=(mine,), cap=8.0, shrink=4.0, split_reps=4):
        self.B = bench
        self.U = bench.U
        self.miners = tuple(miners)
        self.cap, self.shrink, self.split_reps = cap, shrink, split_reps
        self._mined = {}
        self._tables = {}
        self.prior_labels = [l for l in bench.label_mask if not l.startswith("!")]

    # ---- mining (positives only, cached by positive set)
    def mined(self, pos):
        r = self._mined.get(pos)
        if r is None:
            view = Task(self.U, pos, 0, pos, self.B.bang, self.B.cls, self.B.unit, self.B.unit_mask, 0)
            r = []
            seen = set()
            for f in self.miners:
                for a, meta in f(view):
                    if a in seen:
                        continue
                    seen.add(a)
                    r.append((a, keys_of(meta), self.U.mask(a), meta))
            self._mined[pos] = r
        return r

    # ---- per-family reliability table
    def table(self, label, removed=0):
        pos = self.B.label_mask[label] & ~removed
        key = (label, pos)
        t = self._tables.get(key)
        if t is None:
            t = self._build_table(label, pos)
            self._tables[key] = t
        return t

    def _build_table(self, label, pos):
        B = self.B
        units = sorted({B.unit[i] for i in bits(pos)})
        tab = {}
        if len(units) < 2:
            return tab
        upos = {u: B.unit_mask[u] & pos for u in units}
        done = set()
        for s in SPLIT_SIZES:
            if s >= len(units):
                break
            for r in range(self.split_reps):
                order = sorted(units, key=lambda u: h32(B.data.rows[next(bits(upos[u]))]["unit"], s, r))
                tr = frozenset(order[:s])
                if tr in done:
                    continue
                done.add(tr)
                trm = 0
                for u in tr:
                    trm |= upos[u]
                test = [upos[u] for u in order[s:]]
                for a, keys, m, meta in self.mined(trm):
                    bad = sum(1 for tm in test if tm & ~m)
                    f = bad / len(test)
                    for k in keys:
                        e = tab.get(k)
                        if e is None:
                            tab[k] = [f, 1.0]
                        else:
                            e[0] += f
                            e[1] += 1.0
        for e in tab.values():
            if e[1] > self.cap:
                e[0] *= self.cap / e[1]
                e[1] = self.cap
        tot = [sum(e[0] for k, e in tab.items() if len(k) == 1), sum(e[1] for k, e in tab.items() if len(k) == 1)]
        tab[()] = tot
        return tab

    def prior(self, exclude=(), removed=0):
        """Reliability prior from every family except `exclude`, computed without the rows in `removed`."""
        tabs = [self.table(l, removed) for l in self.prior_labels if l not in exclude]
        return Prior(tabs, self.shrink)


class Prior:
    def __init__(self, tabs, shrink):
        tot = {}
        for t in tabs:
            for k, e in t.items():
                g = tot.get(k)
                if g is None:
                    tot[k] = [e[0], e[1]]
                else:
                    g[0] += e[0]
                    g[1] += e[1]
        self.tot = tot
        self.shrink = shrink
        g = tot.get((), [0.5, 1.0])
        self.q0 = g[0] / g[1] if g[1] else 0.5
        self._memo = {}

    def q(self, keys):
        r = self._memo.get(keys)
        if r is None:
            r = self.q0
            for k in keys:
                e = self.tot.get(k)
                if e is not None:
                    r = (e[0] + self.shrink * r) / (e[1] + self.shrink)
            self._memo[keys] = r
        return r


class Config:
    def __init__(self, lam=4.0, min_rec=0.0, max_fp=0, kfold=5, negdrive=True, tau1=0.05, taus=TAUS, strict_ties=True, neg_qmax=1.0):
        self.lam, self.min_rec, self.max_fp, self.kfold, self.negdrive = lam, min_rec, max_fp, kfold, negdrive
        self.tau1, self.taus, self.strict_ties, self.neg_qmax = tau1, taus, strict_ties, neg_qmax

    def key(self):
        return (self.lam, self.min_rec, self.max_fp, self.kfold, self.negdrive, self.tau1, self.taus, self.strict_ties, self.neg_qmax)


def build(atoms, prior, tau, neg, U, negdrive, neg_qmax):
    """atoms: [(atom, keys, mask, meta)]. Returns (conj atoms, mask)."""
    scored = [(prior.q(k), a, m) for a, k, m, _ in atoms]
    conj = []
    cm = U.all
    rest = []
    for q, a, m in scored:
        if q <= tau:
            conj.append(a)
            cm &= m
        else:
            rest.append((q, a, m))
    if negdrive and rest:
        surv = cm & neg
        while surv:
            best = None
            for q, a, m in rest:
                if q > neg_qmax:
                    continue
                rej = (surv & ~m).bit_count()
                if rej:
                    sc = rej / (q + 0.02)
                    if best is None or sc > best[0]:
                        best = (sc, q, a, m)
            if best is None:
                break
            conj.append(best[2])
            cm &= best[3]
            surv = cm & neg
    return conj, cm


def internal_folds(task, k):
    """Grouped folds over the training rows: positive units spread round-robin (hash order), other units by hash."""
    pu = sorted({task.unit[i] for i in bits(task.pos)}, key=lambda u: h32(task.seed, u))
    k = min(k, len(pu))
    fold_of = {u: j % k for j, u in enumerate(pu)}
    fm = [0] * k
    for i in bits(task.train):
        u = task.unit[i]
        j = fold_of.get(u)
        if j is None:
            j = h32(task.seed, "n", u) % k
        fm[j] |= 1 << i
    return fm


def make_learner(engine, cfg, log=None):
    U = engine.U

    def learner(task):
        prior = task.ctx
        npu = len({task.unit[i] for i in bits(task.pos)})
        if npu < 2:
            tau = cfg.tau1
            stats = None
        else:
            fm = internal_folds(task, cfg.kfold)
            tp = [0] * len(cfg.taus)
            fp = [0] * len(cfg.taus)
            n = 0
            for f in fm:
                trp = task.pos & ~f
                if not trp:
                    continue
                atoms = engine.mined(trp)
                neg = task.neg & ~f
                tpos = task.pos & f
                tneg = task.neg & f
                n += tpos.bit_count()
                for j, tau in enumerate(cfg.taus):
                    _, cm = build(atoms, prior, tau, neg, U, cfg.negdrive, cfg.neg_qmax)
                    tp[j] += (cm & tpos).bit_count()
                    fp[j] += (cm & tneg).bit_count()
            best = None
            for j, tau in enumerate(cfg.taus):
                sc = tp[j] - cfg.lam * fp[j]
                if best is None or sc > best[0] or (sc == best[0] and cfg.strict_ties):
                    best = (sc, j)
            j = best[1]
            tau = cfg.taus[j]
            stats = (tp[j], fp[j], n)
            if fp[j] > cfg.max_fp or tp[j] < cfg.min_rec * n:
                if log is not None:
                    log.append(("abstain", tau, stats))
                return []
        conj, cm = build(engine.mined(task.pos), prior, tau, task.neg, U, cfg.negdrive, cfg.neg_qmax)
        if log is not None:
            log.append(("rule", tau, stats, len(conj), (cm & task.neg).bit_count()))
        if cm & task.neg and cfg.max_fp == 0:
            return []
        return [tuple(conj)]
    return learner
