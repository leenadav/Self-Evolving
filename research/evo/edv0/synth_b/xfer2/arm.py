"""XFER-2 arm, standard library port (NEXTSRC-XFER).

The decision logic of the pinned XFER-2 arm (project files synth_b/xfer2/code/xfer2.py, sha256 e591653f..., arm RULE rev 6
cf27e319) with numpy replaced by plain Python, because research/ CI is standard library only. Same features, weights,
standardisation, IRLS, nested inner LOFO, threshold, S0, S-shift, permutation and null. The equivalence check against the
pinned numpy run is in REUSE.md (the 21 Dec DATA-3 count reproduces).

Nothing here reads files; reuse.py does the I/O. Python 3.9 syntax.
"""
import hashlib
import math
import random

W = 64
NFEAT = 15
CS = (0.01, 0.1, 1.0, 10.0)
FEAT_NAMES = ("a1_len_z", "a2_trunc", "a3_ext", "a4_novel_l", "a5_ham_nn", "a6_edit_nn", "a7_ng2", "a8_ng3", "a9_zrun",
              "a10_frun", "a11_prt", "b1_nov", "b2_nov_const", "b3_nov_closed", "b4_first_nov")
SUBSETS = {"full": tuple(range(15)), "A_only": tuple(range(11)), "B_only": tuple(range(11, 15)), "type_proxies": (8, 9, 10)}


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


# ----------------------------------------------------------------------------------------------------------- distances
def lev(a, b):
    """exact Levenshtein distance"""
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def lev_lt3(a, b):
    """Levenshtein(a, b) < 3, banded (band 2) with early exit"""
    if abs(len(a) - len(b)) > 2:
        return False
    n, m = len(a), len(b)
    inf = 99
    prev = {j: j for j in range(0, min(m, 2) + 1)}
    for i in range(1, n + 1):
        cur = {}
        for j in range(max(0, i - 2), min(m, i + 2) + 1):
            if j == 0:
                v = i
            else:
                v = min(prev.get(j, inf) + 1, cur.get(j - 1, inf) + 1, prev.get(j - 1, inf) + (a[i - 1] != b[j - 1]))
            cur[j] = v
        if min(cur.values()) > 2:
            return False
        prev = cur
    return prev.get(m, inf) < 3


def _run(x, c):
    best = r = 0
    for v in x:
        r = r + 1 if v == c else 0
        best = max(best, r)
    return best


def _prt(x):
    return sum(1 for v in x if 0x20 <= v <= 0x7e) / max(1, len(x))


def _ngrams(x, n):
    x = x[:256]
    return {x[i:i + n] for i in range(len(x) - n + 1)}


def percentile(sorted_vals, q):
    """numpy's default (linear) percentile of an ascending list, q in [0, 100]"""
    n = len(sorted_vals)
    pos = (n - 1) * q / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def feat(x, P):
    """The single feature function (arm RULE §2) for training rows and held-out hits alike. P: non-empty list of bytes."""
    lens = sorted(len(p) for p in P)
    med = percentile(lens, 50)
    q1, q3 = percentile(lens, 25), percentile(lens, 75)
    a1 = max(-8.0, min(8.0, (len(x) - med) / max(1.0, float(q3 - q1))))
    a2 = float(len(x) < lens[0])
    a3 = float(len(x) > lens[-1])
    a4 = float(len(x) not in set(lens))
    hams = []
    for p in P:
        m = min(len(x), len(p))
        hams.append(sum(1 for i in range(m) if x[i] != p[i]) / m if m else 1.0)
    a5 = min(hams)
    x2 = x[:256]
    a6 = min(min(1.0, lev(x2, p[:256]) / max(len(x2), len(p[:256]), 1)) for p in P)
    g2, g3 = _ngrams(x, 2), _ngrams(x, 3)
    s2 = set().union(*(_ngrams(p, 2) for p in P))
    s3 = set().union(*(_ngrams(p, 3) for p in P))
    a7 = (len(g2 - s2) / len(g2)) if g2 else 0.0
    a8 = (len(g3 - s3) / len(g3)) if g3 else 0.0
    a9 = max(-16, min(16, _run(x, 0) - max(_run(p, 0) for p in P)))
    a10 = max(-16, min(16, _run(x, 255) - max(_run(p, 255) for p in P)))
    a11 = _prt(x) - sum(_prt(p) for p in P) / len(P)
    nov = nov_const = 0
    closed = 0.0
    first = None
    for o in range(min(W, len(x))):
        col = [p[o] for p in P if len(p) > o]
        if not col:
            continue
        if x[o] not in col:
            nov += 1
            cnt = {}
            for v in col:
                cnt[v] = cnt.get(v, 0) + 1
            n1 = sum(1 for v in cnt.values() if v == 1)
            closed += 1.0 - n1 / len(col)
            if len(cnt) == 1 and len(col) >= 2:
                nov_const += 1
            if first is None:
                first = o
    b4 = 1.0 if first is None else min(1.0, first / max(1, lens[0]))
    return [float(v) for v in (a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, min(16, nov), nov_const, closed, b4)]


