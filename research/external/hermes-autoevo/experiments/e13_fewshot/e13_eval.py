#!/usr/bin/env python3
"""E13: few-shot (k=3) acceptance prediction with E11/E12 knowledge. See PREREG.md (frozen, commit 4ec0d01).
Offline (E1 probes only). Deterministic. usage: e13_eval.py  -> results/e13_fewshot.json
"""
import json, random, collections, pathlib, sys, hashlib, time, lzma, math, os
from multiprocessing import Pool
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e1_probe"))
sys.path.insert(0, str(HERE.parents[1] / "e12_valuesets"))
import analyze as A  # noqa: E402
import e12_eval as E12  # noqa: E402

R = A.R
MAXO = 64
SEED = 20261208
K = 3
DRAWS = 20
HAND = "#hand"
LZF = [{"id": lzma.FILTER_LZMA2, "preset": 6, "dict_size": 1 << 16}]
VB_ = np.arange(256)


def hseed(*a):
    return int(hashlib.sha256(repr(a).encode()).hexdigest()[:12], 16)


def mk(vals):
    m = 0
    for v in vals:
        m |= 1 << v
    return m


def m2arr(m):
    return np.array([(m >> v) & 1 for v in range(256)], dtype=bool)


def bucket(o):
    return 0 if o < 4 else (1 if o < 16 else 2)


def vbin(n):
    if n is None:
        return 5
    return 0 if n <= 4 else 1 if n <= 16 else 2 if n <= 64 else 3 if n <= 128 else 4


# ---------------------------------------------------------------- data (module level, shared by fork)
FAM, _, LENS, _ = A.load()
P = A.payloads()
FAMS = sorted(f for f in FAM if len(FAM[f]) >= 4)
ALLF = sorted(FAM)
FAM_OF = {i: f for f in FAM for i in FAM[f]}
rng0 = random.Random(SEED)
RND = [bytes(rng0.randrange(256) for _ in range(rng0.choice([8, 20, 32, 48, 64, 100, 200]))) for _ in range(2000)]
PERM = list(range(256)); random.Random(12).shuffle(PERM)


def acc(i, o):
    return FAM[FAM_OF[i]][i].get(o)


NM = {}
for f in FAMS:
    for i in sorted(FAM[f]):
        x = P[i]; r = random.Random(hseed("nm", i))
        cand = [o for o in range(min(MAXO, len(x))) if acc(i, o) is not None and len(acc(i, o)) < 256]
        out = []
        for o in r.sample(cand, min(8, len(cand))):
            comp = [v for v in range(256) if v not in acc(i, o)]
            y = bytearray(x); y[o] = r.choice(comp); out.append(bytes(y))
        NM[i] = out

# vocabulary: exact acceptance sets (2..255 values) -> set of families where they occur; plus hand classes
VOC = collections.defaultdict(set)
for f in ALLF:
    for i in FAM[f]:
        for o, a in FAM[f][i].items():
            if 2 <= len(a) <= 255:
                VOC[mk(a)].add(f)
for m in E12.hand_vocab():
    if 0 < bin(m).count("1") < 256:
        VOC[m].add(HAND)


def perm_mask(m):
    return mk(PERM[v] for v in range(256) if (m >> v) & 1)


VOCP = collections.defaultdict(set)
for m, fs in VOC.items():
    VOCP[perm_mask(m)] |= fs
VLIST = sorted(VOC, key=lambda m: (bin(m).count("1"), m))
VLISTP = sorted(VOCP, key=lambda m: (bin(m).count("1"), m))
VSZ = np.array([bin(m).count("1") for m in VLIST] + [0])
VSZP = np.array([bin(m).count("1") for m in VLISTP] + [0])
VBOOL = np.stack([m2arr(m) for m in VLIST] + [np.zeros(256, bool)])   # last row = none
VBOOLP = np.stack([m2arr(m) for m in VLISTP] + [np.zeros(256, bool)])
VFAM = [VOC[m] for m in VLIST]
VFAMP = [VOCP[m] for m in VLISTP]
SUPC = {}


def supersets(s, perm=False):
    """indices of strict supersets of mask s in the vocabulary, ascending size."""
    key = (s, perm)
    if key not in SUPC:
        L = VLISTP if perm else VLIST
        SUPC[key] = [j for j, m in enumerate(L) if (m & s) == s and m != s]
    return SUPC[key]


