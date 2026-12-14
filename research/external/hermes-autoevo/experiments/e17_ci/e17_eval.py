#!/usr/bin/env python3
"""E17: bootstrap CI for H x Wrej@4096 on third seed set. See PREREG.md. usage: e17_eval.py Q.bin"""
import json, random, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e15_weights"))
import e15_eval as F  # noqa: E402
T, E, MAXO, Q = F.T, F.E, F.MAXO, F.Q

# fresh near-misses (same generator as E13/E16, new seed tag)
NM17 = {}
for f in E.FAMS:
    for i in sorted(E.FAM[f]):
        x = E.P[i]; r = random.Random(E.hseed("nm17", i))
        cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None and len(E.acc(i, o)) < 256]
        out = []
        for o in r.sample(cand, min(8, len(cand))):
            comp = [v for v in range(256) if v not in E.acc(i, o)]
            y = bytearray(x); y[o] = r.choice(comp); out.append(bytes(y))
        NM17[i] = out


def amut17(i):
    x = E.P[i]; r = random.Random(E.hseed("amut17", i)); out = []
    cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None]
    for o in r.sample(cand, min(8, len(cand))):
        vs = sorted(v for v in E.acc(i, o) if v != x[o])
        if vs:
            y = bytearray(x); y[o] = r.choice(vs); out.append(bytes(y))
    return out


ARMS = ["H", "B0", "H-Wrej@4096", "H-Wshuf@4096", "H-Wdis"]


def run_family(arg):
    f, path = arg
    rows = np.memmap(path, dtype=T.REC, mode="r")
    negs_all = [E.P[i] for g in E.ALLF if g != f for i in sorted(E.FAM[g])]
    negs = random.Random(E.hseed("e17neg", f)).sample(negs_all, min(50, len(negs_all)))
    res = {a: {k: [] for k in ("pos", "nm", "fam", "amut")} for a in ARMS}
    for di, d in enumerate(T.draws()):
        if d["fam"] != f:
            continue
        sp = [E.P[i] for i in d["ids"]]
        held = [i for i in sorted(E.FAM[f]) if i not in d["ids"]]
        sets = {"pos": [E.P[i] for i in held], "nm": [y for i in held for y in NM17[i]], "fam": negs,
                "amut": [y for i in held for y in amut17(i)]}
        M = {k: E.mat(v) for k, v in sets.items()}
        fts = E.draw_feats(sp); n = len(fts)
        qh = np.ones((MAXO, 256))
        for o, ft in enumerate(fts):
            jh = E.pick(E.supersets(ft["mask"]), E.VFAM, allowed_only={E.HAND})
            Vh = E.VBOOL[jh]; vs = 0 if jh < 0 else int(E.VSZ[jh])
            if ft["nS"] == 1:
                h = np.where(Vh & (vs <= 16), 0.3, 0.01)
            else:
                h = np.where(Vh & (vs <= 128), 0.6, np.where(ft["C"], 0.5, np.where(ft["cb"], 0.4, 0.1)))
            qh[o] = np.where(ft["seen"], 1.0, h)
        Ht = -np.log2(qh)
        SX, SL = E.mat(sp)
        r = rows[(di * 3 + 1) * Q:(di * 3 + 2) * Q]
        MB, ML, MA = np.array(r["b"], np.int64), np.array(r["len"], np.int64), np.array(r["acc"], bool)
        off = F.m1_offsets(SX, SL, MB, ML)
        sel = (np.arange(Q) < 4096) & (off >= 0)
        nt = np.bincount(off[sel], minlength=MAXO); nr = np.bincount(off[sel & ~MA], minlength=MAXO)
        W = (nr + 1) / (nt + 2)
        perm = list(range(n)); random.Random(E.hseed("e17shuf", f, d["rep"])).shuffle(perm)
        wshuf = W.copy(); wshuf[:n] = W[perm]
        wdis = np.ones(MAXO); wdis[[o for o, ft in enumerate(fts) if ft["nS"] > 1]] = 0.1
        base = F.seen_tab(sp)
        tabs = {"H": Ht, "B0": base, "H-Wrej@4096": Ht * W[:, None], "H-Wshuf@4096": Ht * wshuf[:, None],
                "H-Wdis": Ht * wdis[:, None]}
        for k, (X, Ln) in M.items():
            for a, t in tabs.items():
                res[a][k].append(E.scores(t, n, X, Ln))
    return f, res


def r05(pos, nm):
    return E.roc_at(pos, nm, 0.05)[0]


if __name__ == "__main__":
    t0 = time.time()
    with Pool(3) as pool:
        per = dict(pool.map(run_family, [(f, sys.argv[1]) for f in E.FAMS]))
    arms = {}
    for a in ARMS:
        c = {k: np.concatenate([x for f in E.FAMS for x in per[f][a][k]]) for k in ("pos", "nm", "fam", "amut")}
        rr, t05 = E.roc_at(c["pos"], c["nm"], 0.05)
        arms[a] = {"R@nm05": round(rr, 4), "R@nm10": round(E.roc_at(c["pos"], c["nm"], 0.10)[0], 4),
                   "AUC": round(E.auc(c["pos"], c["nm"]), 4), "fpr_fam@t05": round(float(np.mean(c["fam"] <= t05)), 4),
                   "amut_rec@t05": round(float(np.mean(c["amut"] <= t05)), 4)}
    t1 = time.time()
    rng = np.random.default_rng(int.from_bytes(b"e17boot", "big") % 2**32)
    nd = {f: len(per[f]["H"]["pos"]) for f in E.FAMS}
    pairs = [("H-Wrej@4096", "H"), ("H-Wrej@4096", "H-Wshuf@4096"), ("H-Wrej@4096", "H-Wdis"), ("H-Wrej@4096", "B0")]
    diffs = {p: [] for p in pairs}
    for _ in range(1000):
        idx = {f: rng.integers(0, nd[f], nd[f]) for f in E.FAMS}
        rv = {}
        for a in ARMS:
            pos = np.concatenate([per[f][a]["pos"][j] for f in E.FAMS for j in idx[f]])
            nm = np.concatenate([per[f][a]["nm"][j] for f in E.FAMS for j in idx[f]])
            rv[a] = r05(pos, nm)
        for p in pairs:
            diffs[p].append(rv[p[0]] - rv[p[1]])
    ci = {f"{a} - {b}": {"point": round(arms[a]["R@nm05"] - arms[b]["R@nm05"], 4),
                         "lo": round(float(np.percentile(v, 2.5)), 4), "hi": round(float(np.percentile(v, 97.5)), 4),
                         "p_le0": round(float(np.mean(np.asarray(v) <= 0)), 3)} for (a, b), v in diffs.items()}
    out = {"elapsed_s": round(time.time() - t0, 1), "boot_s": round(time.time() - t1, 1), "n_fams": len(E.FAMS),
           "n_draws": sum(nd.values()), "arms": arms, "ci_nm05": ci}
    json.dump(out, open(E.R / "e17_ci.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
