"""Knowledge base for learner v3: counts of E types and parameter values in certified source models.

Laplace alpha = 1 per factor, always mixed with the uniform prior (weight ESC), so every arm is a mixture
with the uniform prior (A-X-02). A1-expr carries NO byte prior (T-1 section 3); a byte prior exists only in
A7-expr and in the positive controls (as labelled content leaks).
"""
import collections
import math
import random

ESC = 0.5
SUPPORT = {
    "E1.off": list(range(24)), "E1.w": [1, 2, 4], "E1.e": ["big", "little"], "E1.u": [1, 2, 4],
    "E1.anchor": ["end", "start"], "E1.d": list(range(-16, 17)),
    "E3.off": list(range(24)), "E3.d": list(range(-16, 17)),
    "E4.off": list(range(24)), "E4.cw": [1, 2, 4], "E4.e": ["big", "little"], "E4.k": [1, 2, 4, 8], "E4.t": [0, 1, 2, 4],
    "E2.off": list(range(25)), "E2.tw": [1, 2], "E2.lw": [1, 2, 4], "E2.e": ["big", "little"], "E2.whole": [False, True],
}
TYPES = ("E1", "E2", "E3", "E4")
N_TUPLES = 1 + 4 + 16           # all type tuples of length <= 2


def seg_params(seg, d=None):
    k = seg[0]
    if k == "E1":
        p = {"E1.off": None, "E1.w": seg[1], "E1.e": seg[2], "E1.u": seg[3], "E1.anchor": seg[4], "E1.d": seg[5]}
    elif k == "E3":
        p = {"E3.off": None, "E3.d": seg[1]}
    elif k == "E4":
        p = {"E4.off": None, "E4.cw": seg[1], "E4.e": seg[2], "E4.k": seg[3], "E4.t": seg[4]}
    elif k == "E2":
        p = {"E2.off": None, "E2.tw": seg[1], "E2.lw": seg[2], "E2.e": seg[3], "E2.whole": seg[4]}
    else:
        return {}
    return p


class KB3:
    def __init__(self, name="empty"):
        self.name = name
        self.empty = True
        self.counts = collections.defaultdict(collections.Counter)
        self.tuples = collections.Counter()
        self.byte_counts = collections.Counter()   # only A7-expr and the positive controls
        self._order = {}
        self.n_sources = 0

    # ---- costs ---------------------------------------------------------------
    def factor_cost(self, key, value):
        sup = len(SUPPORT[key])
        if self.empty:
            return math.log2(sup)
        c = self.counts[key]
        tot = sum(c.values())
        p = (c[value] + 1.0) / (tot + sup)
        return -math.log2((1 - ESC) * p + ESC / sup)

    def tuple_cost(self, types):
        t = tuple(types)
        if self.empty:
            return math.log2(N_TUPLES)
        tot = sum(self.tuples.values())
        p = (self.tuples[t] + 1.0) / (tot + N_TUPLES)
        return -math.log2((1 - ESC) * p + ESC / N_TUPLES)

    def e_cost(self, segs, offs):
        """Cost of the E part of a template: type-tuple prior plus parameter factors. offs: offsets of the E segments."""
        es = [(s, o) for s, o in zip(segs, offs) if s[0] in TYPES]
        c = self.tuple_cost([s[0] for s, _ in es])
        for s, o in es:
            p = seg_params(s)
            for key in p:
                v = o if key.endswith(".off") else p[key]
                c += self.factor_cost(key, v)
        return c

    def const_cost(self, bs):
        if not self.byte_counts:
            return 8.0 * len(bs)
        tot = sum(self.byte_counts.values())
        c = 0.0
        for b in bs:
            p = (self.byte_counts[b] + 0.5) / (tot + 128.0)
            c += -math.log2((1 - ESC) * p + ESC / 256.0)
        return c

    # ---- search order --------------------------------------------------------
    def order(self, cands):
        """Candidates sorted by KB cost of (type, searchable parameters); ties keep the incoming order."""
        key = id(cands)
        if key in self._order:
            return self._order[key]
        def cost(c):
            t, off = c[0], c[1]
            p = {"E1": lambda: [("E1.off", off), ("E1.w", c[2]), ("E1.e", c[3]), ("E1.u", c[4]), ("E1.anchor", c[5])],
                 "E3": lambda: [("E3.off", off)],
                 "E4": lambda: [("E4.off", off), ("E4.cw", c[2]), ("E4.e", c[3]), ("E4.k", c[4]), ("E4.t", c[5])],
                 "E2": lambda: [("E2.off", off), ("E2.tw", c[2]), ("E2.lw", c[3]), ("E2.e", c[4]), ("E2.whole", c[5])]}[t]()
            return self.tuple_cost([t]) + sum(self.factor_cost(k, v) for k, v in p)
        idx = {c: i for i, c in enumerate(cands)}
        out = sorted(cands, key=lambda c: (cost(c), idx[c])) if not self.empty else list(cands)
        self._order[key] = out
        return out


def build_kb3(source_models, name="A1-expr"):
    kb = KB3(name)
    kb.n_sources = len(source_models)
    if not source_models:
        return kb
    kb.empty = False
    for model in source_models:
        o = 0
        es = []
        offs = []
        for s in model["segs"]:
            if s[0] == "C":
                o += len(s[1])
            elif s[0] == "V":
                o += s[1]
            elif s[0] in TYPES:
                es.append(s)
                offs.append(o)
                p = seg_params(s)
                for key in p:
                    kb.counts[key][o if key.endswith(".off") else p[key]] += 1
                o += s[1] if s[0] == "E1" else 0
        kb.tuples[tuple(s[0] for s in es)] += 1
    return kb


def with_bytes(kb, source_models, randomise=None):
    """Add a byte prior from the CONST bytes of the source models (A7-expr, PC1). randomise: Random -> replace every
    CONST byte by a uniformly random byte first (PC2: content randomised, structure kept)."""
    for model in source_models:
        for s in model["segs"]:
            if s[0] == "C":
                for b in s[1]:
                    kb.byte_counts[randomise.randrange(256) if randomise else b] += 1
    kb.empty = kb.empty and not kb.byte_counts
    return kb


def shuffled(kb, rng):
    """A3-expr: same counts, parameter semantics permuted per factor; type labels permuted."""
    out = KB3("A3-expr")
    out.empty = kb.empty
    out.n_sources = kb.n_sources
    for key, c in kb.counts.items():
        sup = SUPPORT[key]
        perm = sup[:]
        rng.shuffle(perm)
        m = dict(zip(sup, perm))
        for v, n in c.items():
            out.counts[key][m.get(v, v)] = n
    tp = list(TYPES)
    pt = tp[:]
    rng.shuffle(pt)
    tm = dict(zip(tp, pt))
    for t, n in kb.tuples.items():
        out.tuples[tuple(tm[x] for x in t)] = n
    return out


def randomised(kb, rng):
    """A4-expr: random counts with the same totals per factor, mixed with the uniform prior."""
    out = KB3("A4-expr")
    out.empty = kb.empty
    out.n_sources = kb.n_sources
    for key, c in kb.counts.items():
        for _ in range(sum(c.values())):
            out.counts[key][rng.choice(SUPPORT[key])] += 1
    alltup = [()] + [(a,) for a in TYPES] + [(a, b) for a in TYPES for b in TYPES]
    for _ in range(sum(kb.tuples.values())):
        out.tuples[rng.choice(alltup)] += 1
    return out