def pick(sup, vfam, allowed_excl=None, allowed_only=None):
    for j in sup:
        fs = vfam[j]
        if allowed_only is not None:
            if fs & allowed_only:
                return j
        elif fs - allowed_excl:
            return j
    return -1


# ---------------------------------------------------------------- per-draw offset features
def draw_feats(s_payloads):
    """per offset: S mask, seen arr, nS, cm-match arr, C arr."""
    L = min(len(p) for p in s_payloads)
    n = min(L, MAXO)
    S = [{p[o] for p in s_payloads} for o in range(n)]
    out = []
    for o in range(n):
        so = S[o]; s0 = next(iter(so))
        cm = 0xFF
        for v in so:
            cm &= ~(v ^ s0) & 0xFF
        seen = np.zeros(256, bool); seen[list(so)] = True
        cb = ((VB_ ^ s0) & cm) == 0
        C = set()
        for o2 in range(max(0, o - 4), min(n, o + 5)):
            if o2 != o and len(S[o2]) >= 2:
                C |= S[o2]
        Ca = np.zeros(256, bool)
        if C:
            Ca[list(C)] = True
        out.append({"mask": mk(so), "seen": seen, "nS": min(len(so), 3), "cb": cb, "C": Ca, "b": bucket(o)})
    return out


def base_idx(ft):
    """K-types cell (36) for all v."""
    return ((ft["b"] * 3 + (ft["nS"] - 1)) * 2 + ft["seen"].astype(int)) * 2 + ft["cb"].astype(int)


def full_idx(ft, j, vbool, vsz):
    inV = vbool[j]
    vb = vbin(None if j < 0 else int(vsz[j]))
    return ((base_idx(ft) * 2 + inV.astype(int)) * 6 + vb) * 2 + ft["C"].astype(int)


NT, NF = 36, 36 * 2 * 6 * 2

# training simulation per family g (fixed draws, seeded by g only)
TRAIN = {}
for g in FAMS:
    r = random.Random(hseed("tr", g)); ids = sorted(FAM[g]); rows = []
    for _ in range(DRAWS):
        q = r.sample(ids, K + 1); s_ids, y = q[:K], q[K]
        n0 = min(LENS[y], MAXO)
        fts = draw_feats([P[i] for i in s_ids])
        for o, ft in enumerate(fts):
            if o >= n0:
                break
            a = acc(y, o)
            lab = np.zeros(256, bool); lab[list(a)] = True
            labp = np.zeros(256, bool); labp[[PERM[v] for v in a]] = True
            rows.append((ft, lab, labp, supersets(ft["mask"]), supersets(ft["mask"], True)))
    TRAIN[g] = rows


def table(train_fams, mode, excl_for):
    """mode: types | full | perm | fam:<src>. Returns q per cell."""
    n = NT if mode == "types" else NF
    a = np.zeros(n); c = np.zeros(n)
    for g in train_fams:
        for ft, lab, labp, sup, supp in TRAIN[g]:
            if mode == "types":
                idx = base_idx(ft); lb = lab
            elif mode == "perm":
                j = pick(supp, VFAMP, allowed_excl=excl_for(g)); idx = full_idx(ft, j, VBOOLP, VSZP); lb = labp
            elif mode.startswith("fam:"):
                j = pick(sup, VFAM, allowed_only={HAND}); idx = full_idx(ft, j, VBOOL, VSZ); lb = lab
            else:
                j = pick(sup, VFAM, allowed_excl=excl_for(g)); idx = full_idx(ft, j, VBOOL, VSZ); lb = lab
            a += np.bincount(idx, weights=lb, minlength=n); c += np.bincount(idx, minlength=n)
    return np.maximum((a + 1) / (c + 2), 0.001), c


# ---------------------------------------------------------------- item matrices
def mat(xs):
    X = np.zeros((len(xs), MAXO), np.int64); Ln = np.zeros(len(xs), np.int64)
    for t, x in enumerate(xs):
        b = x[:MAXO]; X[t, :len(b)] = list(b); Ln[t] = len(x)
    return X, Ln


def scores(logq, n, X, Ln):
    lim = np.minimum(Ln, n)
    M = np.arange(MAXO)[None, :] < lim[:, None]
    v = logq[np.arange(MAXO)[None, :], X] * M
    s = v.sum(1)
    s[Ln < 4] = np.inf
    return s


