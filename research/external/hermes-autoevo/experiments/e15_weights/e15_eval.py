#!/usr/bin/env python3
"""E15: offset-weighted scorers from E14 M1 rejection rates. See PREREG.md. usage: e15_eval.py Q.bin"""
import json, random, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e14_active"))
import e14_eval as T  # noqa: E402
E = T.E
MAXO, Q, BUD = T.MAXO, T.Q, [256, 1024, 4096]


def amut(i):
    x = E.P[i]; r = random.Random(E.hseed("amut", i)); out = []
    cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None]
    for o in r.sample(cand, min(8, len(cand))):
        vs = sorted(v for v in E.acc(i, o) if v != x[o])
        if vs:
            y = bytearray(x); y[o] = r.choice(vs); out.append(bytes(y))
    return out


def m1_offsets(SX, SL, B, L):
    """offset of the single differing byte vs nearest sample; -1 if none or ambiguous."""
    o = np.arange(MAXO); off = np.full(len(B), -1)
    for s in range(len(SX)):
        m = (B != SX[s][None, :]) & (o[None, :] < np.minimum(L, SL[s])[:, None]) & (L == SL[s])[:, None]
        one = (m.sum(1) == 1) & (off < 0)
        off[one] = m[one].argmax(1)
    return off


def seen_tab(sp, QB=(), QL=()):
    seen = np.zeros((MAXO, 256), bool)
    for x in sp:
        seen[np.arange(min(len(x), MAXO)), list(x[:MAXO])] = True
    for row, L in zip(QB, QL):
        m = min(int(L), MAXO); seen[np.arange(m), row[:m]] = True
    return np.where(seen, 0.0, 1.0)


def wnn(X, Ln, SX, SL, w):
    o = np.arange(MAXO); best = np.full(len(X), np.inf)
    for s in range(len(SX)):
        lim = np.minimum(Ln, SL[s])
        d = (((X != SX[s][None, :]) & (o[None, :] < lim[:, None])) * w[None, :]).sum(1)
        best = np.minimum(best, d)
    best[Ln < 4] = np.inf
    return best


