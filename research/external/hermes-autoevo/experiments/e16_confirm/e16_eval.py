#!/usr/bin/env python3
"""E16: confirm H x Wrej on fresh NM/AMUT/neg seeds. See PREREG.md. usage: e16_eval.py Q.bin"""
import json, random, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e15_weights"))
import e15_eval as F  # noqa: E402
T, E, MAXO, Q = F.T, F.E, F.MAXO, F.Q

# fresh near-misses (same generator as E13, new seed tag)
NM16 = {}
for f in E.FAMS:
    for i in sorted(E.FAM[f]):
        x = E.P[i]; r = random.Random(E.hseed("nm16", i))
        cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None and len(E.acc(i, o)) < 256]
        out = []
        for o in r.sample(cand, min(8, len(cand))):
            comp = [v for v in range(256) if v not in E.acc(i, o)]
            y = bytearray(x); y[o] = r.choice(comp); out.append(bytes(y))
        NM16[i] = out


def amut16(i):
    x = E.P[i]; r = random.Random(E.hseed("amut16", i)); out = []
    cand = [o for o in range(min(MAXO, len(x))) if E.acc(i, o) is not None]
    for o in r.sample(cand, min(8, len(cand))):
        vs = sorted(v for v in E.acc(i, o) if v != x[o])
        if vs:
            y = bytearray(x); y[o] = r.choice(vs); out.append(bytes(y))
    return out


ARMS = ["H", "B0", "Seen-Wrej@256", "H-Wrej@64", "H-Wrej@256", "H-Wrej@4096", "H-Wshuf@256", "H-Wdis"]


def run_family(arg):
    f, path = arg
    rows = np.memmap(path, dtype=T.REC, mode="r")
    negs_all = [E.P[i] for g in E.ALLF if g != f for i in sorted(E.FAM[g])]
    negs = random.Random(E.hseed("e16neg", f)).sample(negs_all, min(50, len(negs_all)))
    res = {a: {k: [] for k in ("pos", "nm", "fam", "amut")} for a in ARMS}
    for di, d in enumerate(T.draws()):
        if d["fam"] != f:
            continue
        sp = [E.P[i] for i in d["ids"]]
        held = [i for i in sorted(E.FAM[f]) if i not in d["ids"]]
        sets = {"pos": [E.P[i] for i in held], "nm": [y for i in held for y in NM16[i]], "fam": negs,
                "amut": [y for i in held for y in amut16(i)]}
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
        W = {}
        for b in (64, 256, 4096):
            sel = (np.arange(Q) < b) & (off >= 0)
            nt = np.bincount(off[sel], minlength=MAXO); nr = np.bincount(off[sel & ~MA], minlength=MAXO)
            W[b] = (nr + 1) / (nt + 2)
        perm = list(range(n)); random.Random(E.hseed("e16shuf", f, d["rep"])).shuffle(perm)
        wshuf = W[256].copy(); wshuf[:n] = W[256][perm]
        wdis = np.ones(MAXO); wdis[[o for o, ft in enumerate(fts) if ft["nS"] > 1]] = 0.1
        base = F.seen_tab(sp)
        tabs = {"H": Ht, "B0": base, "Seen-Wrej@256": base * W[256][:, None], "H-Wshuf@256": Ht * wshuf[:, None],
                "H-Wdis": Ht * wdis[:, None]}
        for b in (64, 256, 4096):
            tabs[f"H-Wrej@{b}"] = Ht * W[b][:, None]
        for k, (X, Ln) in M.items():
            for a, t in tabs.items():
                res[a][k].append(E.scores(t, n, X, Ln))
    return f, {a: {k: np.concatenate(v).tolist() for k, v in dd.items()} for a, dd in res.items()}


if __name__ == "__main__":
    t0 = time.time()
    with Pool(3) as pool:
        per = dict(pool.map(run_family, [(f, sys.argv[1]) for f in E.FAMS]))
    arms = {}
    for a in ARMS:
        c = {k: np.concatenate([per[f][a][k] for f in E.FAMS]) for k in ("pos", "nm", "fam", "amut")}
        r05, t05 = E.roc_at(c["pos"], c["nm"], 0.05)
        arms[a] = {"R@nm05": round(r05, 4), "R@nm10": round(E.roc_at(c["pos"], c["nm"], 0.10)[0], 4),
                   "AUC": round(E.auc(c["pos"], c["nm"]), 4), "fpr_fam@t05": round(float(np.mean(c["fam"] <= t05)), 4),
                   "amut_rec@t05": round(float(np.mean(c["amut"] <= t05)), 4),
                   "fam_wins_nm05": sum(E.roc_at(np.asarray(per[f][a]["pos"]), np.asarray(per[f][a]["nm"]), 0.05)[0]
                                        > E.roc_at(np.asarray(per[f]["H"]["pos"]), np.asarray(per[f]["H"]["nm"]), 0.05)[0]
                                        for f in E.FAMS)}
    out = {"elapsed_s": round(time.time() - t0, 1), "n_fams": len(E.FAMS), "arms": arms}
    json.dump(out, open(E.R / "e16_confirm.json", "w"), indent=1)
    print(json.dumps(arms, indent=1)); print("elapsed", out["elapsed_s"])
