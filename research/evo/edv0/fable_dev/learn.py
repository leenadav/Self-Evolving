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
from harness import Guard, GuardU, Task
from mine import mine

UB = ((1, "1"), (2, "2"), (3, "3"), (4, "4"), (6, "5-6"), (9, "7-9"), (15, "10-15"))
TAUS = (0.0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)
SPLIT_SIZES = (1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30)
DIV_PREFIX = 48


def diversity(msgs, nunits):
    """How much the training positives differ from each other: share of the offsets of their common prefix (<= DIV_PREFIX
    bytes) at which they do not all agree, as a bucket. A family-level feature for the hierarchical prior."""
    if nunits < 2:
        return "1"
    n = min(min(len(m) for m in msgs), DIV_PREFIX)
    if n == 0:
        return "hi"
    var = sum(1 for k in range(n) if len({m[k] for m in msgs}) > 1) / n
    return "lo" if var < 0.2 else ("mid" if var < 0.5 else "hi")


def ubucket(u):
    for hi, name in UB:
        if u <= hi:
            return name
    return "16+"


def keys_of(meta):
    """Prior key of an atom: (bucket keys for the count-table prior, (class, kind, n1, u) for the Good-Turing prior)."""
    kind, sub, u, x = meta["kind"], str(meta.get("sub", "")), int(meta.get("u", 0)), str(meta.get("x", ""))
    n1 = int(meta.get("n1", 0))
    if kind in ("b", "e"):
        cls = (kind, "c" if meta.get("nv", 1) == 1 else "s", x)      # constant / set, position bucket + coverage
    else:
        cls = (kind, sub)
    return (((kind,), (kind, sub), (kind, sub, ubucket(u)), (kind, sub, ubucket(u), x)), cls, kind, min(n1, 8), min(u, 40))


def slot_of(atom, meta):
    """The FEATURE an atom instantiates, without its fitted values: atoms mined from different subsets of a family's positives
    that share a slot are the same feature re-fitted. Miners may give meta["slot"]; otherwise fitted sets are masked."""
    s = meta.get("slot")
    if s is not None:
        return s
    t = atom[0]
    if t in ("b", "e", "bm", "lmod"):
        return (t, atom[1])
    if t in ("lmin", "lmax", "lset", "tr"):
        return (t,)
    if t == "lf":
        return (t, atom[1], atom[2], atom[3], atom[5])
    return tuple("*" if isinstance(x, frozenset) else x for x in atom)


def h32(*parts):
    return int(hashlib.sha256(":".join(str(p) for p in parts).encode()).hexdigest()[:8], 16)


