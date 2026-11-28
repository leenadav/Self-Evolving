"""Knowledge base: fragment codebook + parameter priors, built by greedy MDL library learning.

A KB is always a *mixture with the base vocabulary B* (A-X-02): every cost has an
escape to the B cost, paid for with a flag, so the code-length penalty of a
useless KB is bounded by the flag bits.
"""
import collections
import math

ESC_W = 0.5          # weight of the escape to B in every mixture (flag = 1 bit)
WMAX_BUCKET = 6
MAX_LIB = 40
MAX_NGRAM = 3
EPS_LOG = 1e-12


def gamma(x):
    """Elias-gamma code length of an integer x >= 1."""
    return 2 * int(math.floor(math.log2(x))) + 1


def tok_base_cost(tok):
    """B cost of a shape token: tag log2 6 + parameter code. Content excluded."""
    k = tok[0]
    if k in ("C", "V"):
        return math.log2(6) + gamma(tok[1])
    if k == "S":
        return math.log2(6) + gamma(tok[1])
    if k == "L":                       # ('L', w, endian)
        return math.log2(6) + gamma(tok[1]) + 1
    if k == "R":                       # ('R', 1): one RANGE position (v4b); lo/hi bytes are costed per position
        return math.log2(6) + gamma(tok[1])
    raise ValueError(tok)


def bucket(i):
    if i < 4:
        return i
    if i < 8:
        return 4
    if i < 16:
        return 5
    return 6


class KB:
    """Empty KB == scratch (B only)."""

    def __init__(self, name="empty"):
        self.name = name
        self.lib = []                    # list of (tokens tuple, lambda bits)
        self.byte_counts = collections.Counter()
        self.kind_counts = collections.defaultdict(collections.Counter)  # bucket -> kind
        self.len_counts = collections.Counter()   # (off, w, endian) -> n
        self.delta_counts = collections.Counter()
        self.n_sources = 0
        self.empty = True

    # ---- costs -------------------------------------------------------
    def byte_cost(self, v):
        if self.empty:
            return 8.0
        tot = sum(self.byte_counts.values())
        p = (self.byte_counts[v] + 0.5) / (tot + 128.0)
        p = (1 - ESC_W) * p + ESC_W / 256.0
        return -math.log2(p)

    def kind_cost(self, kind, i):
        """Cost of a position being of kind C/S/V/L. B pays log2 4 = 2 bits for every kind."""
        if self.empty:
            return 2.0
        c = self.kind_counts[bucket(i)]
        tot = sum(c.values())
        p = (c[kind] + 1.0) / (tot + 4.0)
        p = (1 - ESC_W) * p + ESC_W / 4.0
        return -math.log2(p)

    def len_param_cost(self, off, w, e, delta):
        """Cost of LEN offset and delta (shape token carries w, e)."""
        base_off = gamma(off + 1)
        base_dl = gamma(abs(delta) + 1) + 1
        if self.empty:
            return base_off + base_dl
        tot = sum(self.len_counts.values())
        p = (self.len_counts[(off, w, e)] + 0.1) / (tot + 0.1 * 144)
        p = (1 - ESC_W) * p + ESC_W * 2.0 ** (-base_off)
        dt = sum(self.delta_counts.values())
        q = (self.delta_counts[delta] + 0.1) / (dt + 0.1 * 33)
        q = (1 - ESC_W) * q + ESC_W * 2.0 ** (-base_dl)
        return -math.log2(p) - math.log2(q)

    def shape_cost(self, toks):
        """Min cost of a token sequence under the fragment codebook + B escape (DP)."""
        n = len(toks)
        inline = [tok_base_cost(t) + (0.0 if self.empty else 1.0) for t in toks]
        if self.empty or not self.lib:
            return sum(inline) + gamma(n + 1)
        dp = [0.0] + [float("inf")] * n
        for i in range(1, n + 1):
            best = dp[i - 1] + inline[i - 1]
            for frag, lam in self.lib:
                L = len(frag)
                if L <= i and tuple(toks[i - L:i]) == frag:
                    c = dp[i - L] + lam
                    if c < best:
                        best = c
            dp[i] = best
        return dp[n] + gamma(n + 1)

    def len_order(self, ell):
        """Candidate (off, w, endian) in KB-prior order, then B order."""
        cands = [(o, w, e) for o in range(ell) for w in (1, 2, 4) for e in ("big", "little") if o + w <= ell]
        if self.empty or not self.len_counts:
            return cands
        seen = [c for c in cands if self.len_counts[c] > 0]
        seen.sort(key=lambda c: (-self.len_counts[c], c))
        rest = [c for c in cands if self.len_counts[c] == 0]
        return seen + rest

    def describe(self):
        return {"name": self.name, "n_sources": self.n_sources, "lib_size": len(self.lib),
                "lib": [[list(map(list, f)), round(l, 3)] for f, l in self.lib]}