# --------------------------------------------------------------------------------------------------------------- model
def _solve(A, b):
    """Gaussian elimination with partial pivoting; raises ValueError on a singular system"""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-300:
            raise ValueError("singular")
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        for r in range(c + 1, n):
            f = M[r][c] / piv
            if f:
                Mr, Mc = M[r], M[c]
                for k in range(c, n + 1):
                    Mr[k] -= f * Mc[k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][k] * x[k] for k in range(r + 1, n))) / M[r][r]
    return x


def _sigmoid_clip(eta):
    eta = max(-30.0, min(30.0, eta))
    return 1.0 / (1.0 + math.exp(-eta))


def fit_logit(X, y, w, C):
    """weighted L2 logistic regression, IRLS (<= 50 it, tol 1e-8); intercept unpenalised. Returns (beta, converged)."""
    d = len(X[0]) if X else 0
    Z = [[1.0] + list(r) for r in X]
    beta = [0.0] * (d + 1)
    pen = [0.0] + [1.0 / C] * d
    for _ in range(50):
        H = [[0.0] * (d + 1) for _ in range(d + 1)]
        g = [-pen[k] * beta[k] for k in range(d + 1)]
        for zi, yi, wi in zip(Z, y, w):
            mu = _sigmoid_clip(sum(a * b for a, b in zip(zi, beta)))
            s = wi * mu * (1 - mu)
            r = wi * (yi - mu)
            for a in range(d + 1):
                za = zi[a]
                g[a] += r * za
                sa = s * za
                if sa:
                    Ha = H[a]
                    for b in range(a, d + 1):
                        Ha[b] += sa * zi[b]
        for a in range(d + 1):
            H[a][a] += pen[a] + 1e-10
            for b in range(a):
                H[a][b] = H[b][a]
        try:
            step = _solve(H, g)
        except ValueError:
            return beta, False
        beta = [b_ + s_ for b_, s_ in zip(beta, step)]
        if not all(math.isfinite(v) for v in beta):
            return beta, False
        if max(abs(s_) for s_ in step) < 1e-8:
            return beta, True
    return beta, False


def predict(beta, X):
    return [_sigmoid_clip(beta[0] + sum(b * v for b, v in zip(beta[1:], r))) for r in X]


def auc(neg_scores, pos_scores):
    """P(score of a NEG row > score of a POS row), ties 1/2"""
    if not neg_scores or not pos_scores:
        return None
    gt = eq = 0
    for a in neg_scores:
        for b in pos_scores:
            if a > b:
                gt += 1
            elif a == b:
                eq += 1
    return (gt + 0.5 * eq) / (len(neg_scores) * len(pos_scores))


def wquantile(vals, wts, q):
    o = sorted(range(len(vals)), key=lambda i: vals[i])
    tot = sum(wts)
    c = 0.0
    for k, i in enumerate(o):
        c += wts[i]
        if c / tot >= q:
            return vals[i]
    return vals[o[-1]]


def mean(v):
    return sum(v) / len(v)


# ---------------------------------------------------------------------------------------------------------- data model
class Item:
    """A training example. kind: 'real' (a real positive) or 'mut'. y: 1 = NEG (kept-!), 0 = POS."""
    __slots__ = ("x", "fam", "unit", "kind", "y", "seed", "label", "f", "near")

    def __init__(self, x, fam, unit, kind, y, seed=None, label=None):
        self.x, self.fam, self.unit, self.kind, self.y, self.seed, self.label = x, fam, unit, kind, y, seed, label
        self.f, self.near = None, set()