class Engine:
    """Shared caches: mined invariants per positive set, per-family reliability tables."""

    def __init__(self, bench, miners=(mine,), cap=8.0, shrink=4.0, split_reps=4, prior_kind="bucket", gt_cap=40.0, gt_min=12.0,
                 hm=2.0, htop="cls", drop_kinds=()):
        self.prior_kind, self.gt_cap, self.gt_min, self.hm, self.htop = prior_kind, gt_cap, gt_min, hm, htop
        self.drop_kinds = frozenset(drop_kinds)
        self.B = bench
        self.U = bench.U
        self.miners = tuple(miners)
        self.cap, self.shrink, self.split_reps = cap, shrink, split_reps
        self._mined = {}
        self._tables = {}
        self._priors = {}
        # families of the prior: every label class none of whose rows carries the '!' ROW FLAG set by the data layer
        # (no label string is inspected here)
        self.prior_labels = [l for l, m in bench.label_mask.items() if not m & bench.bang]

    # ---- mining (positives only, cached by positive set)
    def mined(self, pos):
        r = self._mined.get(pos)
        if r is None:
            # a miner sees payload, transport and group id of the rows it mines - nothing else (read guards)
            view = Task(GuardU(self.U, pos), pos, 0, pos, 0, None, Guard(self.B.unit, pos), None, 0)
            r = []
            seen = set()
            units = {self.B.unit[i] for i in bits(pos)}
            div = diversity([self.U.msgs[i] for i in bits(pos)], len(units)) if pos else "1"
            sib = 0                                   # rows sharing a unit with a training positive: its near-miss siblings
            for u in units:
                sib |= self.B.unit_mask[u]
            sib &= ~pos
            for f in self.miners:
                for a, meta in f(view):
                    if a in seen or meta["kind"] in self.drop_kinds:
                        continue
                    seen.add(a)
                    m = self.U.mask(a)
                    sr = "n" if not sib else str(min((sib & ~m).bit_count(), 2))
                    r.append((a, keys_of(meta) + (div, sr), m, meta, slot_of(a, meta)))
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
                for a, keys, m, meta, _ in self.mined(trm):
                    bad = sum(1 for tm in test if tm & ~m)
                    f = bad / len(test)
                    for k in keys[0] + (("g",) + keys[1:],):
                        e = tab.get(k)
                        if e is None:
                            tab[k] = [f, 1.0]
                        else:
                            e[0] += f
                            e[1] += 1.0
        gt = {}
        for k in [k for k in tab if k[0] == "g"]:
            gt[k[1:]] = tab.pop(k)
        for e in tab.values():
            if e[1] > self.cap:
                e[0] *= self.cap / e[1]
                e[1] = self.cap
        tot = [sum(e[0] for k, e in tab.items() if len(k) == 1), sum(e[1] for k, e in tab.items() if len(k) == 1)]
        tab[()] = tot
        # Good-Turing cells: cap this family's weight per class
        wsum = {}
        for key, e in gt.items():
            wsum[key[0]] = wsum.get(key[0], 0.0) + e[1]
        for key, e in gt.items():
            cls = key[0]
            if wsum[cls] > self.gt_cap:
                e[0] *= self.gt_cap / wsum[cls]
                e[1] *= self.gt_cap / wsum[cls]
        tab["gt"] = gt
        return tab

    def prior(self, exclude=(), removed=0):
        """Reliability prior from every family except `exclude`, computed without the rows in `removed`."""
        key = (frozenset(exclude), removed)
        p = self._priors.get(key)
        if p is None:
            tabs = [self.table(l, removed) for l in self.prior_labels if l not in exclude]
            if self.prior_kind == "gt":
                p = PriorGT(tabs, self.gt_min, len(self._priors))
            elif self.prior_kind == "h":
                p = PriorH(tabs, self.hm, len(self._priors), self.htop)
            elif self.prior_kind == "isotonic":
                p = PriorIso(tabs, self.shrink, len(self._priors))
            else:
                p = Prior(tabs, self.shrink, len(self._priors))
            self._priors[key] = p
        return p


class Prior:
    def __init__(self, tabs, shrink, uid=0):
        self.uid = uid
        tot = {}
        for t in tabs:
            for k, e in t.items():
                if k == "gt":
                    continue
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
            for k in keys[0]:
                e = self.tot.get(k)
                if e is not None:
                    r = (e[0] + self.shrink * r) / (e[1] + self.shrink)
            self._memo[keys] = r
        return r


GT_A = (0.02, 0.05, 0.1, 0.2, 0.35, 0.6, 1.0, 1.7, 3.0)
GT_B = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)


def gt_q(n1, u, a, b):
    q = (n1 + a) / (u + b + 1e-9)
    return 0.999 if q > 0.999 else (0.001 if q < 0.001 else q)


def gt_fit(cells):
    """cells: {(n1, u): [violations, trials]}. Returns (a, b) minimising the log-loss of q = (n1 + a) / (u + b)."""
    import math
    best = None
    items = [(n1, u, e[0], e[1]) for (n1, u), e in sorted(cells.items())]
    for a in GT_A:
        for b in GT_B:
            ll = 0.0
            for n1, u, v, t in items:
                q = gt_q(n1, u, a, b)
                ll -= v * math.log(q) + (t - v) * math.log(1.0 - q)
            if best is None or ll < best[0] - 1e-12:
                best = (ll, a, b)
    return best[1], best[2]