def run_family(arg):
    f, path = arg
    rows = np.memmap(path, dtype=T.REC, mode="r")
    dl = T.draws()
    negs_all = [E.P[i] for g in E.ALLF if g != f for i in sorted(E.FAM[g])]
    negs = random.Random(E.hseed("e14neg", f)).sample(negs_all, min(50, len(negs_all)))
    arms = ["B0", "H", "Seen-Wdis", "Seen-Wshuf@4096", "Seen-Wrej-M1@4096", "NN0", "NN-Wdis", "NN-Wrej@4096"] + \
        [f"Seen-Wrej@{b}" for b in BUD] + ["x-H-Wrej@256", "x-H-Wrej@4096"]
    res = {a: {k: [] for k in ("pos", "nm", "fam", "amut")} for a in arms}
    wstats = []
    for di, d in enumerate(dl):
        if d["fam"] != f:
            continue
        sp = [E.P[i] for i in d["ids"]]
        held = [i for i in sorted(E.FAM[f]) if i not in d["ids"]]
        sets = {"pos": [E.P[i] for i in held], "nm": [y for i in held for y in E.NM[i]], "fam": negs,
                "amut": [y for i in held for y in amut(i)]}
        M = {k: E.mat(v) for k, v in sets.items()}
        fts = E.draw_feats(sp); n = len(fts)
        # H (E13 code, unchanged)
        qh = np.ones((MAXO, 256))
        for o, ft in enumerate(fts):
            jh = E.pick(E.supersets(ft["mask"]), E.VFAM, allowed_only={E.HAND})
            Vh = E.VBOOL[jh]; vs = 0 if jh < 0 else int(E.VSZ[jh])
            if ft["nS"] == 1:
                h = np.where(Vh & (vs <= 16), 0.3, 0.01)
            else:
                h = np.where(Vh & (vs <= 128), 0.6, np.where(ft["C"], 0.5, np.where(ft["cb"], 0.4, 0.1)))
            qh[o] = np.where(ft["seen"], 1.0, h)
        SX, SL = E.mat(sp)
        r = rows[(di * 3 + 1) * Q:(di * 3 + 2) * Q]
        MB, ML, MA = np.array(r["b"], np.int64), np.array(r["len"], np.int64), np.array(r["acc"], bool)
        off = m1_offsets(SX, SL, MB, ML)
        base = seen_tab(sp)
        wdis = np.ones(MAXO); wdis[[o for o, ft in enumerate(fts) if ft["nS"] > 1]] = 0.1
        W = {}
        for b in BUD:
            sel = (np.arange(Q) < b) & (off >= 0)
            nt = np.bincount(off[sel], minlength=MAXO); nr = np.bincount(off[sel & ~MA], minlength=MAXO)
            W[b] = (nr + 1) / (nt + 2)
        perm = list(range(n)); random.Random(E.hseed("e15shuf", f, d["rep"])).shuffle(perm)
        wshuf = W[4096].copy(); wshuf[:n] = W[4096][perm]
        wstats.append([float(np.corrcoef(W[4096][:n], wdis[:n])[0, 1]) if n > 1 and W[4096][:n].std() > 0
                       and wdis[:n].std() > 0 else np.nan])
        tabM1 = seen_tab(sp, MB[MA], ML[MA])
        tabs = {"B0": base, "H": -np.log2(qh), "Seen-Wdis": base * wdis[:, None],
                "Seen-Wshuf@4096": base * wshuf[:, None], "Seen-Wrej-M1@4096": tabM1 * W[4096][:, None]}
        for b in BUD:
            tabs[f"Seen-Wrej@{b}"] = base * W[b][:, None]
        # exploratory (added after the primary run, not pre-registered): hand classes x rejection weights
        for b in (256, 4096):
            tabs[f"x-H-Wrej@{b}"] = -np.log2(qh) * W[b][:, None]
        for k, (X, Ln) in M.items():
            for a, t in tabs.items():
                res[a][k].append(E.scores(t, n, X, Ln))
            res["NN0"][k].append(wnn(X, Ln, SX, SL, np.ones(MAXO)))
            res["NN-Wdis"][k].append(wnn(X, Ln, SX, SL, wdis))
            res["NN-Wrej@4096"][k].append(wnn(X, Ln, SX, SL, W[4096]))
    out = {a: {k: np.concatenate(v).tolist() for k, v in dd.items()} for a, dd in res.items()}
    return f, out, float(np.nanmean(wstats)) if wstats else None


if __name__ == "__main__":
    t0 = time.time()
    with Pool(3) as pool:
        outs = pool.map(run_family, [(f, sys.argv[1]) for f in E.FAMS])
    per = {f: o for f, o, _ in outs}
    arms = {}
    for a in per[E.FAMS[0]]:
        c = {k: np.concatenate([per[f][a][k] for f in E.FAMS]) for k in ("pos", "nm", "fam", "amut")}
        r05, t05 = E.roc_at(c["pos"], c["nm"], 0.05)
        arms[a] = {"R@nm05": round(r05, 4), "R@nm10": round(E.roc_at(c["pos"], c["nm"], 0.10)[0], 4),
                   "AUC": round(E.auc(c["pos"], c["nm"]), 4), "fpr_fam@t05": round(float(np.mean(c["fam"] <= t05)), 4),
                   "amut_rec@t05": round(float(np.mean(c["amut"] <= t05)), 4),
                   "macro": round(float(np.mean([np.mean(np.asarray(per[f][a]["pos"]) <= t05) for f in E.FAMS])), 4)}
    out = {"elapsed_s": round(time.time() - t0, 1), "corr_Wrej_Wdis": {f: c for f, _, c in outs}, "arms": arms}
    json.dump(out, open(E.R / "e15_weights.json", "w"), indent=1)
    print(json.dumps(arms, indent=1)); print("elapsed", out["elapsed_s"])