def _tokens(model):
    toks = []
    for seg in model["segs"]:
        k = seg[0]
        if k == "C":
            toks.append(("C", len(seg[1])))
        elif k == "S":
            toks.append(("S", len(seg[1])))
        elif k == "V":
            toks.append(("V", seg[1]))
        elif k == "L":
            toks.append(("L", seg[1], seg[2]))
    return toks


def build_kb(source_models, name="A1", min_clusters=2):
    """Greedy MDL library learning over source models.

    source_models: list of (family, cluster, model) where model comes from
    learner.learn on all of that family's messages with an EMPTY KB.
    A fragment is accepted only if it is used in >= 2 distinct lineage clusters
    and its net description gain Delta > 0 (design section 1, (m, s)-reusable).
    """
    kb = KB(name)
    kb.n_sources = len(source_models)
    if not source_models:
        return kb
    kb.empty = False
    seqs = []
    clus = []
    for fam, cl, model in source_models:
        seqs.append(_tokens(model))
        clus.append(cl)
        pos = 0
        for seg in model["segs"]:
            k = seg[0]
            if k == "C":
                for b in seg[1]:
                    kb.byte_counts[b] += 1
                for j in range(len(seg[1])):
                    kb.kind_counts[bucket(pos + j)]["C"] += 1
                pos += len(seg[1])
            elif k == "S":
                for b in seg[1]:
                    kb.byte_counts[b] += 1
                kb.kind_counts[bucket(pos)]["S"] += 1
                pos += 1
            elif k == "V":
                for j in range(seg[1]):
                    kb.kind_counts[bucket(pos + j)]["V"] += 1
                pos += seg[1]
            elif k == "L":
                kb.len_counts[(pos, seg[1], seg[2])] += 1
                kb.delta_counts[seg[3]] += 1
                for j in range(seg[1]):
                    kb.kind_counts[bucket(pos + j)]["L"] += 1
                pos += seg[1]
    # ---- greedy library learning over token streams ----
    work = [list(s) for s in seqs]
    lib = []
    for it in range(MAX_LIB):
        total = sum(len(s) for s in work)
        occ = collections.defaultdict(list)       # ngram -> [(seq idx, pos)]
        for si, s in enumerate(work):
            for n in range(1, MAX_NGRAM + 1):
                for p in range(0, len(s) - n + 1):
                    g = tuple(s[p:p + n])
                    if any(t[0] == "F" for t in g):
                        continue
                    occ[g].append((si, p))
        best = None
        for g, lst in occ.items():
            # non-overlapping uses, left to right
            used = []
            last = {}
            for si, p in lst:
                if p >= last.get(si, 0):
                    used.append((si, p))
                    last[si] = p + len(g)
            if len(used) < 2:
                continue
            cl = {clus[si] for si, _ in used}
            if len(cl) < min_clusters:
                continue
            lam = 1.0 - math.log2(len(used) / float(total))
            inline = sum(tok_base_cost(t) + 1.0 for t in g)
            lib_cost = sum(tok_base_cost(t) for t in g) + gamma(len(g))
            delta = len(used) * (inline - lam) - lib_cost
            if delta > 0 and (best is None or delta > best[0] or (delta == best[0] and g < best[1])):
                best = (delta, g, used)
        if best is None:
            break
        _, g, used = best
        sym = ("F", len(lib))
        lib.append(g)
        for si, p in sorted(used, key=lambda x: (x[0], -x[1])):
            s = work[si]
            if tuple(s[p:p + len(g)]) == g:
                s[p:p + len(g)] = [sym]
    total = max(1, sum(len(s) for s in work))
    counts = collections.Counter()
    for s in work:
        for t in s:
            if t[0] == "F":
                counts[t[1]] += 1
    kb.lib = []
    for i, g in enumerate(lib):
        c = max(1, counts[i])
        kb.lib.append((g, 1.0 - math.log2(c / float(total))))
    return kb


def shuffled_kb(kb, rng):
    """A3: same entries and counts, semantics permuted (costs, byte values, buckets)."""
    out = KB("A3-shuffled")
    out.empty = kb.empty
    out.n_sources = kb.n_sources
    lams = [l for _, l in kb.lib]
    rng.shuffle(lams)
    out.lib = [(f, l) for (f, _), l in zip(kb.lib, lams)]
    vals = list(range(256))
    perm = vals[:]
    rng.shuffle(perm)
    for v, c in kb.byte_counts.items():
        out.byte_counts[perm[v]] = c
    bks = list(range(WMAX_BUCKET + 1))
    pb = bks[:]
    rng.shuffle(pb)
    for b, c in kb.kind_counts.items():
        out.kind_counts[pb[b]] = collections.Counter(c)
    offs = list(range(24))
    po = offs[:]
    rng.shuffle(po)
    for (o, w, e), c in kb.len_counts.items():
        out.len_counts[(po[o] if o < 24 else o, w, e)] = c
    ds = list(range(-16, 17))
    pd = ds[:]
    rng.shuffle(pd)
    for d, c in kb.delta_counts.items():
        out.delta_counts[pd[d + 16] if -16 <= d <= 16 else d] = c
    return out
