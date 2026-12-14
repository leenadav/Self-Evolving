#!/usr/bin/env python3
"""E18: does a seed-free per-family feature predict the per-family nm05 gain of H-Wrej@4096 over H? See PREREG.md.
usage: e18_eval.py Q.bin"""
import json, random, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e17_ci"))
import e17_eval as G  # noqa: E402
E, F, T, MAXO, Q = G.E, G.F, G.T, G.MAXO, G.Q

# fresh evaluation near-misses / AMUT (same generators as E17, new seed tags); patched into G before forking
NM18 = {}
for f in E.FAMS:
    for i in sorted(E.FAM[f]):
        x = E.P[i]; r = random.Random(E.hseed("nm18", i))
        cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None and len(E.acc(i, o)) < 256]
        out = []
        for o in r.sample(cand, min(8, len(cand))):
            comp = [v for v in range(256) if v not in E.acc(i, o)]
            y = bytearray(x); y[o] = r.choice(comp); out.append(bytes(y))
        NM18[i] = out
G.NM17 = NM18


def amut18(i):
    x = E.P[i]; r = random.Random(E.hseed("amut18", i)); out = []
    cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None]
    for o in r.sample(cand, min(8, len(cand))):
        vs = sorted(v for v in E.acc(i, o) if v != x[o])
        if vs:
            y = bytearray(x); y[o] = r.choice(vs); out.append(bytes(y))
    return out


G.amut17 = amut18


def feats(arg):
    """seed-free per-family features from the draws and stored host replies (no near-misses involved)."""
    f, path = arg
    rows = np.memmap(path, dtype=T.REC, mode="r")
    vw, cf, nn = [], [], []
    for di, d in enumerate(T.draws()):
        if d["fam"] != f:
            continue
        sp = [E.P[i] for i in d["ids"]]
        fts = E.draw_feats(sp); n = len(fts)
        conf = 0
        for ft in fts:
            jh = E.pick(E.supersets(ft["mask"]), E.VFAM, allowed_only={E.HAND})
            vs = 0 if jh < 0 else int(E.VSZ[jh])
            conf += int(ft["nS"] == 1 and jh >= 0 and vs <= 16)
        SX, SL = E.mat(sp)
        r = rows[(di * 3 + 1) * Q:(di * 3 + 2) * Q]
        MB, ML, MA = np.array(r["b"], np.int64), np.array(r["len"], np.int64), np.array(r["acc"], bool)
        off = F.m1_offsets(SX, SL, MB, ML)
        sel = (np.arange(Q) < 4096) & (off >= 0)
        nt = np.bincount(off[sel], minlength=MAXO); nr = np.bincount(off[sel & ~MA], minlength=MAXO)
        W = (nr + 1) / (nt + 2)
        vw.append(float(np.var(W[:n]))); cf.append(conf / n); nn.append(n)
    return f, {"varW": float(np.mean(vw)), "conf": float(np.mean(cf)), "n": float(np.mean(nn))}


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    # average ranks for ties
    for arr, rr in ((np.asarray(a), ra), (np.asarray(b), rb)):
        for v in np.unique(arr):
            m = arr == v; rr[m] = rr[m].mean()
    return float(np.corrcoef(ra, rb)[0, 1])


def stats(x, g, sign):
    """sign=+1: predict gain>0 iff x > median; -1: iff x < median. accuracy over families with gain != 0."""
    x, g = np.asarray(x), np.asarray(g); med = np.median(x)
    pred = (x > med) if sign > 0 else (x < med)
    nz = g != 0
    acc = float(np.mean(pred[nz] == (g[nz] > 0))) if nz.any() else float("nan")
    rho = spearman(x, g)
    rng = np.random.default_rng(18018)
    perm = [spearman(x, rng.permutation(g)) for _ in range(5000)]
    p = float(np.mean(np.asarray(perm) * sign >= rho * sign))
    return {"rho": round(rho, 3), "sign_acc_nonzero": round(acc, 3), "n_nonzero": int(nz.sum()), "perm_p_1sided": round(p, 4)}


if __name__ == "__main__":
    t0 = time.time()
    args = [(f, sys.argv[1]) for f in E.FAMS]
    with Pool(3) as pool:
        per = dict(pool.map(G.run_family, args))
        ft = dict(pool.map(feats, args))
    A, B = "H-Wrej@4096", "H"

    def d(f):
        return (G.r05(np.concatenate(per[f][A]["pos"]), np.concatenate(per[f][A]["nm"]))
                - G.r05(np.concatenate(per[f][B]["pos"]), np.concatenate(per[f][B]["nm"])))
    g18 = {f: round(d(f), 4) for f in E.FAMS}
    g17 = json.load(open(E.R / "e17_falsify.json"))["per_fam"]
    fams = list(E.FAMS)
    out = {"elapsed_s": None, "features": ft, "gain18": g18, "gain17_dev": g17}
    for name, gg in (("eval_nm18", g18), ("dev_nm17", g17)):
        gv = [gg[f] for f in fams]
        out[name] = {"varW(+)": stats([ft[f]["varW"] for f in fams], gv, +1),
                     "conf(-)": stats([ft[f]["conf"] for f in fams], gv, -1),
                     "ctrl_n(+)": stats([ft[f]["n"] for f in fams], gv, +1)}
    out["stability_rho_g17_g18"] = round(spearman([g17[f] for f in fams], [g18[f] for f in fams]), 3)
    out["elapsed_s"] = round(time.time() - t0, 1)
    json.dump(out, open(E.R / "e18_famsplit.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("features",)}, indent=1))
