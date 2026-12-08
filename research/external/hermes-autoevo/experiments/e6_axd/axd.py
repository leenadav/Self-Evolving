#!/usr/bin/env python3
"""E6 AXD: domain-agnostic active experiment design over black-box engines. Python 3 stdlib only.

Substrate supplied by the researcher (see PREREG.md): an input-type adapter, the atom grammar, decision trees,
proposal operators, and the MDL expansion rule. The system chooses experiments, parameters, compositions and
expansion, and re-weights its operators.
"""
import collections
import datetime
import functools
import ipaddress
import json
import math
import random
import sys
import time

INF = 10**9
CNT = collections.Counter()  # compute accounting


def popc(x):
    return x.bit_count()


# ----------------------------------------------------------------------------- engines (black boxes)
def eng_date(x):
    try:
        datetime.date(*x)
        return 1
    except (ValueError, OverflowError):
        return 0


def eng_isocal(x):
    try:
        datetime.date.fromisocalendar(*x)
        return 1
    except (ValueError, OverflowError):
        return 0


def eng_ip(x):
    try:
        ipaddress.ip_address(".".join(map(str, x)))
        return 1
    except ValueError:
        return 0


def make_lru(n):
    def run(seq):
        @functools.lru_cache(maxsize=n)
        def f(k):
            return k
        out = []
        for t in seq:
            h = f.cache_info().hits
            f(t)
            out.append(1 if f.cache_info().hits > h else 0)
        return out
    return run


def make_fifo(n):  # researcher-authored engine (declared in PREREG)
    def run(seq):
        q = collections.deque(maxlen=n)
        out = []
        for t in seq:
            if t in q:
                out.append(1)
            else:
                out.append(0)
                q.append(t)
        return out
    return run


ENGINES = {
    "D1": dict(kind="vector", f=eng_date, ranges=[(0, 10000), (0, 13), (0, 32)]),
    "D2": dict(kind="sequence", f=make_lru(7), alphabet=16, length=40),
    "V1": dict(kind="vector", f=eng_isocal, ranges=[(1, 9999), (0, 54), (0, 8)]),
    "V2": dict(kind="sequence", f=make_lru(13), alphabet=24, length=40),
    "V3": dict(kind="sequence", f=make_fifo(5), alphabet=16, length=40),
    "V4": dict(kind="vector", f=eng_ip, ranges=[(0, 300)] * 4),
}


# ----------------------------------------------------------------------------- vector atoms
MODS = [2, 3, 4, 5, 7, 8, 10, 12, 16, 25, 100, 400]


def thresholds(vals, cap=40):
    v = sorted(set(vals))
    if len(v) <= cap:
        return v
    return [v[int(i * (len(v) - 1) / (cap - 1))] for i in range(cap)]


def vector_atoms(X, ranges, levels):
    n = len(ranges)
    atoms = []  # (level, name, fn)
    for i in range(n):
        col = [x[i] for x in X]
        for c in thresholds(col + [ranges[i][0], ranges[i][1]]):
            atoms.append((0, f"f{i}<={c}", (lambda x, i=i, c=c: x[i] <= c)))
        eqs = sorted(set(col)) if ranges[i][1] - ranges[i][0] <= 64 else [v for v, _ in collections.Counter(col).most_common(10)]
        for c in eqs:
            atoms.append((0, f"f{i}=={c}", (lambda x, i=i, c=c: x[i] == c)))
    for i in range(n):
        for j in range(i + 1, n):
            atoms.append((0, f"f{i}==f{j}", (lambda x, i=i, j=j: x[i] == x[j])))
            atoms.append((0, f"f{i}<=f{j}", (lambda x, i=i, j=j: x[i] <= x[j])))
    if 1 in levels:
        for i in range(n):
            for m in MODS:
                atoms.append((1, f"f{i}%{m}==0", (lambda x, i=i, m=m: x[i] % m == 0)))
    if 2 in levels:
        for i in range(n):
            for j in range(i + 1, n):
                for c in thresholds([x[i] + x[j] for x in X], 16):
                    atoms.append((2, f"f{i}+f{j}<={c}", (lambda x, i=i, j=j, c=c: x[i] + x[j] <= c)))
    return atoms