def check_fold(F, train, clusters):
    for it in train:
        if it.fam == F or clusters[it.fam] == clusters[F] or F in it.near:
            raise SystemExit("fold for %s holds a forbidden training item (family %s): refused" % (tok(F), tok(it.fam)))


def inner_train(h, tr, clusters):
    return [it for it in tr if it.fam != h and clusters[it.fam] != clusters[h] and h not in it.near]


def check_inner(F, h, trh, clusters):
    for it in trh:
        if it.fam == h or clusters[it.fam] == clusters[h] or h in it.near:
            raise SystemExit("inner fold %s/%s holds a forbidden item: refused" % (tok(F), tok(h)))


def fold_train(F, items, fams, clusters):
    T = [G for G in fams if G != F and clusters[G] != clusters[F]]
    return T, [it for it in items if it.fam in T and F not in it.near]


def own_y(it):
    return it.y


def perm_y(perm, it):
    return perm.get(id(it), it.y)


def weights(tr, y_of):
    """arm RULE §3.1: each family total 1: NEG 0.5, POS-real 0.25 + POS-mut 0.25 (0.5 to the one present)."""
    by = {}
    for i, it in enumerate(tr):
        d = by.setdefault(it.fam, {"neg": [], "real": [], "mut": []})
        d["neg" if y_of(it) == 1 else ("real" if it.kind == "real" else "mut")].append(i)
    w = [0.0] * len(tr)
    dropped = []
    for G, d in by.items():
        if not d["neg"] or not (d["real"] or d["mut"]):
            dropped.append(G)
            continue
        parts = [("neg", 0.5)] + ([("real", 0.25), ("mut", 0.25)] if d["mut"] and d["real"] else
                                  [("real", 0.5)] if d["real"] else [("mut", 0.5)])
        for k, tot in parts:
            for i in d[k]:
                w[i] = tot / len(d[k])
    return w, dropped


def fit_block(tr, cols, C, y_of):
    w, _ = weights(tr, y_of)
    keep = [i for i in range(len(tr)) if w[i] > 0]
    tr2 = [tr[i] for i in keep]
    w = [w[i] for i in keep]
    X = [[it.f[c] for c in cols] for it in tr2]
    y = [float(y_of(it)) for it in tr2]
    sw = sum(w)
    d = len(cols)
    m = [sum(wi * r[k] for wi, r in zip(w, X)) / sw for k in range(d)]
    sd = [math.sqrt(sum(wi * (r[k] - m[k]) ** 2 for wi, r in zip(w, X)) / sw) for k in range(d)]
    live = [s > 0 for s in sd]
    sd = [s if s > 0 else 1.0 for s in sd]
    Xs = [[(r[k] - m[k]) / sd[k] if live[k] else 0.0 for k in range(d)] for r in X]
    beta, conv = fit_logit(Xs, y, w, C)
    return {"beta": beta, "m": m, "sd": sd, "live": live, "cols": cols, "converged": conv}


def score_block(model, rows_f):
    cols, m, sd, live = model["cols"], model["m"], model["sd"], model["live"]
    Xs = [[(f[c] - m[k]) / sd[k] if live[k] else 0.0 for k, c in enumerate(cols)] for f in rows_f]
    return predict(model["beta"], Xs)