class PriorGT:
    """Good-Turing style reliability prior: an invariant with n1 single-unit values among u supporting units is violated by
    a new unit with probability q = (n1 + a) / (u + b); (a, b) are fitted per atom class on the other families' simulated
    few-unit splits, falling back to the atom kind and then to all atoms when a class has little data."""

    def __init__(self, tabs, min_weight, uid=0):
        self.uid = uid
        cls_cells, kind_cells, all_cells = {}, {}, {}
        for t in tabs:
            for (cls, kind, n1, u, *_), e in t.get("gt", {}).items():
                for d, k in ((cls_cells, cls), (kind_cells, kind)):
                    c = d.setdefault(k, {})
                    g = c.get((n1, u))
                    if g is None:
                        c[(n1, u)] = [e[0], e[1]]
                    else:
                        g[0] += e[0]
                        g[1] += e[1]
                g = all_cells.get((n1, u))
                if g is None:
                    all_cells[(n1, u)] = [e[0], e[1]]
                else:
                    g[0] += e[0]
                    g[1] += e[1]
        self.min_weight = min_weight
        self._cells = (cls_cells, kind_cells, all_cells)
        self._fit = {}
        self._memo = {}

    def _params(self, level, key):
        k = (level, key)
        p = self._fit.get(k)
        if p is None:
            cells = self._cells[2] if level == 2 else self._cells[level].get(key, {})
            w = sum(e[1] for e in cells.values())
            if level < 2 and w < self.min_weight:
                p = None
            else:
                p = gt_fit(cells) if cells else (1.0, 1.0)
            self._fit[k] = p if p is not None else False
        return p or None

    def q(self, keys):
        r = self._memo.get(keys)
        if r is None:
            _, cls, kind, n1, u = keys[:5]
            p = self._params(0, cls) or self._params(1, kind) or self._params(2, None)
            r = gt_q(n1, u, p[0], p[1])
            self._memo[keys] = r
        return r


class PriorH:
    """Hierarchical Good-Turing prior. Levels: all atoms -> atom kind -> atom class -> class + diversity bucket of the training
    positives. Every level is fitted on its own cells plus pseudo-observations at its parent's rate worth `m` average
    families, so a class that only few other families exhibit stays close to its parent instead of trusting them fully."""

    def __init__(self, tabs, m, uid=0, top="cls"):
        self.uid, self.m, self.top, self.topname = uid, m, 2 if top == "cls" else 3, top
        self._cells = ({}, {}, {}, {})
        self._fams = ({}, {}, {}, {})
        for t in tabs:
            seen = (set(), set(), set(), set())
            for (cls, kind, n1, u, div, sr), e in t.get("gt", {}).items():
                for lv, k in ((0, None), (1, kind), (2, cls), (3, (cls, sr if top == "sr" else div))):
                    c = self._cells[lv].setdefault(k, {})
                    g = c.get((n1, u))
                    if g is None:
                        c[(n1, u)] = [e[0], e[1]]
                    else:
                        g[0] += e[0]
                        g[1] += e[1]
                    seen[lv].add(k)
            for lv in range(4):
                for k in seen[lv]:
                    self._fams[lv][k] = self._fams[lv].get(k, 0) + 1
        self._fit, self._memo = {}, {}

    def _params(self, lv, chain):
        k = (lv, chain[lv])
        p = self._fit.get(k)
        if p is None:
            cells = self._cells[lv].get(chain[lv])
            if lv == 0:
                p = gt_fit(cells) if cells else (1.0, 1.0)
            else:
                par = self._params(lv - 1, chain)
                if not cells:
                    p = par
                else:
                    w = self.m / self._fams[lv][chain[lv]]
                    aug = {nu: [e[0] + w * e[1] * gt_q(nu[0], nu[1], par[0], par[1]), e[1] * (1.0 + w)] for nu, e in cells.items()}
                    p = gt_fit(aug)
            self._fit[k] = p
        return p

    def q(self, keys):
        r = self._memo.get(keys)
        if r is None:
            _, cls, kind, n1, u, div, sr = keys
            p = self._params(self.top, (None, kind, cls, (cls, sr if self.topname == "sr" else div)))
            r = gt_q(n1, u, p[0], p[1])
            self._memo[keys] = r
        return r


UEDGE = (1, 2, 3, 4, 6, 9, 15)


def ub_index(u):
    for j, hi in enumerate(UEDGE):
        if u <= hi:
            return j
    return len(UEDGE)