# ----------------------------------------------------------------------------- sequence features
# feature = (slice, filter, agg); slice in occ/all/miss, filter in all/miss, agg in len/distinct/count
SEQ_FEATS = [(s, f, a) for s in ("occ", "all", "miss") for f in ("all", "miss") for a in ("len", "distinct", "count")]


def feat_level(ft):
    return 0 if (ft[0] in ("occ", "all") and ft[1] == "all") else 1


def seq_features(seq, labels, i, feats):
    t = seq[i]
    out = []
    for (s, f, a) in feats:
        CNT["feature_evals"] += 1
        if s == "all":
            lo = 0
        elif s == "occ":
            lo = None
            for j in range(i - 1, -1, -1):
                if seq[j] == t:
                    lo = j + 1
                    break
        else:
            lo = None
            for j in range(i - 1, -1, -1):
                if seq[j] == t and labels[j] == 0:
                    lo = j + 1
                    break
        if lo is None:
            out.append(INF)
            continue
        idx = range(lo, i)
        if f == "miss":
            idx = [j for j in idx if labels[j] == 0]
        sl = [seq[j] for j in idx]
        out.append(len(sl) if a == "len" else len(set(sl)) if a == "distinct" else sl.count(t))
    return out


def seq_atoms(F, feats):
    atoms = []
    for k, ft in enumerate(feats):
        vals = [r[k] for r in F if r[k] < INF]
        atoms.append((feat_level(ft), f"{ft}==INF", (lambda r, k=k: r[k] >= INF)))
        for c in sorted(set(vals))[:30]:
            atoms.append((feat_level(ft), f"{ft}<={c}", (lambda r, k=k, c=c: r[k] <= c)))
    return atoms


# ----------------------------------------------------------------------------- trees on bitsets
def build_bits(points, atoms):
    bits = []
    for (_, _, fn) in atoms:
        b = 0
        for p, x in enumerate(points):
            if fn(x):
                b |= 1 << p
        CNT["atom_evals"] += len(points)
        bits.append(b)
    return bits


def ent(p, n):
    if n == 0 or p == 0 or p == n:
        return 0.0
    q = p / n
    return -(q * math.log2(q) + (1 - q) * math.log2(1 - q)) * n


def grow(mask, bits, ybits, depth, allowed):
    n = popc(mask)
    p = popc(mask & ybits)
    if p == 0 or p == n or depth == 0:
        return ("L", 1 if 2 * p >= n and n else 0, n, min(p, n - p))
    base, best, bi = ent(p, n), 1e-9, -1
    for a in allowed:
        CNT["split_evals"] += 1
        l = mask & bits[a]
        nl = popc(l)
        if nl == 0 or nl == n:
            continue
        g = base - ent(popc(l & ybits), nl) - ent(p - popc(l & ybits), n - nl)
        if g > best:
            best, bi = g, a
    if bi < 0:
        return ("L", 1 if 2 * p >= n else 0, n, min(p, n - p))
    return ("N", bi, grow(mask & bits[bi], bits, ybits, depth - 1, allowed),
            grow(mask & ~bits[bi], bits, ybits, depth - 1, allowed))


def predict(tree, x, atoms):
    while tree[0] == "N":
        CNT["pred_atom"] += 1
        tree = tree[2] if atoms[tree[1]][2](x) else tree[3]
    return tree[1]


def tree_dl(tree, n_atoms):
    if tree[0] == "L":
        n, e = tree[2], tree[3]
        return 2 + (math.log2(math.comb(n, e)) if e else 0) + (math.log2(n + 1) if e else 0)
    return 1 + math.log2(max(n_atoms, 2)) + tree_dl(tree[2], n_atoms) + tree_dl(tree[3], n_atoms)


def residual(tree):
    return tree[3] if tree[0] == "L" else residual(tree[2]) + residual(tree[3])