def pipeline(F, items, fams, clusters, cols, y_of):
    """Nested inner LOFO for one outer family F (arm RULE §3)."""
    T, tr = fold_train(F, items, fams, clusters)
    check_fold(F, tr, clusters)
    _, dropped = weights(tr, y_of)
    T = [G for G in T if G not in dropped]
    tr = [it for it in tr if it.fam in T]
    per_c, inner_scores, failed_c = {}, {}, set()
    for C in CS:
        aucs, sc = [], {}
        for h in T:
            trh = inner_train(h, tr, clusters)
            check_inner(F, h, trh, clusters)
            if not trh:
                continue
            mod = fit_block(trh, cols, C, y_of)
            if not mod["converged"]:
                failed_c.add(C)
                break
            hv = [it for it in tr if it.fam == h]
            s = score_block(mod, [it.f for it in hv])
            neg = [v for it, v in zip(hv, s) if y_of(it) == 1]
            posr = [v for it, v in zip(hv, s) if y_of(it) == 0 and it.kind == "real"]
            posm = [v for it, v in zip(hv, s) if y_of(it) == 0 and it.kind == "mut"]
            sc[h] = (neg, posr, posm)
            if len(neg) >= 3 and len(posr) + len(posm) >= 3:
                aucs.append(auc(neg, posr + posm))
        per_c[C] = mean(aucs) if aucs and C not in failed_c else -1.0
        inner_scores[C] = sc
    ok_c = [c for c in CS if c not in failed_c]
    if not ok_c:
        raise SystemExit("IRLS did not converge for any C in fold %s: VOID" % tok(F))
    cbest = max(ok_c, key=lambda c: (per_c[c], -c))
    sc = inner_scores[cbest]
    vals, wts = [], []
    for h, (neg, posr, posm) in sc.items():
        for v in posr:
            vals.append(v)
            wts.append(1.0 / len(posr))
    t = wquantile(vals, wts, 0.95) if vals else 1.0
    s0_mut = [auc(n, pm) for n, pr, pm in sc.values() if len(n) >= 3 and len(pm) >= 3]
    s0_real = [auc(n, pr) for n, pr, pm in sc.values() if len(n) >= 3 and len(pr) >= 3]
    if not tr:
        raise SystemExit("fold %s has no training rows: refused" % tok(F))
    final = fit_block(tr, cols, cbest, y_of)
    if not final["converged"]:
        raise SystemExit("IRLS did not converge for the final fit of fold %s: VOID" % tok(F))
    return {"model": final, "C": cbest, "t": t, "inner_auc_by_C": per_c,
            "s0_neg_vs_posmut": mean(s0_mut) if s0_mut else None,
            "s0_neg_vs_posreal": mean(s0_real) if s0_real else None,
            "train_min": [min(it.f[k] for it in tr) for k in range(NFEAT)],
            "train_max": [max(it.f[k] for it in tr) for k in range(NFEAT)],
            "T": [tok(G) for G in T], "dropped_fams": [tok(G) for G in dropped], "n_train": len(tr),
            "n_neg": sum(1 for it in tr if y_of(it) == 1), "failed_C": sorted(failed_c),
            "inner_families": {"C_mean": sum(1 for n, pr, pm in sc.values() if len(n) >= 3 and len(pr) + len(pm) >= 3),
                               "S0_i": len(s0_mut), "S0_ii": len(s0_real)}}


def permuted_labels(items, seed):
    """within each family (sorted tokens), permute NEG/POS-mut labels among its mutants (sorted by label); POS-real kept"""
    rng = random.Random(seed)
    out = {}
    for G in sorted({it.fam for it in items}, key=tok):
        muts = sorted([it for it in items if it.fam == G and it.kind == "mut"], key=lambda it: it.label)
        ys = [it.y for it in muts]
        rng.shuffle(ys)
        for it, y in zip(muts, ys):
            out[id(it)] = y
    return out


def mark_near(items, fam_rows, fam_units):
    for it in items:
        for F, rows in fam_rows.items():
            if it.unit in fam_units[F] or any(lev_lt3(it.x, r) or (it.seed is not None and lev_lt3(it.seed, r))
                                               for r in rows):
                it.near.add(F)


def veto_set(fams, clusters, items, hits, cols, y_of):
    """per outer F: pipeline + veto on F's hits (hits: list of dicts with F, f). Returns (vetoed hit indices, info)."""
    vet, info = set(), {}
    for F in fams:
        r = pipeline(F, items, fams, clusters, cols, y_of)
        hs = [j for j, h in enumerate(hits) if h["F"] == F]
        per_feat = [0] * NFEAT
        outside = nv = 0
        if hs:
            s = score_block(r["model"], [hits[j]["f"] for j in hs])
            for j, v in zip(hs, s):
                if v > r["t"]:
                    vet.add(j)
                    nv += 1
                oo = [hits[j]["f"][k] < r["train_min"][k] or hits[j]["f"][k] > r["train_max"][k] for k in range(NFEAT)]
                outside += any(oo)
                for k in range(NFEAT):
                    per_feat[k] += oo[k]
        info[tok(F)] = {"C": r["C"], "t": r["t"], "s0_neg_vs_posmut": r["s0_neg_vs_posmut"],
                        "s0_neg_vs_posreal": r["s0_neg_vs_posreal"], "inner_auc_by_C": r["inner_auc_by_C"],
                        "T": r["T"], "dropped_fams": r["dropped_fams"], "n_train": r["n_train"], "n_neg": r["n_neg"],
                        "hits": len(hs), "vetoes": nv, "outside_range": outside, "outside_by_feature": per_feat,
                        "failed_C": r["failed_C"], "inner_families": r["inner_families"],
                        "excluded_near_F": sum(1 for it in items if F in it.near and it.fam != F)}
    return vet, info