def pav_down(rates, weights):
    """Weighted pool-adjacent-violators: the closest non-increasing sequence."""
    blocks = [[r, w, 1] for r, w in zip(rates, weights)]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] < blocks[i + 1][0] - 1e-15:
            a, b = blocks[i], blocks[i + 1]
            w = a[1] + b[1]
            blocks[i] = [(a[0] * a[1] + b[0] * b[1]) / w if w else max(a[0], b[0]), w, a[2] + b[2]]
            del blocks[i + 1]
            i = max(i - 1, 0)
        else:
            i += 1
    out = []
    for r, w, n in blocks:
        out += [r] * n
    return out


class PriorIso:
    """Reliability prior with a non-parametric, monotone support curve.

    For an invariant without single-unit values (n1 == 0): q = curve_class(u), the share of such invariants of the same class,
    mined from u units of another family, that a further unit of that family violated; curves are shrunk class -> kind ->
    all atoms and made non-increasing in u. With single-unit values (n1 >= 1) a Good-Turing term (n1 + a) / (u + b), fitted
    per kind on the other families, is combined: q = max(curve, Good-Turing)."""

    def __init__(self, tabs, shrink, uid=0):
        self.uid = uid
        nb = len(UEDGE) + 1
        cls_c, kind_c, glob = {}, {}, [[0.0, 0.0] for _ in range(nb)]
        kind_s, glob_s = {}, {}
        for t in tabs:
            for (cls, kind, n1, u, *_), e in t.get("gt", {}).items():
                if n1 == 0:
                    j = ub_index(u)
                    for d, k in ((cls_c, cls), (kind_c, kind)):
                        c = d.get(k)
                        if c is None:
                            c = d[k] = [[0.0, 0.0] for _ in range(nb)]
                        c[j][0] += e[0]
                        c[j][1] += e[1]
                    glob[j][0] += e[0]
                    glob[j][1] += e[1]
                else:
                    for d in (kind_s.setdefault(kind, {}), glob_s):
                        g = d.get((n1, u))
                        if g is None:
                            d[(n1, u)] = [e[0], e[1]]
                        else:
                            g[0] += e[0]
                            g[1] += e[1]
        tv = sum(g[0] for g in glob)
        tt = sum(g[1] for g in glob)
        base = tv / tt if tt else 0.5
        self.g = pav_down([(g[0] + shrink * base) / (g[1] + shrink) for g in glob], [g[1] + shrink for g in glob])
        self.shrink = shrink
        self._kind_c, self._cls_c = kind_c, cls_c
        self._kind_s, self._glob_s = kind_s, glob_s
        self._kc, self._cc, self._sp, self._memo = {}, {}, {}, {}

    def _curve(self, store, cache, key, parent):
        c = cache.get(key)
        if c is None:
            raw = store.get(key)
            if raw is None:
                c = parent
            else:
                c = pav_down([(g[0] + self.shrink * p) / (g[1] + self.shrink) for g, p in zip(raw, parent)],
                             [g[1] + self.shrink for g in raw])
            cache[key] = c
        return c

    def _single(self, kind):
        p = self._sp.get(kind)
        if p is None:
            cells = self._kind_s.get(kind, {})
            if sum(e[1] for e in cells.values()) < 12.0:
                cells = self._glob_s
            p = self._sp[kind] = gt_fit(cells) if cells else (1.0, 1.0)
        return p

    def q(self, keys):
        r = self._memo.get(keys)
        if r is None:
            _, cls, kind, n1, u = keys[:5]
            kc = self._curve(self._kind_c, self._kc, kind, self.g)
            r = self._curve(self._cls_c, self._cc, cls, kc)[ub_index(u)]
            if n1:
                a, b = self._single(kind)
                r = max(r, gt_q(n1, u, a, b))
            self._memo[keys] = r
        return r


