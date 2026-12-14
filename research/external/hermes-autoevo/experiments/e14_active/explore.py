#!/usr/bin/env python3
"""E14 exploratory (not pre-registered): (1) NN distance of held-out positives / near-misses to A;
(2) label control for the only arm with a gain: Seen-M1@4096 with a same-size random (unverified) subset."""
import json, random, sys, pathlib
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import e14_eval as T  # noqa: E402
E = T.E


def seen_scores(sp, QB, QL, n, M):
    seen = np.zeros((T.MAXO, 256), bool)
    for x in sp:
        seen[np.arange(min(len(x), T.MAXO)), list(x[:T.MAXO])] = True
    for row, L in zip(QB, QL):
        m = min(int(L), T.MAXO); seen[np.arange(m), row[:m]] = True
    lq = -np.log2(np.where(seen, 1.0, 0.5))
    return {k: E.scores(lq, n, X, Ln) for k, (X, Ln) in M.items()}


def fam(arg):
    f, path = arg
    rows = np.memmap(path, dtype=T.REC, mode="r")
    dl = T.draws()
    out = {"d0": [], "d4096": [], "nmd0": [], "shuf": {"pos": [], "nm": []}, "ver": {"pos": [], "nm": []}}
    for di, d in enumerate(dl):
        if d["fam"] != f:
            continue
        sp = [E.P[i] for i in d["ids"]]
        held = [i for i in sorted(E.FAM[f]) if i not in d["ids"]]
        M = {"pos": E.mat([E.P[i] for i in held]), "nm": E.mat([y for i in held for y in E.NM[i]])}
        SX, SL = E.mat(sp)
        r = rows[(di * 3 + 0) * T.Q:(di * 3 + 1) * T.Q]
        XB, XL, XA = np.array(r["b"], np.int64), np.array(r["len"], np.int64), np.array(r["acc"], bool)
        D0 = T.nn(*M["pos"], SX, SL).min(1); out["d0"] += D0.tolist()
        out["nmd0"] += T.nn(*M["nm"], SX, SL).min(1).tolist()
        Dx = T.nn(*M["pos"], XB[XA], XL[XA]).min(1) if XA.any() else D0
        out["d4096"] += np.minimum(D0, Dx).tolist()
        r = rows[(di * 3 + 1) * T.Q:(di * 3 + 2) * T.Q]
        MB, ML, MA = np.array(r["b"], np.int64), np.array(r["len"], np.int64), np.array(r["acc"], bool)
        n = len(E.draw_feats(sp))
        sh = np.zeros(T.Q, bool); sh[random.Random(E.hseed("shufM1", f, d["rep"])).sample(range(T.Q), int(MA.sum()))] = True
        for key, sel in (("ver", MA), ("shuf", sh)):
            s = seen_scores(sp, MB[sel], ML[sel], n, M)
            for k in s:
                out[key][k].append(s[k])
    for key in ("ver", "shuf"):
        out[key] = {k: np.concatenate(v).tolist() for k, v in out[key].items()}
    return out


if __name__ == "__main__":
    with Pool(3) as p:
        outs = p.map(fam, [(f, sys.argv[1]) for f in E.FAMS])
    d0 = np.concatenate([o["d0"] for o in outs]); d4 = np.concatenate([o["d4096"] for o in outs])
    nm0 = np.concatenate([o["nmd0"] for o in outs])
    res = {"pos_nn_dist_samples_median": float(np.median(d0)), "pos_nn_dist_X4096_median": float(np.median(d4)),
           "pos_frac_d0_samples": float(np.mean(d0 == 0)), "pos_frac_d0_X4096": float(np.mean(d4 == 0)),
           "nm_frac_d0_samples": float(np.mean(nm0 == 0)), "nm_frac_le1_samples": float(np.mean(nm0 <= 1))}
    for key in ("ver", "shuf"):
        P_ = np.concatenate([o[key]["pos"] for o in outs]); N_ = np.concatenate([o[key]["nm"] for o in outs])
        res[f"Seen-M1@4096-{key}_R@nm05"] = round(E.roc_at(P_, N_, 0.05)[0], 4)
    json.dump(res, open(E.R / "e14_explore.json", "w"), indent=1); print(json.dumps(res, indent=1))