def lz(b):
    return len(lzma.compress(b, format=lzma.FORMAT_RAW, filters=LZF))


ARMS = ["B0", "D-lzma", "G", "H", "K-types", "K-full", "W-perm", "W-fam", "U"]


def run_family(f):
    t0 = time.time()
    rng = random.Random(hseed("draw", f))
    train = [g for g in FAMS if g != f]
    Tt, _ = table(train, "types", None)
    Tf, cf = table(train, "full", lambda g: {f, g})
    Tp, _ = table(train, "perm", lambda g: {f, g})
    src = random.Random(hseed(12, f)).choice(train)
    Tw, _ = table([src], "fam:" + src, None)
    ids = sorted(FAM[f])
    negs = [P[i] for g in ALLF if g != f for i in sorted(FAM[g])]
    XN, LN = mat(negs); XR, LR = mat(RND)
    res = {a: {"pos": [], "fam": [], "rnd": [], "nm": []} for a in ARMS}
    sanity = 0
    for rep in range(DRAWS):
        s_ids = rng.sample(ids, K)
        sp = [P[i] for i in s_ids]
        fts = draw_feats(sp); n = len(fts)
        held = [i for i in ids if i not in s_ids]
        pos = [P[i] for i in held]; nms = [y for i in held for y in NM[i]]
        XP, LP = mat(pos); XM, LM = mat(nms)
        q = {a: np.ones((MAXO, 256)) for a in ["B0", "G", "H", "K-types", "K-full", "W-perm", "W-fam", "U"]}
        for o, ft in enumerate(fts):
            seen = ft["seen"]
            q["B0"][o] = np.where(seen, 1.0, 0.5)
            q["G"][o] = np.where(seen, 1.0, 0.01 if ft["nS"] == 1 else 0.5)
            jh = pick(supersets(ft["mask"]), VFAM, allowed_only={HAND})
            Vh = VBOOL[jh]; vs = 0 if jh < 0 else int(VSZ[jh])
            if ft["nS"] == 1:
                h = np.where(Vh & (vs <= 16), 0.3, 0.01)
            else:
                h = np.where(Vh & (vs <= 128), 0.6, np.where(ft["C"], 0.5, np.where(ft["cb"], 0.4, 0.1)))
            q["H"][o] = np.where(seen, 1.0, h)
            q["K-types"][o] = Tt[base_idx(ft)]
            j = pick(supersets(ft["mask"]), VFAM, allowed_excl={f})
            q["K-full"][o] = Tf[full_idx(ft, j, VBOOL, VSZ)]
            jp = pick(supersets(ft["mask"], True), VFAMP, allowed_excl={f})
            q["W-perm"][o] = Tp[full_idx(ft, jp, VBOOLP, VSZP)]
            jw = pick(supersets(ft["mask"]), VFAM, allowed_only={src, HAND})
            q["W-fam"][o] = Tw[full_idx(ft, jw, VBOOL, VSZ)]
            u = np.zeros(256, bool)
            for i in s_ids:
                u[list(acc(i, o))] = True
            q["U"][o] = np.where(u, 1.0, 0.5)
        for a, qq in q.items():
            lg = -np.log2(qq)
            for key, (X, Ln) in (("pos", (XP, LP)), ("fam", (XN, LN)), ("rnd", (XR, LR)), ("nm", (XM, LM))):
                res[a][key].append(scores(lg, n, X, Ln))
        # sanity: B0 at tau=0 == E9 seen-values rule
        seenl = [{p[o] for p in sp} for o in range(min(min(len(p) for p in sp), MAXO))]
        rule = [len(x) >= 4 and all(x[o] in seenl[o] for o in range(min(len(seenl), len(x)))) for x in pos + nms]
        mine = list(np.concatenate([res["B0"]["pos"][-1], res["B0"]["nm"][-1]]) <= 0)
        sanity += sum(bool(a_) != bool(b_) for a_, b_ in zip(rule, mine))
        # D-lzma
        base = b"".join(sp); b0 = lz(base)
        for key, xs in (("pos", pos), ("fam", negs), ("rnd", RND), ("nm", nms)):
            res["D-lzma"][key].append(np.array([lz(base + x) - b0 if len(x) >= 4 else np.inf for x in xs], float))
    out = {a: {k: np.concatenate(v).tolist() for k, v in d.items()} for a, d in res.items()}
    print(f, round(time.time() - t0, 1), "s", flush=True)
    return f, out, sanity, src, int((cf > 0).sum())