# ----------------------------------------------------------------------------- learner
class Learner:
    def __init__(self, spec, arm, rng, exp=None):
        self.s, self.arm, self.rng = spec, arm, rng
        self.kind = spec["kind"]
        allv = [0, 1, 2] if self.kind == "vector" else [0, 1]
        self.levels = set(allv) if arm in ("random", "fixed", "qbc") else {0}
        self.order = [l for l in allv if l not in self.levels]
        ops = (["uniform", "mut1", "mut2", "walk", "recomb"] if self.kind == "vector"
               else ["uniform", "mut1", "splice", "periodic", "reuse"])
        self.w = {o: [1.0, 2.0] for o in ops}  # Beta(success, trials) pseudo-counts
        if exp and self.kind in exp:
            e = exp[self.kind]
            for o in ops:
                s, t = e["w"].get(o, (1.0, 2.0))
                self.w[o] = [1 + 10 * s / t, 2 + 10]
            pri = [l for l in e["admitted"] if l in self.order]
            self.order = pri + [l for l in self.order if l not in pri]
            if arm == "axd-shuffled":
                vals = [self.w[o] for o in ops]
                rng.shuffle(vals)
                self.w = dict(zip(ops, vals))
                self.order = list(reversed(self.order))
        self.queries, self.data, self.events = [], [], []
        self.sweep = 0
        self.model = None

    # ---- proposals
    def rand_vec(self):
        return tuple(self.rng.randint(a, b) for a, b in self.s["ranges"])

    def rand_seq(self):
        return [self.rng.randrange(self.s["alphabet"]) for _ in range(self.s["length"])]

    def propose(self, op):
        r, s = self.rng, self.s
        if not self.queries or op == "uniform":
            return self.rand_vec() if self.kind == "vector" else self.rand_seq()
        base = r.choice(self.queries)
        if self.kind == "vector":
            x = list(base)
            rg = s["ranges"]
            if op == "mut1":
                i = r.randrange(len(x)); x[i] = r.randint(*rg[i])
            elif op == "mut2":
                for i in r.sample(range(len(x)), min(2, len(x))):
                    x[i] = r.randint(*rg[i])
            elif op == "walk":
                i = r.randrange(len(x)); x[i] = min(max(x[i] + r.choice([-1, 1]) * r.choice([1, 1, 2, 4]), rg[i][0]), rg[i][1])
            else:
                o = r.choice(self.queries); x = [x[i] if r.random() < .5 else o[i] for i in range(len(x))]
            return tuple(x)
        x = list(base)
        L, A = s["length"], s["alphabet"]
        if op == "mut1":
            x[r.randrange(L)] = r.randrange(A)
        elif op == "splice":
            o = r.choice(self.queries); c = r.randrange(L); x = x[:c] + list(o[c:])
        elif op == "periodic":
            p = r.randint(2, A); off = r.randrange(A); x = [(off + i % p) % A for i in range(L)]
        else:
            w = r.randint(2, A); x = [r.choice(x[max(0, i - w):i]) if i and r.random() < .7 else r.randrange(A) for i in range(L)]
        return x

    def fixed_next(self):
        self.sweep += 1
        if self.kind == "sequence":
            p = 2 + (self.sweep - 1) % (self.s["alphabet"] - 1)
            off = (self.sweep - 1) // (self.s["alphabet"] - 1)
            return [(off + i % p) % self.s["alphabet"] for i in range(self.s["length"])]
        if not self.queries:
            return self.rand_vec()
        rg = self.s["ranges"]
        base = self.queries[(self.sweep // 16) % len(self.queries)]
        i = (self.sweep // 2) % len(rg)
        x = list(base)
        step = [1, -1, 2, -2, 5, -5, 10, -10][self.sweep % 8]
        x[i] = min(max(x[i] + step, rg[i][0]), rg[i][1])
        return tuple(x)

    # ---- data / features
    def points(self, levels=None):
        levels = self.levels if levels is None else levels
        if self.kind == "vector":
            return [x for x, _ in self.data], [y for _, y in self.data]
        feats = [ft for ft in SEQ_FEATS if feat_level(ft) in levels]
        P, Y = [], []
        for seq, lab in self.data:
            for i in range(len(seq)):
                P.append(seq_features(seq, lab, i, feats)); Y.append(lab[i])
        return P, Y

    def atoms(self, P, levels):
        if self.kind == "vector":
            return [a for a in vector_atoms(P, self.s["ranges"], levels) if a[0] in levels]
        feats = [ft for ft in SEQ_FEATS if feat_level(ft) in levels]
        return seq_atoms(P, feats)

    def fit(self, levels=None, sample=None):
        levels = self.levels if levels is None else levels
        P, Y = self.points(levels)
        if sample is not None:
            P = [P[i] for i in sample]; Y = [Y[i] for i in sample]
        at = self.atoms(P, levels)
        bits = build_bits(P, at)
        yb = sum(1 << i for i, y in enumerate(Y) if y)
        t = grow((1 << len(P)) - 1, bits, yb, 12, range(len(at)))
        return t, at, len(P)

    # ---- expansion by MDL
    def maybe_expand(self):
        if self.arm not in ("axd-fresh", "axd-exp", "axd-shuffled") or not self.order:
            return
        t, at, n = self.fit()
        cur = tree_dl(t, len(at))
        for lvl in list(self.order):
            t2, at2, _ = self.fit(self.levels | {lvl})
            added = len(at2) - len(at)
            new = tree_dl(t2, len(at2)) + 8 + math.log2(max(added, 2))
            if cur - new >= 16:
                self.levels.add(lvl); self.order.remove(lvl)
                self.events.append({"q": len(self.queries), "admit": lvl, "gain_bits": round(cur - new, 1)})
                return
        self.last_dl = (cur, n)

    # ---- committee prediction for a candidate
    def committee_entropy(self, cands, committee):
        scores = []
        for c in cands:
            if self.kind == "vector":
                v = [predict(t, c, at) for t, at in committee]
                p = sum(v) / len(v)
                scores.append(0 if p in (0, 1) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p)))
            else:
                feats = [ft for ft in SEQ_FEATS if feat_level(ft) in self.levels]
                preds = []
                for t, at in committee:
                    lab = []
                    for i in range(len(c)):
                        lab.append(predict(t, seq_features(c, lab, i, feats), at))
                    preds.append(lab)
                h = 0.0
                for i in range(len(c)):
                    p = sum(pr[i] for pr in preds) / len(preds)
                    h += 0 if p in (0, 1) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
                scores.append(h)
        return scores

    def step(self, batch):
        if self.arm == "random":
            xs = [(self.propose("uniform"), "uniform") for _ in range(batch)]
        elif self.arm == "fixed":
            xs = [(self.fixed_next(), "fixed") for _ in range(batch)]
        else:
            committee = []
            if self.data:
                n = len(self.points()[0])
                for _ in range(5):
                    committee.append(self.fit(sample=[self.rng.randrange(n) for _ in range(n)])[:2])
            ops = list(self.w)
            ncand = 64 if self.kind == "vector" else 24
            xs = []
            for _ in range(batch):
                if self.arm in ("qbc", "qbc-L0"):
                    cands = [(self.propose(o), o) for o in (self.rng.choice(ops) for _ in range(ncand))]
                else:
                    wts = [self.w[o][0] / self.w[o][1] for o in ops]
                    cands = [(self.propose(o), o) for o in self.rng.choices(ops, wts, k=ncand)]
                if committee:
                    sc = self.committee_entropy([c for c, _ in cands], committee)
                    best = max(range(len(cands)), key=lambda i: (sc[i], -i))
                else:
                    best = 0
                xs.append(cands[best])
        for x, o in xs:
            y = self.s["f"](x)
            CNT["engine_queries"] += 1
            if self.arm.startswith("axd") and o in self.w and self.model is not None:
                t, at, _ = self.model
                if self.kind == "vector":
                    wrong = predict(t, x, at) != y
                else:
                    feats = [ft for ft in SEQ_FEATS if feat_level(ft) in self.levels]
                    wrong = any(predict(t, seq_features(x, y, i, feats), at) != y[i] for i in range(len(x)))
                self.w[o][0] += 1 if wrong else 0
                self.w[o][1] += 1
            self.queries.append(x)
            self.data.append((x, y))
        self.maybe_expand()
        self.model = self.fit()

    def accuracy(self, evalset):
        t, at, _ = self.model
        if self.kind == "vector":
            return sum(predict(t, x, at) == y for x, y in evalset) / len(evalset)
        feats = [ft for ft in SEQ_FEATS if feat_level(ft) in self.levels]
        ok = n = 0
        for seq, lab in evalset:
            for i in range(len(seq)):
                ok += predict(t, seq_features(seq, lab, i, feats), at) == lab[i]; n += 1
        return ok / n


# ----------------------------------------------------------------------------- evaluation sets (independent generators)
YEARS = sorted(set([0, 1, 2, 3, 4, 100, 200, 300, 400, 1500, 1600, 1700, 1800, 1900, 2000, 2004, 2020, 2021, 2100,
                    2400, 9996, 9997, 9998, 9999, 10000] + random.Random(99).sample(range(5, 9995), 95)))


def evalsets(name, spec):
    r = random.Random(4242)
    if spec["kind"] == "vector":
        uni = [tuple(r.randint(a, b) for a, b in spec["ranges"]) for _ in range(4000)]
        if name == "D1":
            bnd = [(y, m, d) for y in YEARS for m in range(0, 14) for d in (0, 1, 27, 28, 29, 30, 31, 32)]
        elif name == "V1":
            bnd = [(y, w, d) for y in YEARS if 1 <= y <= 9999 for w in (0, 1, 51, 52, 53, 54) for d in (0, 1, 7, 8)]
        else:
            vals = (0, 1, 254, 255, 256, 299)
            bnd = [(a, b, c, d) for a in vals for b in vals for c in vals for d in vals]
        return [(x, spec["f"](x)) for x in uni], [(x, spec["f"](x)) for x in bnd]
    A = spec["alphabet"]
    zipf = [1 / (k + 1) for k in range(A)]
    seqs = [r.choices(range(A), zipf, k=60) for _ in range(200)]
    ev = [(s, spec["f"](s)) for s in seqs]
    return ev, ev


def greg_valid(y, m, d):  # calendar semantics written from the rule (proleptic Gregorian, astronomical years)
    if not 1 <= m <= 12 or d < 1:
        return 0
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    dim = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return int(d <= dim)


def run(name, arm, seed, exp=None, budget=None):
    spec = ENGINES[name]
    rng = random.Random(seed * 1000 + sum(map(ord, name)))
    CNT.clear()
    L = Learner(spec, arm, rng, exp)
    batch = 8 if spec["kind"] == "vector" else 4
    budget = budget or (320 if spec["kind"] == "vector" else 160)
    uni, bnd = evalsets(name, spec)
    curve, t0 = [], time.time()
    while len(L.queries) < budget:
        L.step(batch)
        curve.append((len(L.queries), round(L.accuracy(bnd), 4), round(L.accuracy(uni), 4) if spec["kind"] == "vector" else None))
    q99 = next((q for q, a, _ in curve if a >= 0.99), None)
    t, at, n = L.model
    out = dict(engine=name, arm=arm, seed=seed, q99=q99, final_bnd=curve[-1][1], final_uni=curve[-1][2],
               levels=sorted(L.levels), events=L.events, compute=dict(CNT), wall=round(time.time() - t0, 1),
               tree_nodes=sum(1 for _ in _nodes(t)), atoms_used=sorted({at[i][1] for i in _splits(t)})[:40],
               residual=residual(t), dl_model=round(tree_dl(t, len(at)), 1), n_points=n,
               ops={o: round(v[0] / v[1], 3) for o, v in L.w.items()}, curve=curve)
    if name == "D1":  # semantic gap on years outside the implementation range
        pts = [(y, m, d) for y in (0, 10000) for m in range(1, 13) for d in range(1, 32)]
        out["semantic_gap"] = dict(
            engine_vs_calendar=sum(eng_date(p) == greg_valid(*p) for p in pts) / len(pts),
            model_vs_engine=sum(predict(t, p, at) == eng_date(p) for p in pts) / len(pts),
            model_vs_calendar=sum(predict(t, p, at) == greg_valid(*p) for p in pts) / len(pts))
    out["exp_out"] = {"w": {o: tuple(v) for o, v in L.w.items()}, "admitted": [e["admit"] for e in L.events]}
    return out


def _nodes(t):
    yield t
    if t[0] == "N":
        yield from _nodes(t[2]); yield from _nodes(t[3])


def _splits(t):
    if t[0] == "N":
        yield t[1]; yield from _splits(t[2]); yield from _splits(t[3])


if __name__ == "__main__":
    name, arm, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    budget = int(sys.argv[4]) if len(sys.argv) > 4 else None
    exp = json.loads(open(sys.argv[5]).read()) if len(sys.argv) > 5 else None
    r = run(name, arm, seed, exp, budget)
    print(json.dumps(r))