class Config:
    """lam: internal false positives cost lam true positives; min_rec / max_fp: abstain when the chosen candidate's internal
    recall is below min_rec or its internal false positives exceed max_fp; kfold: internal folds; negdrive: which candidate
    families are searched (0 = thresholded conjunction only, 1 = with negative-driven additions only, 2 = both)."""

    def __init__(self, lam=4.0, min_rec=0.0, max_fp=0, kfold=5, negdrive=2, tau1=0.05, taus=TAUS, neg_qmax=1.0):
        self.lam, self.min_rec, self.max_fp, self.kfold, self.negdrive = lam, min_rec, max_fp, kfold, negdrive
        self.tau1, self.taus, self.neg_qmax = tau1, tuple(taus), neg_qmax

    def key(self):
        return (self.lam, self.min_rec, self.max_fp, self.kfold, self.negdrive, self.tau1, self.taus, self.neg_qmax)

    def cands(self):
        nds = {0: (False,), 1: (True,), 2: (False, True)}[self.negdrive]
        return [(tau, nd) for nd in nds for tau in self.taus]


def build(atoms, prior, tau, neg, U, negdrive, neg_qmax):
    """atoms: [(atom, keys, mask, meta)]. Returns (conj atoms, mask)."""
    scored = [(prior.q(k), a, m) for a, k, m, _, _ in atoms]
    conj = []
    cm = U.all
    rest = []
    for q, a, m in scored:
        if q <= tau:
            conj.append(a)
            cm &= m
        else:
            rest.append((q, a, m))
    if negdrive == 5 and rest:
        # redundant cover: EVERY further invariant (risk <= neg_qmax) that rejects a training negative surviving the core
        surv = cm & neg
        for q, a, m in rest:
            if q <= neg_qmax and surv & ~m:
                conj.append(a)
                cm &= m
    elif negdrive and rest:
        surv = cm & neg
        while surv:
            best = None
            for q, a, m in rest:
                if q > neg_qmax:
                    continue
                rej = (surv & ~m).bit_count()
                if rej:
                    sc = rej / (q + 0.02) if negdrive != 2 else -q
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


def internal_stats(engine, task, prior, cfg):
    """Internal grouped CV on the training rows: per candidate (tau, negdrive) the internal TP and FP; n positives scored."""
    cands = cfg.cands()
    tp = [0] * len(cands)
    fp = [0] * len(cands)
    n = 0
    for f in internal_folds(task, cfg.kfold):
        trp = task.pos & ~f
        if not trp:
            continue
        atoms = engine.mined(trp)
        neg = task.neg & ~f
        tpos = task.pos & f
        tneg = task.neg & f
        n += tpos.bit_count()
        for j, (tau, nd) in enumerate(cands):
            _, cm = build(atoms, prior, tau, neg, engine.U, nd, cfg.neg_qmax)
            tp[j] += (cm & tpos).bit_count()
            fp[j] += (cm & tneg).bit_count()
    return tp, fp, n


def make_learner(engine, cfg, log=None, stats=None):
    """stats: optional dict shared between configurations that differ only in how the internal statistics are used."""
    U = engine.U
    cands = cfg.cands()

    def learner(task):
        prior = task.ctx
        npu = len({task.unit[i] for i in bits(task.pos)})
        if npu < 2:
            tau, nd = cfg.tau1, cfg.negdrive > 0
            st = None
        else:
            key = (prior.uid, task.pos, task.neg, task.seed, cfg.kfold, cfg.negdrive, cfg.taus, cfg.neg_qmax)
            r = None if stats is None else stats.get(key)
            if r is None:
                r = internal_stats(engine, task, prior, cfg)
                if stats is not None:
                    stats[key] = r
            tp, fp, n = r
            best = None
            for j in range(len(cands)):
                sc = tp[j] - cfg.lam * fp[j]
                if best is None or sc >= best[0]:
                    best = (sc, j)
            j = best[1]
            tau, nd = cands[j]
            st = (tp[j], fp[j], n)
            if fp[j] > cfg.max_fp or tp[j] < cfg.min_rec * n:
                if log is not None:
                    log.append(("abstain", tau, nd, st))
                return []
        conj, cm = build(engine.mined(task.pos), prior, tau, task.neg, U, nd, cfg.neg_qmax)
        if log is not None:
            log.append(("rule", tau, nd, st, len(conj), (cm & task.neg).bit_count()))
        if (cm & task.neg).bit_count() > cfg.max_fp:
            return []
        return [tuple(conj)]
    return learner