# ---------------------------------------------------------------- metrics
def roc_at(pos, neg, alpha):
    pos = np.asarray(pos); neg = np.asarray(neg)
    ts = np.unique(np.concatenate([pos[np.isfinite(pos)], neg[np.isfinite(neg)]]))
    ps = np.sort(pos); ns = np.sort(neg)
    tpr = np.searchsorted(ps, ts, side="right") / len(ps)
    fpr = np.searchsorted(ns, ts, side="right") / len(ns)
    fx = np.concatenate([[0.0], fpr]); ty = np.concatenate([[0.0], tpr]); tt = np.concatenate([[-np.inf], ts])
    k = np.searchsorted(fx, alpha, side="right") - 1
    if k >= len(fx) - 1:
        return float(ty[-1]), float(tt[-1])
    w = (alpha - fx[k]) / (fx[k + 1] - fx[k]) if fx[k + 1] > fx[k] else 0.0
    return float(ty[k] + w * (ty[k + 1] - ty[k])), float(tt[k])


def auc(pos, neg):
    pos = np.asarray(pos); neg = np.asarray(neg)
    allv = np.concatenate([pos, neg]); order = allv.argsort(kind="mergesort")
    rk = np.empty(len(allv)); sv = allv[order]
    i = 0
    while i < len(sv):
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        rk[order[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    rp = rk[:len(pos)].sum()
    u = rp - len(pos) * (len(pos) + 1) / 2   # = #(pos > neg) ; we want P(pos < neg)
    return 1 - u / (len(pos) * len(neg))


def main():
    t0 = time.time()
    with Pool(3) as pool:
        outs = pool.map(run_family, FAMS)
    per = {f: o for f, o, _, _, _ in outs}
    sanity = sum(s for _, _, s, _, _ in outs)
    arms = {}
    for a in ARMS:
        P_ = np.concatenate([per[f][a]["pos"] for f in FAMS]); NMs = np.concatenate([per[f][a]["nm"] for f in FAMS])
        FN = np.concatenate([per[f][a]["fam"] for f in FAMS]); RN = np.concatenate([per[f][a]["rnd"] for f in FAMS])
        r05, t05 = roc_at(P_, NMs, 0.05); r10, _ = roc_at(P_, NMs, 0.10); rf, _ = roc_at(P_, FN, 0.01)
        macro = []
        for f in FAMS:
            # family-level recall at the pooled nm05 threshold
            macro.append(float(np.mean(np.asarray(per[f][a]["pos"]) <= t05)))
        arms[a] = {"R@nm05": round(r05, 4), "R@nm10": round(r10, 4), "R@fam01": round(rf, 4),
                   "AUC_pos_vs_nm": round(auc(P_, NMs), 4), "tau_nm05": t05,
                   "fpr_rnd@tau05": round(float(np.mean(RN <= t05)), 5),
                   "fpr_fam@tau05": round(float(np.mean(FN <= t05)), 5),
                   "macro_recall@tau05": round(float(np.mean(macro)), 4),
                   "recall_tau0": round(float(np.mean(P_ <= 0)), 4), "nm_tau0": round(float(np.mean(NMs <= 0)), 4)}
    pf = {a: {f: round(roc_at(per[f][a]["pos"], per[f][a]["nm"], 0.05)[0], 3) for f in FAMS} for a in ARMS}
    out = {"seed": SEED, "k": K, "draws": DRAWS, "families": FAMS, "sanity_B0_mismatch": sanity,
           "elapsed_s": round(time.time() - t0, 1), "wfam_src": {f: s for f, _, _, s, _ in outs},
           "kfull_cells_used": {f: c for f, _, _, _, c in outs}, "arms": arms, "per_family_R@nm05_own": pf}
    json.dump(out, open(R / "e13_fewshot.json", "w"), indent=1)
    np.savez_compressed(R / "e13_scores.npz", **{f"{f}|{a}|{k}": np.asarray(v) for f in FAMS
                                                   for a in ARMS for k, v in per[f][a].items()})
    print(json.dumps(arms, indent=1)); print("sanity", sanity, "elapsed", out["elapsed_s"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "smoke":
        t = time.time(); f, o, s, src, c = run_family(sys.argv[2]); print("sanity", s, "src", src, "cells", c,
                                                                        "t", round(time.time() - t, 1))
    else:
        main()
