#!/usr/bin/env python3
"""E9: structure-relative grammars. Offline. See PREREG.md (frozen, commit 3e13c3c).
usage: e9_eval.py            -> results/e9_eval.json
"""
import json, random, collections, pathlib, sys, hashlib, time, os

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e1_probe"))
sys.path.insert(0, str(HERE.parents[1] / "e8_nested"))
import analyze as A  # noqa: E402
from e8_eval import load_phase1, fit_relation, rel_ok, features  # noqa: E402
from summarize import ber_lengths  # noqa: E402

R = A.R
MAXO = 64
SEED = 20261203
LSUB = {"bacnet", "dns", "kerberos", "lifx-lan", "llmnr", "mdns", "snmp"}


def hseed(*a):
    return int(hashlib.sha256(repr(a).encode()).hexdigest()[:12], 16)


# ---------------------------------------------------------------- structure
def build_tree(s, Ls):
    """Return (root children, set of length offsets kept). Elements: [first, last, kind, end, children]."""
    root = []
    stack = []  # (end, children list)
    kept = set()
    used = set()
    for o in sorted(Ls):
        if o in used or o >= len(s):
            continue
        if o + 1 in Ls and o + 1 < len(s):
            lp = [o, o + 1]; v = s[o] << 8 | s[o + 1]
        else:
            lp = [o]; v = s[o]
        last = lp[-1]
        if last + 1 + v <= len(s):
            kind, end = "rel", last + 1 + v
        elif last < v <= len(s):
            kind, end = "abs", v
        else:
            continue
        while stack and stack[-1][0] <= o:
            stack.pop()
        if stack and end > stack[-1][0]:
            continue  # crossing
        el = [o, last, kind, end, []]
        (stack[-1][1] if stack else root).append(el)
        stack.append((end, el[4]))
        used.update(lp); kept.update(lp)
    return root, kept