def mean_s0(info, key):
    v = [x[key] for x in info.values() if x[key] is not None]
    return mean(v) if v else None


def count(fams, clusters, items, hits):
    """DATA-3 §5 step 1, label-free w.r.t. held-out hits: S0, S-shift, opportunity, decision."""
    vet, info = veto_set(fams, clusters, items, hits, SUBSETS["full"], own_y)
    s0m, s0r = mean_s0(info, "s0_neg_vs_posmut"), mean_s0(info, "s0_neg_vs_posreal")
    nh = len(hits)
    out_share = sum(x["outside_range"] for x in info.values()) / max(1, nh)
    obf = [sum(x["outside_by_feature"][q] for x in info.values()) / max(1, nh) for q in range(NFEAT)]
    opp = len(vet)
    decision = ("NOT EXERCISED (no transferable signal)" if s0m is None or s0r is None or s0m < 0.70 or s0r < 0.70 else
                "NOT EXERCISED (shift)" if out_share > 0.50 else
                "NOT EXERCISED" if opp < 6 else "NOT EXERCISED (too broad)" if opp > 27 else "RUN")
    return {"S0_neg_vs_posmut": s0m, "S0_neg_vs_posreal": s0r, "S_shift_outside_share": out_share,
            "S_shift_outside_share_by_feature": dict(zip(FEAT_NAMES, obf)),
            "S0_per_outer_fold": {t: (x["s0_neg_vs_posmut"], x["s0_neg_vs_posreal"]) for t, x in info.items()},
            "opportunity_vetoes_any_label": opp, "vetoes_by_family": {t: x["vetoes"] for t, x in info.items()},
            "hits": nh, "decision": decision, "per_family": info}


def synthetic(seed=5, nfam=5, noise=0.0):
    """A fixed-seed synthetic task (no project data): families, clusters, items, hits. noise: probability that a mutant
    is generated with the other class's edit (so AUCs fall below 1). Used by the tests."""
    rng = random.Random(seed)
    fams = ["fam%s" % chr(65 + i) for i in range(nfam)]
    clusters = {G: i for i, G in enumerate(fams)}
    clusters[fams[-1]] = clusters[fams[-2]]
    items, hits = [], []
    for gi, G in enumerate(fams):
        base = bytes([gi + 1] * 3) + bytes(rng.randrange(256) for _ in range(5))
        pos = [base[:5] + bytes([rng.randrange(256)]) + base[6:] for _ in range(8)]
        for u, p in enumerate(pos):
            items.append(Item(p, G, "%s-u%d" % (G, u), "real", 0, label="r%s%d" % (G, u)))
            bad = p + b"\xff\xff\xff"
            ok = p[:6] + bytes([rng.randrange(256)]) + p[7:]
            if rng.random() < noise:
                bad, ok = ok, bad
            items.append(Item(bad, G, "%s-u%d" % (G, u), "mut", 1, seed=p, label="n%s%d" % (G, u)))
            items.append(Item(ok, G, "%s-u%d" % (G, u), "mut", 0, seed=p, label="v%s%d" % (G, u)))
        for k in range(4):
            x = pos[k][:5] + bytes([rng.randrange(256)]) + pos[k][6:]
            hits.append({"F": G, "k": k, "x": x + (b"\xff\xff\xff" if k == 3 else b""), "P": pos})
    for it in items:
        P = [o.x for o in items if o.fam == it.fam and o.kind == "real" and o.unit != it.unit]
        it.f = feat(it.x, P)
    for h in hits:
        h["f"] = feat(h["x"], h["P"])
    fam_rows = {G: [it.x for it in items if it.fam == G and it.kind == "real"] for G in fams}
    fam_units = {G: {it.unit for it in items if it.fam == G} for G in fams}
    mark_near(items, fam_rows, fam_units)
    return fams, clusters, items, hits
