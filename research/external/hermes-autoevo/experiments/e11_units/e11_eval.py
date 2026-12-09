#!/usr/bin/env python3
"""E11: unit of cumulative knowledge (Q4). MDL compression of held-out families' E1 acceptance profiles.
Stdlib only, deterministic. See PREREG.md (frozen, commit 51dc748)."""
import json, math, collections, pathlib, random, lzma, sys, os
from multiprocessing import Pool

ROOT = pathlib.Path(__file__).resolve().parents[2]
R = ROOT / "results"
LOG2 = math.log2
NTOK = 258
GRID_B = [0.01, 0.03, 0.1, 0.3, 1.0]
GRID_G = [0.01, 0.1, 1.0]
EM_G = 0.1


def bits(bm):
    return {v for v in range(256) if (int(bm[v // 64]) >> (v % 64)) & 1}


def gamma_bits(d):  # Elias gamma of d+1
    return 2 * int(LOG2(d + 1)) + 1


def lcomb(n, k):
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(2)


def tokenize(acc, b):
    n = len(acc)
    if n == 256:
        return "F", 0.0, b"\x00"
    if n == 1:
        return "C", 0.0, b"\x01"
    m = 0
    for k in range(8):
        if len({(v >> k) & 1 for v in acc}) == 1:
            m |= 1 << k
    if m and n == 2 ** (8 - bin(m).count("1")) and all((v & m) == (b & m) for v in acc):
        return "M%02x" % m, 0.0, bytes([4, m])
    lo, hi = min(acc), max(acc)
    if n == hi - lo + 1:
        return "R", gamma_bits(b - lo) + gamma_bits(hi - b), bytes([2, b - lo, hi - b])
    bm = bytearray(32)
    for v in acc:
        bm[v // 8] |= 1 << (v % 8)
    return "S", 8 + lcomb(255, n - 1), bytes([3]) + bytes(bm)


def bucket(o):
    return 0 if o < 4 else (1 if o < 16 else 2)


def load():
    fx = collections.defaultdict(dict)
    fam = {}
    for line in open(R / "e1_probe.jsonl"):
        r = json.loads(line)
        st, p = r["base"].split("|")[:2]
        acc = set()
        for k, bm in r["outcomes"].items():
            a, q, _ = k.split("|", 2)
            if a == "identified" and q == p:
                acc |= bits(bm)
        fx[r["id"]][r["off"]] = tokenize(acc, r["orig"])
        fam[r["id"]] = r["family"]
    data = collections.defaultdict(list)  # family -> list of (id, tokens, parambits, serial)
    for i in sorted(fx):
        offs = fx[i]
        assert sorted(offs) == list(range(len(offs)))
        toks = [offs[o][0] for o in range(len(offs))]
        pb = sum(offs[o][1] for o in range(len(offs)))
        ser = b"".join(offs[o][2] for o in range(len(offs)))
        data[fam[i]].append((i, toks, pb, ser))
    return data


ALPHA = ["F", "C", "R", "S"] + ["M%02x" % m for m in range(1, 255)]
assert len(ALPHA) == NTOK

# ---------------------------------------------------------------- token-level arms

def a0_cost(toks, beta, run_mix=False):
    cnt = collections.Counter(); n = 0; bitsum = 0.0; prev = None
    for t in toks:
        p = (cnt[t] + beta) / (n + NTOK * beta)
        if run_mix and prev is not None:
            p = 0.5 * p + 0.5 * (1.0 if t == prev else 0.0)
        bitsum -= LOG2(p)
        cnt[t] += 1; n += 1; prev = t
    return bitsum


def u1_fit(seqs, perm=None):
    c = [collections.Counter() for _ in range(3)]
    for toks in seqs:
        for o, t in enumerate(toks):
            c[bucket(o)][perm[t] if perm else t] += 1
    return c


def u1_probs(c, beta):
    out = []
    for b in range(3):
        N = sum(c[b].values())
        out.append((c[b], N, beta))
    return out


def u1_p(model, o, t):
    cnt, N, beta = model[bucket(o)]
    return (cnt[t] + beta) / (N + NTOK * beta)


def u1_cost(toks, model):
    return -sum(LOG2(u1_p(model, o, t)) for o, t in enumerate(toks))

# ---------------------------------------------------------------- segment (lexicon) arms

def mine(seqs_by_fam, holes, runs):
    ng = collections.defaultdict(lambda: [0, set()])
    for f, seqs in seqs_by_fam.items():
        for toks in seqs:
            n = len(toks)
            for L in range(2, 9):
                for i in range(n - L + 1):
                    w = tuple(toks[i:i + L])
                    e = ng[("ng", w)]; e[0] += 1; e[1].add(f)
                    if holes and 3 <= L <= 6:
                        for h in range(1, L - 1):
                            k = ("hole", w[:h] + (None,) + w[h + 1:])
                            e = ng[k]; e[0] += 1; e[1].add(f)
    lex = {k for k, (c, fs) in ng.items() if c >= 5 and len(fs) >= 3}
    if runs:
        tc = collections.Counter(t for seqs in seqs_by_fam.values() for toks in seqs for t in toks)
        lex |= {("run", t) for t, c in tc.items() if c >= 20}
    return lex


class SegModel:
    def __init__(self, lex, u1model):
        self.lex = set(lex)
        self.u1 = u1model
        self.index()
        self.ucnt = None

    def index(self):
        self.ng = collections.defaultdict(set)  # L -> set of tuples
        self.hole = collections.defaultdict(set)  # (L,h) -> set of tuples with None
        self.runs = set()
        for k in self.lex:
            if k[0] == "ng":
                self.ng[len(k[1])].add(k[1])
            elif k[0] == "hole":
                w = k[1]; self.hole[(len(w), w.index(None))].add(w)
            else:
                self.runs.add(k[1])

    def set_counts(self, ucnt, ncnt, gamma):
        self.ucnt, self.ncnt, self.g = ucnt, ncnt, gamma
        self.nunits = NTOK + len(self.lex)
        self.N = [sum(ucnt[b].values()) for b in range(3)]
        self.Nn = sum(ncnt.values())

    def ucost(self, b, u):
        return -LOG2((self.ucnt[b][u] + self.g) / (self.N[b] + self.g * self.nunits))

    def ncost(self, n):
        return -LOG2((self.ncnt[n] + 0.5) / (self.Nn + 0.5 * 63))

    def viterbi(self, toks, initial=False):
        n = len(toks)
        dp = [0.0] + [math.inf] * n
        bk = [None] * (n + 1)
        for i in range(n):
            if dp[i] == math.inf:
                continue
            b = bucket(i)
            cands = [(("tok", toks[i]), 1, 0.0)]
            for L, S in self.ng.items():
                if i + L <= n and tuple(toks[i:i + L]) in S:
                    cands.append((("ng", tuple(toks[i:i + L])), L, 0.0))
            for (L, h), S in self.hole.items():
                if i + L <= n:
                    w = tuple(toks[i:i + L]); k = w[:h] + (None,) + w[h + 1:]
                    if k in S:
                        cands.append((("hole", k), L, -LOG2(u1_p(self.u1, i + h, toks[i + h]))))
            t = toks[i]
            if t in self.runs:
                j = i
                while j < n and toks[j] == t and j - i < 64:
                    j += 1
                for L in range(2, j - i + 1):
                    cands.append((("run", t), L, 0.0 if initial else self.ncost(L)))
            for u, L, extra in cands:
                c = dp[i] + extra + (1.0 if initial else self.ucost(b, u))
                if c < dp[i + L]:
                    dp[i + L] = c; bk[i + L] = (i, u, L)
        segs = []; j = n
        while j > 0:
            i, u, L = bk[j]; segs.append((i, u, L)); j = i
        return dp[n], segs[::-1]


def seg_train(seqs_by_fam, holes, runs, u1model, shuffle_seed=None):
    if shuffle_seed is not None:
        rng = random.Random(shuffle_seed)
        sb = {}
        for f, seqs in seqs_by_fam.items():
            out = []
            for toks in seqs:
                t2 = list(toks)
                for lo, hi in ((0, 4), (4, 16), (16, 64)):
                    seg = t2[lo:hi]; rng.shuffle(seg); t2[lo:hi] = seg
                out.append(t2)
            sb[f] = out
        seqs_by_fam = sb
    lex = mine(seqs_by_fam, holes, runs) if (holes or runs != "only") else set()
    if runs == "only":
        tc = collections.Counter(t for seqs in seqs_by_fam.values() for toks in seqs for t in toks)
        lex = {("run", t) for t, c in tc.items() if c >= 20}
    if not holes:
        lex = {k for k in lex if k[0] != "hole"}
    allseqs = [toks for seqs in seqs_by_fam.values() for toks in seqs]
    m = SegModel(lex, u1model)
    first = True
    for it in range(4):
        ucnt = [collections.Counter() for _ in range(3)]; ncnt = collections.Counter()
        for toks in allseqs:
            _, segs = m.viterbi(toks, initial=first)
            for i, u, L in segs:
                ucnt[bucket(i)][u] += 1
                if u[0] == "run":
                    ncnt[L] += 1
        first = False
        if it == 2:  # prune units used < 2 times
            used = collections.Counter()
            for b in range(3):
                for u, c in ucnt[b].items():
                    used[u] += c
            m.lex = {k for k in m.lex if used[k] >= 2}
            m.index()
        m.set_counts(ucnt, ncnt, EM_G)
    return m


def lexicon_bits(m):
    lb = math.ceil(LOG2(NTOK))
    s = 0
    for k in m.lex:
        if k[0] == "ng":
            s += 3 + len(k[1]) * lb
        elif k[0] == "hole":
            s += 3 + (len(k[1]) - 1) * lb + 3
        else:
            s += 3 + lb + 63 * 10 / max(1, len(m.runs))
    return s + (NTOK + len(m.lex)) * 3 * 10

# ---------------------------------------------------------------- one held-out family

def fit_all(train, perm_seed):
    """train: dict fam -> list of token seqs. Returns dict arm -> (cost fn on toks), lexicon bits."""
    seqs = [t for s in train.values() for t in s]
    out = {}
    c = u1_fit(seqs)
    rng = random.Random(perm_seed)
    shuffled = ALPHA[:]; rng.shuffle(shuffled)
    perm = dict(zip(ALPHA, shuffled))
    cp = u1_fit(seqs, perm)
    out["U1"] = c
    out["W-perm"] = cp
    return out


def cv_pick(train, scorer, grid):
    fams = sorted(train)
    best = None
    for g in grid:
        tot = 0.0
        for k in range(4):
            tr = {f: train[f] for j, f in enumerate(fams) if j % 4 != k}
            te = [t for j, f in enumerate(fams) if j % 4 == k for t in train[f]]
            tot += scorer(tr, te, g)
        if best is None or tot < best[0]:
            best = (tot, g)
    return best[1]


def run_family(args):
    held, data_tokens = args
    train = {f: s for f, s in data_tokens.items() if f != held}
    test = data_tokens[held]
    res = {}
    # A0 / A1 (beta by CV, no use of train data otherwise)
    b0 = cv_pick(train, lambda tr, te, g: sum(a0_cost(t, g) for t in te), GRID_B)
    b1 = cv_pick(train, lambda tr, te, g: sum(a0_cost(t, g, True) for t in te), GRID_B)
    res["A0"] = [a0_cost(t, b0) for t in test]
    res["A1"] = [a0_cost(t, b1, True) for t in test]
    # U1
    def u1s(tr, te, g):
        m = u1_probs(u1_fit([t for s in tr.values() for t in s]), g)
        return sum(u1_cost(t, m) for t in te)
    bu = cv_pick(train, u1s, GRID_B)
    seqs = [t for s in train.values() for t in s]
    U1 = u1_probs(u1_fit(seqs), bu)
    res["U1"] = [u1_cost(t, U1) for t in test]
    # W-perm
    rng = random.Random(20261206)
    sh = ALPHA[:]; rng.shuffle(sh); perm = dict(zip(ALPHA, sh))
    WP = u1_probs(u1_fit(seqs, perm), bu)
    res["W-perm"] = [u1_cost(t, WP) for t in test]
    lexbits = {"U1": NTOK * 3 * 10, "W-perm": NTOK * 3 * 10}
    # segment arms
    specs = {"U2": (False, False, None), "U3": (True, True, None), "W-shuf": (True, True, 7),
             "U3-run": (False, "only", None)}
    for arm, (holes, runs, shuf) in specs.items():
        # gamma by CV (EM at fixed EM_G, re-smoothing only)
        fams = sorted(train)
        folds = []
        for k in range(4):
            tr = {f: train[f] for j, f in enumerate(fams) if j % 4 != k}
            te = [t for j, f in enumerate(fams) if j % 4 == k for t in train[f]]
            u1k = u1_probs(u1_fit([t for s in tr.values() for t in s]), bu)
            folds.append((seg_train(tr, holes, runs, u1k, shuf), te))
        best = None
        for g in GRID_G:
            tot = 0.0
            for m, te in folds:
                m.set_counts(m.ucnt, m.ncnt, g)
                tot += sum(m.viterbi(t)[0] for t in te)
            if best is None or tot < best[0]:
                best = (tot, g)
        m = seg_train(train, holes, runs, U1, shuf)
        m.set_counts(m.ucnt, m.ncnt, best[1])
        costs = []; usage = collections.Counter()
        for t in test:
            c, segs = m.viterbi(t)
            costs.append(c)
            for i, u, L in segs:
                usage[u[0]] += L
        res[arm] = costs
        res[arm + ".usage"] = dict(usage)
        lexbits[arm] = lexicon_bits(m)
        if arm == "U3":
            res["U3.lexsize"] = len(m.lex)
            top = collections.Counter()
            for b in range(3):
                for u, c in m.ucnt[b].items():
                    if u[0] != "tok":
                        top[u] += c
            res["U3.top"] = [[u[0], list(u[1]) if isinstance(u[1], tuple) else u[1], c] for u, c in top.most_common(15)]
    res["lexbits"] = lexbits
    res["hyper"] = {"A0": b0, "A1": b1, "U1": bu}
    return held, res


def main():
    data = load()
    toks = {f: [t for (_, t, _, _) in v] for f, v in data.items()}
    if os.environ.get("E11_SMOKE"):
        import time; t0 = time.time()
        f, r = run_family((os.environ["E11_SMOKE"], toks))
        print(f, {k: (sum(v) if isinstance(v, list) and v and isinstance(v[0], float) else v) for k, v in r.items()},
              "%.1fs" % (time.time() - t0))
        return
    with Pool(int(os.environ.get("E11_PROCS", "3"))) as pool:
        out = dict(pool.map(run_family, [(f, toks) for f in sorted(toks)]))
    summary = {"families": {}, "macro": {}}
    arms = ["A0", "A1", "U1", "U2", "U3", "U3-run", "W-shuf", "W-perm"]
    for f in sorted(data):
        offs = sum(len(t) for (_, t, _, _) in data[f])
        pb = sum(p for (_, _, p, _) in data[f])
        row = {a: sum(out[f][a]) / offs for a in arms}
        row["params_per_off"] = pb / offs
        lz = sum(8 * len(lzma.compress(s, format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA2, "preset": 9}]))
                 for (_, _, _, s) in data[f])
        row["D_total"] = lz / offs
        warm_ser = b"".join(s for (_, _, _, s) in data[f])
        row["D_warm_total"] = 8 * len(lzma.compress(warm_ser, format=lzma.FORMAT_RAW,
                                                    filters=[{"id": lzma.FILTER_LZMA2, "preset": 9}])) / offs
        cat = [t for (_, ts, _, _) in data[f] for t in ts]
        row["A0_warm"] = a0_cost(cat, out[f]["hyper"]["A0"]) / offs
        row["offsets"] = offs; row["fixtures"] = len(data[f])
        row["hyper"] = out[f]["hyper"]
        row["usage"] = {a: out[f].get(a + ".usage") for a in ["U2", "U3", "U3-run", "W-shuf"]}
        row["U3.top"] = out[f].get("U3.top"); row["U3.lexsize"] = out[f].get("U3.lexsize")
        row["lexbits"] = out[f]["lexbits"]
        row["cold_bits_sum"] = {a: sum(out[f][a]) for a in arms}
        summary["families"][f] = row
    F = summary["families"]
    for a in arms + ["params_per_off", "D_total", "D_warm_total", "A0_warm"]:
        summary["macro"][a] = sum(F[f][a] for f in F) / len(F)
    json.dump(summary, open(R / "e11_units.json", "w"), indent=1)
    m = summary["macro"]
    for k, v in m.items():
        print("%-14s %.4f" % (k, v))


if __name__ == "__main__":
    main()