def map_x(x, tree):
    """x offset -> s offset (only s offsets < MAXO), set of x offsets mapped to s length bytes; None on failure."""
    children, _ = tree
    m, lx = {}, set()

    def walk(ch, si, se, xi, xe):
        c = 0
        while si < se and si < MAXO:
            if xi >= xe:
                return True
            if c < len(ch) and ch[c][0] == si:
                first, last, kind, end, sub = ch[c]; c += 1
                n = last - first + 1
                if xi + n > xe:
                    return False
                for t in range(n):
                    m[xi + t] = first + t; lx.add(xi + t)
                xv = x[xi] if n == 1 else (x[xi] << 8 | x[xi + 1])
                xl = xi + n - 1
                xend = xl + 1 + xv if kind == "rel" else xv
                if xend > xe or xend <= xl:
                    return False
                if not walk(sub, last + 1, end, xl + 1, xend):
                    return False
                si, xi = end, xend
            else:
                m[xi] = si; si += 1; xi += 1
        return True

    if not walk(children, 0, 10 ** 9, 0, len(x)):
        return None
    # compact: byte per x offset; 255 = unmapped, bit 0x80 = length byte, low 7 bits = s offset (< 64)
    arr = bytearray(b"\xff") * len(x)
    for xo, so in m.items():
        arr[xo] = so | (0x80 if xo in lx else 0)
    return bytes(arr)


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    rng = random.Random(SEED)
    fam, _, lens, _ = A.load()
    P = A.payloads()
    ph1 = load_phase1(R / "e8_guided.jsonl", "guided")
    fams = [f for f in fam if len(fam[f]) >= 4]
    fam_of = {i: f for f in fam for i in fam[f]}
    k = 3
    rnd = [bytes(rng.randrange(256) for _ in range(rng.choice([8, 20, 32, 48, 64, 100, 200]))) for _ in range(2000)]

    def acc(i, o):
        return fam[fam_of[i]][i].get(o)

    def singles(i):
        return sorted(o for o, a in fam[fam_of[i]][i].items() if len(a) == 1)

    AM = {}

    def amask(i, o):
        key = (i, o)
        if key not in AM:
            a = acc(i, o)
            AM[key] = None if a is None or len(a) == 256 else sum(1 << v for v in a)
        return AM[key]

    # near-miss negatives: host-verified single-byte rejects of the held-out x
    NM = {}
    for f in fams:
        for i in sorted(fam[f]):
            x = P[i]; r = random.Random(hseed("nm", i))
            cand = [o for o in range(min(MAXO, len(x))) if acc(i, o) is not None and len(acc(i, o)) < 256]
            out = []
            for o in r.sample(cand, min(8, len(cand))):
                comp = [v for v in range(256) if v not in acc(i, o)]
                y = bytearray(x); y[o] = r.choice(comp); out.append(bytes(y))
            NM[i] = out

    # transfer table with k=1 features (per single fixture), label = own Phase-1 length
    tab = {}
    for f in fams:
        cnt = collections.defaultdict(lambda: [0, 0])
        for i in fam[f]:
            s = [P[i]]
            for o in singles(i):
                if o >= len(P[i]):
                    continue
                c = cnt[features(s, o)]; c[0] += o in ph1.get(i, (set(), {}))[0]; c[1] += 1
        tab[f] = cnt

    def T_for(f):
        T = collections.defaultdict(lambda: [0, 0])
        for g, cnt in tab.items():
            if g != f:
                for b, (a, n) in cnt.items():
                    T[b][0] += a; T[b][1] += n
        return T
    Tcache = {f: T_for(f) for f in fams}

    def Ls(arm, i):
        s = P[i]; own = ph1.get(i, (set(), {}))[0]
        if arm == "S-active":
            return set(own)
        if arm == "S-empty":
            return set()
        if arm == "S-shuffled":
            sg = singles(i); r = random.Random(hseed("sh", i))
            return set(r.sample(sg, min(len(own), len(sg))))
        if arm == "S-c+1":
            return {o + 1 for o in own if o + 1 < len(s)}
        if arm == "S-generic":
            return {o for o in singles(i) if o < len(s) and o + 1 + s[o] <= len(s)}
        if arm == "S-transfer":
            T = Tcache[fam_of[i]]; out = set()
            for o in singles(i):
                if o < len(s):
                    a, n = T.get(features([s], o), (0, 0))
                    if (a + 0.5) / (n + 1) > 0.5:
                        out.add(o)
            return out
        if arm == "S-truth":  # exploratory (post-hoc): BER ground truth on kerberos/snmp, Phase-1 elsewhere
            if fam_of[i] in ("kerberos", "snmp"):
                t = ber_lengths(s)
                if t is not None:
                    t = {o for o in t if o < MAXO}
                    t |= {o - 1 for o in t if o >= 2 and s[o - 2] == 0x82}
                    return t
            return set(own)
        raise ValueError(arm)

    SARMS = ["S-empty", "S-active", "S-shuffled", "S-c+1", "S-generic", "S-transfer"]
    EXTRA = [a for a in os.environ.get("E9_EXTRA", "").split(",") if a]
    SARMS += EXTRA
    trees = {}

    def tree(arm, i):
        key = (arm, i)
        if key not in trees:
            trees[key] = build_tree(P[i], Ls(arm, i))
        return trees[key]
    mcache = {}

    def mp(arm, xkey, x, i):
        key = (arm, xkey, i)
        if key not in mcache:
            mcache[key] = map_x(x, tree(arm, i))
        return mcache[key]

    def s_accept(arm, s_ids, xkey, x):
        if len(x) < 4:
            return False
        maps = []
        for i in s_ids:
            r = mp(arm, xkey, x, i)
            if r is None:
                return False
            maps.append(r)
        for o in range(len(x)):
            if any(m[o] != 255 and m[o] & 0x80 for m in maps):
                continue
            u = 0; full = False
            for m, i in zip(maps, s_ids):
                so = m[o]
                if so == 255:
                    break
                a = amask(i, so)
                if a is None:
                    full = True
                    continue
                u |= a
            else:
                if not full and not (u >> x[o]) & 1:
                    return False
                continue
        return True

    GATE = os.environ.get("E9_GATE") == "1"
    names = ["B0 seen-values", "B1 positional union", "B2 E4c relational-keep"] + SARMS + (["S-gated"] if GATE else [])
    agg = {sub: {nm: [0] * 8 for nm in names} for sub in ("all", "L", "nonL")}
    perfam = {nm: collections.defaultdict(lambda: [0, 0]) for nm in names}
    mismatch = 0
    stats = collections.Counter()
    for f in fams:
        ids = list(fam[f])
        negs = [(("n", i), P[i]) for g in fams if g != f for i in fam[g]]
        negs += [(("n", i), P[i]) for g in fam if g not in fams for i in fam[g]]
        rk = [(("r", j), x) for j, x in enumerate(rnd)]
        for rep in range(20):
            s_ids = rng.sample(ids, k)
            s = [P[i] for i in s_ids]
            L = min(lens[i] for i in s_ids)
            accs = {}
            for o in range(min(L, MAXO)):
                a = set()
                for i in s_ids:
                    a |= fam[f][i][o]
                if len(a) < 256:
                    accs[o] = a
            single = {o: all(len(fam[f][i][o]) == 1 for i in s_ids) for o in accs}
            sing = [o for o, v in single.items() if v]
            e4c = {}
            for o in sing:
                r = fit_relation(s, o, [], True)
                if r and r[0] == "root":
                    e4c[o] = r
            seen = [{p[o] for p in s} for o in range(min(L, MAXO))]
            for arm in SARMS:
                stats[arm + " kept_lengths"] += sum(len(tree(arm, i)[1]) for i in s_ids)
            rules = {
                "B0 seen-values": lambda xk, x: len(x) >= 4 and all(x[o] in seen[o] for o in range(min(len(seen), len(x)))),
                "B1 positional union": lambda xk, x: len(x) >= 4 and all(x[o] in a for o, a in accs.items() if o < len(x)),
                "B2 E4c relational-keep": lambda xk, x: (len(x) >= 4 and all(x[o] in a for o, a in accs.items() if o < len(x) and o not in e4c)
                                                        and all(rel_ok(x, o, r) for o, r in e4c.items())),
            }
            for arm in SARMS:
                rules[arm] = (lambda a_: (lambda xk, x: s_accept(a_, s_ids, xk, x)))(arm)
            if GATE:  # exploratory: use S-active only if every sample maps onto every other sample's tree
                g_ok = all(mp("S-active", ("p", a), P[a], b) is not None for a in s_ids for b in s_ids if a != b)
                stats["gate_open"] += g_ok; stats["gate_draws"] += 1
                rules["S-gated"] = rules["S-active"] if g_ok else rules["B1 positional union"]
            held = [i for i in ids if i not in s_ids]
            pos = [(("p", i), P[i]) for i in held]
            nm_ = [(("nm", i, t), y) for i in held for t, y in enumerate(NM[i])]
            sub = "L" if f in LSUB else "nonL"
            for nm, rl in rules.items():
                rp = [rl(xk, x) for xk, x in pos]
                vals = [sum(rp), len(rp), sum(rl(xk, x) for xk, x in negs), len(negs),
                        sum(rl(xk, x) for xk, x in rk), len(rk), sum(rl(xk, x) for xk, x in nm_), len(nm_)]
                for sb in ("all", sub):
                    g = agg[sb][nm]
                    for t in range(8):
                        g[t] += vals[t]
                perfam[nm][f][0] += vals[0]; perfam[nm][f][1] += vals[1]
                if nm == "S-empty":
                    rb = [rules["B1 positional union"](xk, x) for xk, x in pos + negs + nm_]
                    re_ = rp + [rl(xk, x) for xk, x in negs + nm_]
                    mismatch += sum(a != b for a, b in zip(rb, re_))
        print(f, round(time.time() - t0, 1), "s", flush=True)

    def fmt(g):
        return {"recall": round(g[0] / max(1, g[1]), 4), "fpr_fam": round(g[2] / max(1, g[3]), 5),
                "fpr_rnd": round(g[4] / max(1, g[5]), 5), "fpr_nearmiss": round(g[6] / max(1, g[7]), 4),
                "n_pos": g[1], "n_nm": g[7]}
    out = {"seed": SEED, "k": k, "L_subset": sorted(LSUB), "sanity_S_empty_vs_B1_mismatches": mismatch,
           "stats": dict(stats), "elapsed_s": round(time.time() - t0, 1),
           "arms": {sb: {nm: fmt(g) for nm, g in d.items()} for sb, d in agg.items()},
           "per_family_recall": {nm: {f: round(a / b, 3) for f, (a, b) in d.items()} for nm, d in perfam.items()}}
    if EXTRA:
        diag = {}
        for f in sorted(LSUB):
            ids = sorted(fam[f])
            for arm in ["S-empty", "S-active"] + EXTRA:
                fail = ok1 = n = 0
                for xi in ids:
                    for si in ids:
                        if xi == si:
                            continue
                        n += 1
                        if mp(arm, ("p", xi), P[xi], si) is None:
                            fail += 1
                        elif s_accept(arm, [si], ("p", xi), P[xi]):
                            ok1 += 1
                diag.setdefault(f, {})[arm] = {"pair_map_fail": round(fail / n, 3), "pair_accept": round(ok1 / n, 3)}
        out["pairwise_diag"] = diag
        print(json.dumps(diag, indent=1))
        json.dump(out, open(R / "e9_eval_extra.json", "w"), indent=1)
        return
    json.dump(out, open(R / "e9_eval.json", "w"), indent=1)
    print(json.dumps(out["arms"], indent=1))
    print("sanity mismatches", mismatch, "stats", dict(stats))


if __name__ == "__main__":
    main()