# ---------------------------------------------------------------------------------------------------------------------------
# Learner 2: cross-validated, cost-sensitive selection of invariant SLOTS.

class Config2:
    """tau_core: every slot whose prior violation rate is <= tau_core is always used (protection against near-miss kinds the
    training negatives do not show). Further slots are added greedily while they pay for themselves on the internal folds:
    gain = lam * (internal negatives newly rejected) - (internal positives newly lost) - mu * n_pos * q(slot).
    Abstain when the selected rule keeps more than max_fp internal negatives or fewer than min_rec of the internal positives."""

    def __init__(self, tau_core=0.05, lam=8.0, mu=1.0, kfold=5, max_fp=0, min_rec=0.0, q_max=1.0, tau1=None):
        self.tau_core, self.lam, self.mu, self.kfold, self.max_fp, self.min_rec, self.q_max = tau_core, lam, mu, kfold, max_fp, min_rec, q_max
        self.tau1 = tau_core if tau1 is None else tau1

    def key(self):
        return ("c2", self.tau_core, self.lam, self.mu, self.kfold, self.max_fp, self.min_rec, self.q_max, self.tau1)


def slot_stats(engine, task, kfold):
    """Per slot of the full fit: internal held-out positives that violate the slot re-fitted without their fold, and internal
    held-out negatives it rejects. Returns (full, viol, rej) with full = [(atom, keys, mask, meta, slot)]."""
    full = engine.mined(task.pos)
    viol = {x[4]: 0 for x in full}
    rej = {x[4]: 0 for x in full}
    for f in internal_folds(task, kfold):
        trp = task.pos & ~f
        if not trp:
            continue
        tpos, tneg = task.pos & f, task.neg & f
        for a, keys, m, meta, slot in engine.mined(trp):
            if slot in viol:
                viol[slot] |= tpos & ~m
                rej[slot] |= tneg & ~m
    return full, viol, rej


def make_learner2(engine, cfg, log=None, stats=None):
    U = engine.U

    def learner(task):
        prior = task.ctx
        npu = len({task.unit[i] for i in bits(task.pos)})
        full = engine.mined(task.pos)
        if npu < 2:
            conj = [x[0] for x in full if prior.q(x[1]) <= cfg.tau1]
            return [tuple(conj)]
        key = (task.pos, task.neg, task.seed, cfg.kfold)
        r = None if stats is None else stats.get(key)
        if r is None:
            r = slot_stats(engine, task, cfg.kfold)
            if stats is not None:
                stats[key] = r
        full, viol, rej = r
        n = task.pos.bit_count()
        qs = [prior.q(x[1]) for x in full]
        chosen = [i for i, q in enumerate(qs) if q <= cfg.tau_core]
        lost = 0
        cover = 0
        for i in chosen:
            lost |= viol[full[i][4]]
            cover |= rej[full[i][4]]
        surv = task.neg & ~cover
        rest = [i for i, q in enumerate(qs) if cfg.tau_core < q <= cfg.q_max]
        while surv and rest:
            best = None
            for i in rest:
                slot = full[i][4]
                r_new = (surv & rej[slot]).bit_count()
                if not r_new:
                    continue
                gain = cfg.lam * r_new - (viol[slot] & ~lost).bit_count() - cfg.mu * n * qs[i]
                if best is None or gain > best[0]:
                    best = (gain, i)
            if best is None or best[0] <= 0:
                break
            i = best[1]
            chosen.append(i)
            rest.remove(i)
            lost |= viol[full[i][4]]
            surv &= ~rej[full[i][4]]
        tp_int = n - lost.bit_count()
        fp_int = surv.bit_count()
        if log is not None:
            log.append((len(chosen), tp_int, fp_int, n))
        if fp_int > cfg.max_fp or tp_int < cfg.min_rec * n:
            return []
        cm = U.all
        for i in chosen:
            cm &= full[i][2]
        if (cm & task.neg).bit_count() > cfg.max_fp:
            return []
        return [tuple(full[i][0] for i in chosen)]
    return learner
